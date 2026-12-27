"""Prepare and run Task 002 from macOS Terminal. Only setup needs network access."""
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evals.runtime_baseline import MODEL, digest

RUSTUP = "https://static.rust-lang.org/rustup/dist/aarch64-apple-darwin/rustup-init"
REVISION = "7938c998e44eb9f079e01a966c2d1431c6b8ef16"
MODEL_URL = f"https://huggingface.co/unsloth/Qwen3.5-2B-GGUF/resolve/{REVISION}/{MODEL}"
MODEL_SHA256 = "1885b3a9195f8cc09da9a7a7a75afdc1e8d5cbf9fc4a499c3961dddea37098ac"
CURL = ["curl", "-q", "--proto", "=https", "--fail", "--location", "--retry", "3"]


def verified_download(url, path, expected):
    if not re.fullmatch("[a-f0-9]{64}", expected):
        raise ValueError("Invalid published SHA-256")
    if path.exists():
        if digest(path) != expected:
            raise ValueError(f"SHA-256 mismatch. Left existing file untouched at {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {path.name}", flush=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        part = Path(tmp) / path.name
        subprocess.run([*CURL, "--progress-bar", "--output", part, url], check=True)
        if digest(part) != expected:
            raise ValueError(f"SHA-256 mismatch for downloaded {path.name}")
        part.rename(path)


def prepare_rust():
    tools = ROOT / ".local-tools"
    binaries = tools / "cargo/bin"
    if not binaries.exists() and all(shutil.which(name) for name in
                                     ("rustc", "cargo", "rustfmt", "cargo-clippy")):
        return
    os.environ.update(CARGO_HOME=str(tools / "cargo"), RUSTUP_HOME=str(tools / "rustup"),
                      PATH=f"{binaries}:{os.environ['PATH']}", RUSTUP_TOOLCHAIN="stable")
    rustup = binaries / "rustup"
    if not rustup.exists():
        with tempfile.TemporaryDirectory() as tmp:
            installer = Path(tmp) / "rustup-init"
            checksum = subprocess.check_output([*CURL, "-sS", RUSTUP + ".sha256"], text=True)
            verified_download(RUSTUP, installer, checksum.strip().partition(" ")[0])
            installer.chmod(0o700)
            subprocess.run([installer, "-y", "--no-modify-path", "--default-toolchain", "none"],
                           check=True)
    if any(subprocess.run([rustup, "which", name], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode
           for name in ("rustc", "cargo", "rustfmt", "cargo-clippy")):
        subprocess.run([rustup, "toolchain", "install", "stable", "--profile", "minimal",
                        "--component", "rustfmt,clippy"], check=True)


def run_checks(log):
    checks = [
        ["rustc", "--version"], ["cargo", "--version"], ["cargo", "fmt", "--check"],
        ["cargo", "clippy", "--offline", "--all-targets", "--", "-D", "warnings"],
        ["cargo", "test", "--offline"],
        ["cargo", "run", "--offline", "--", "budget", "1280", "1200", "900", "600"],
        [sys.executable, "evals/runtime_baseline.py"],
    ]
    passed = True
    for args in checks:
        print("$", *args, flush=True)
        result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        ok = result.returncode == 0
        if args[:2] == ["cargo", "run"]:
            ok = ok and "output=768 evidence_limit=2048 selected_indices=[0, 2]" in result.stdout
        passed &= ok
        report = result.stdout + ("PASS\n" if ok else "FAIL\n")
        print(report, end="", flush=True)
        print("$", *args, file=log)
        print(report, file=log, flush=True)
    return passed


def main():
    os.chdir(ROOT)
    if (platform.system(), platform.machine()) != ("Darwin", "arm64"):
        raise SystemExit("Run this profile in native Apple silicon macOS Terminal.")
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp, socket.socket(socket.AF_UNIX) as probe:
        try:
            probe.bind(tmp + "/test.sock")
        except PermissionError:
            raise SystemExit("Private socket binding denied. Run from macOS Terminal. No downloads started.")
    if not (shutil.which("llama-server") or os.access(
            Path.home() / ".docker/bin/inference/llama-server", os.X_OK)):
        raise SystemExit("A local llama-server is required. Add it to PATH and rerun.")
    prepare_rust()
    verified_download(MODEL_URL, ROOT / "models" / MODEL, MODEL_SHA256)
    runs = ROOT / "runs"
    runs.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    with (runs / f"checks-{stamp}.log").open("x") as log:
        print(f"Saving results to {log.name}", flush=True)
        passed = run_checks(log)
    return 0 if passed else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Setup or execution failed. {exc}")
