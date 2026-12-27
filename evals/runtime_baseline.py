"""One offline, direct extraction with trial A on macOS. No downloads."""
import argparse
import ctypes
import hashlib
import http.client
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import tempfile
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = "Qwen3.5-2B-Q5_K_M.gguf"
CONTEXT, OUTPUT = 4096, 768
FLAGS = [
    "--offline", "--no-webui", "--no-mmproj", "--parallel", "1",
    "--ctx-size", str(CONTEXT), "--gpu-layers", "99", "--no-context-shift",
    "--no-cache-prompt", "--cache-ram", "0", "--jinja",
    "--chat-template-kwargs", '{"enable_thinking":false}',
]
SAMPLER = {"temperature": 0, "seed": 42, "cache_prompt": False, "n_predict": OUTPUT}
EXPECTED = {"approved_date": "2026-06-24", "release_testing": "Dev", "documentation": "Mira"}


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def command(*args):
    return subprocess.check_output(args, stderr=subprocess.STDOUT, text=True, timeout=30).strip()


def footprint(pid):
    # Darwin sys/resource.h, rusage_info_v4. Both physical footprint fields are bytes.
    class Usage(ctypes.Structure):
        _fields_ = [
            ("uuid", ctypes.c_uint8 * 16), ("before_current", ctypes.c_uint64 * 7),
            ("current", ctypes.c_uint64), ("before_peak", ctypes.c_uint64 * 20),
            ("peak", ctypes.c_uint64), ("remaining", ctypes.c_uint64 * 6),
        ]

    usage = Usage()
    if ctypes.CDLL(None).proc_pid_rusage(pid, 4, ctypes.byref(usage)) != 0:
        raise RuntimeError("Cannot read server physical footprint")
    return {"current_bytes": usage.current, "lifetime_peak_bytes": usage.peak}


def system_memory():
    result = {}
    for name, args in (("swap", ("sysctl", "-n", "vm.swapusage")),
                       ("pressure", ("memory_pressure", "-Q"))):
        try:
            result[name] = command(*args)
        except (OSError, subprocess.SubprocessError):
            result[name] = None
    return result


def metal(log):
    layers = re.search(r"offloaded (\d+)/(\d+) layers to GPU", log)
    # llama.cpp names the Apple GPU buffer Metal_Mapped or MTL0_Mapped by build.
    buffer = re.search(r"\b(?:Metal\d*|MTL\d+)(?:_Mapped)?\s+model buffer size"
                       r"\s*=\s*([\d.]+) MiB", log)
    if not layers or not int(layers[1]):
        raise RuntimeError("No positive GPU layer count in server.log")
    if not buffer or not float(buffer[1]):
        raise RuntimeError(f"Offloaded {layers[1]}/{layers[2]} layers but could not verify "
                           "a Metal model buffer in server.log")
    return {"layers": int(layers[1]), "total": int(layers[2]), "model_buffer_mib": float(buffer[1])}


class LocalServer(http.client.HTTPConnection):
    """Only connect to the worker's private Unix socket."""

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.host)


def request(address, path, payload=None):
    # Each response closes its connection. Never follow redirects or use proxies.
    with closing(LocalServer(address, timeout=120)) as conn:
        data = json.dumps(payload) if payload is not None else None
        conn.request("POST" if data else "GET", path, data,
                     {"Host": "localhost", "Content-Type": "application/json", "Connection": "close"})
        with conn.getresponse() as response:
            if path == "/health" and response.status == 503:
                return {"status": "loading"}
            if response.status != 200:
                raise RuntimeError(f"{path} HTTP {response.status}")
            if path == "/completion":
                return read_stream(response)
            return json.load(response)


def read_stream(lines):
    parts = []
    first = None
    for line in lines:
        if not line.startswith(b"data:"):
            continue
        data = line[5:].strip()
        if data == b"[DONE]":
            break
        event = json.loads(data)
        if "error" in event:
            raise RuntimeError("Worker returned a streaming error")
        text = event.get("content", "")
        if first is None and text.strip():
            first = time.perf_counter()
        parts.append(text)
        if event.get("stop"):
            if first is None or event.get("truncated") or event.get("stop_type") == "limit":
                raise RuntimeError("Empty or truncated answer")
            return "".join(parts), first, event
    raise RuntimeError("Stream ended without a terminal event")


def prompt_tokens(address, folder):
    notes = "\n".join((ROOT / "evals/workspace" / name).read_text()
                      for name in ("launch.md", "decision.md"))
    messages = [
        {"role": "system", "content": "Extract facts from the supplied notes. Return only JSON."},
        {"role": "user", "content": notes + "\nReturn the approved launch date (YYYY-MM-DD), "
         "release testing owner and documentation owner as approved_date, release_testing "
         "and documentation. Use strings."},
    ]
    payload = {"messages": messages, "add_generation_prompt": True,
               "chat_template_kwargs": {"enable_thinking": False}}
    prompt = request(address, "/apply-template", payload)["prompt"]
    (folder / "prompt.txt").write_text(prompt)
    if not re.search(r"<\|im_start\|>assistant\s*<think>\s*</think>\s*\Z", prompt):
        raise RuntimeError("Cannot verify Qwen non-thinking assistant prefix in prompt.txt")
    tokens = request(address, "/tokenize", {
        "content": prompt, "add_special": True, "parse_special": True,
    })["tokens"]
    if not tokens or len(tokens) + OUTPUT > CONTEXT:
        raise RuntimeError("Empty prompt or insufficient output reserve")
    return tokens


def measure(address, folder, row):
    tokens = prompt_tokens(address, folder)
    row.update(prompt_tokens=len(tokens), rendered_sha256=digest(folder / "prompt.txt"))
    schema = {"type": "object", "required": list(EXPECTED), "additionalProperties": False,
              "properties": {key: {"type": "string"} for key in EXPECTED}}
    # Submit the exact sequence counted above, with no second template render.
    payload = dict(SAMPLER, prompt=tokens, stream=True, json_schema=schema)
    start = time.perf_counter()
    answer, first, end = request(address, "/completion", payload)
    row.update(first_visible_ms=(first - start) * 1000,
               completion_ms=(time.perf_counter() - start) * 1000,
               output_tokens=end["tokens_predicted"], timings=end.get("timings"))
    (folder / "answer.txt").write_text(answer)
    if end["tokens_evaluated"] != len(tokens):
        raise RuntimeError("Worker prompt count differs from preflight")
    row["extraction_correct"] = json.loads(answer) == EXPECTED
    if not row["extraction_correct"]:
        raise RuntimeError("Incorrect extraction")


def run(server, model, folder, row):
    hardware = json.loads(command("system_profiler", "SPHardwareDataType", "-json"))
    mac = hardware["SPHardwareDataType"][0]
    row.update(chip=mac["chip_type"], ram=mac["physical_memory"], os=command("sw_vers"),
               build=command(server, "--version"), server_sha256=digest(server),
               model=model.name, model_sha256=digest(model), flags=FLAGS, sampler=SAMPLER,
               route="direct", tool_count=0, retries=0, memory_before=system_memory())
    log = folder / "server.log"
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp, log.open("w") as out:
        address = tmp + "/worker.sock"
        args = [server, "-m", model, "--host", address, *FLAGS]
        env = {k: v for k, v in os.environ.items() if not k.startswith("LLAMA_")}
        start = time.perf_counter()
        with subprocess.Popen(args, stdout=out, stderr=out, env=env) as worker:
            try:
                while worker.poll() is None and time.perf_counter() - start < 120:
                    try:
                        if request(address, "/health")["status"] == "ok":
                            break
                    except (FileNotFoundError, ConnectionRefusedError):
                        pass  # Worker has not bound its socket yet.
                    time.sleep(0.1)
                else:
                    raise RuntimeError("Worker exited or startup timed out. Check server.log")
                row["startup_ms"] = (time.perf_counter() - start) * 1000
                startup = log.read_text(errors="replace")
                row["build_features"] = next(
                    (line for line in startup.splitlines() if "system_info:" in line), None)
                row["metal"] = metal(startup)
                row["loaded"] = footprint(worker.pid)
                try:
                    measure(address, folder, row)
                finally:
                    row["after_request"] = footprint(worker.pid)
                    row["memory_after"] = system_memory()
            finally:
                worker.terminate()
                try:
                    worker.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    worker.kill()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    bundled = Path.home() / ".docker/bin/inference/llama-server"
    parser.add_argument("--server", type=Path, default=shutil.which("llama-server") or bundled)
    parser.add_argument("--model", type=Path, default=ROOT / "models" / MODEL)
    args = parser.parse_args()
    if platform.system() != "Darwin":
        parser.error("This first profile uses macOS physical memory and Metal")
    if not args.server.is_file() or not os.access(args.server, os.X_OK):
        parser.error("Provide an executable --server /path/to/llama-server")
    if args.model.name != MODEL or not args.model.is_file():
        parser.error(f"Provide trial A with --model /path/to/{MODEL}")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    folder = ROOT / "runs" / stamp
    folder.mkdir(parents=True, mode=0o700)
    row = {"utc": stamp, "pass": False}
    try:
        run(args.server.resolve(), args.model, folder, row)
        gpu = row["metal"]
        print(f"PASS | Metal {gpu['layers']}/{gpu['total']} layers | "
              f"first visible text {row['first_visible_ms']:.1f} ms | extraction correct")
        row["pass"] = True
    except Exception as exc:
        row.update(error=type(exc).__name__, detail=str(exc))
        print(f"Failed: {exc}")
    finally:
        profile = folder / "profile.json"
        profile.write_text(json.dumps(row, indent=2) + "\n")
        print(profile)
    return 0 if row["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
