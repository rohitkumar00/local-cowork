"""Offline checks. No server, model, network or Mac required."""
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evals import runtime_baseline as baseline


PROMPT = "notes<|im_start|>assistant\n<think>\n\n</think>\n\n"
END = {"stop": True, "tokens_predicted": 25, "tokens_evaluated": 3}


def event(**data):
    return b"data: " + json.dumps(data).encode() + b"\n"


class BaselineTests(unittest.TestCase):
    def test_private_worker_http(self):
        response = b"HTTP/1.1 200 OK\r\nConnection: close\r\n\r\n"
        with patch.object(baseline.socket, "socket") as socket:
            worker = socket.return_value
            worker.makefile.return_value = io.BytesIO(response + event(content="{}", **END))
            answer, _, end = baseline.request("/tmp/test.sock", "/completion", {"stream": True})
            socket.assert_called_once_with(baseline.socket.AF_UNIX)
            worker.connect.assert_called_once_with("/tmp/test.sock")
            self.assertEqual((answer, end["tokens_predicted"]), ("{}", 25))

    def test_requires_actual_metal_offload(self):
        gpu = "load_tensors: offloaded 24/25 layers to GPU\n"
        metal = "load_tensors: Metal_Mapped model buffer size = 1234.56 MiB"
        self.assertEqual(baseline.metal(gpu + metal),
                         {"layers": 24, "total": 25, "model_buffer_mib": 1234.56})
        for log in (gpu + "Metal device found", metal, gpu.replace("24/", "0/") + metal,
                    gpu + metal.replace("Metal", "CPU")):
            with self.subTest(log=log), self.assertRaises(RuntimeError):
                baseline.metal(log)

    def test_m2_mapped_buffer_ignores_cpu_and_compute_buffers(self):
        log = """load_tensors: offloaded 25/25 layers to GPU
load_tensors:   CPU_Mapped model buffer size =   397.85 MiB
load_tensors:  MTL0_Mapped model buffer size =  1358.30 MiB
sched_reserve:       MTL0 compute buffer size =   509.02 MiB"""
        self.assertEqual(baseline.metal(log),
                         {"layers": 25, "total": 25, "model_buffer_mib": 1358.30})
        with self.assertRaises(RuntimeError):
            baseline.metal(log.replace("MTL0_Mapped", "CPU_Mapped"))

    def test_first_visible_excludes_progress_and_whitespace(self):
        clock = [0]

        def stream():
            for line in (b": heartbeat", b"\n", event(progress=0.4),
                         event(content=" \n"), event(content="{"), event(content="}", **END)):
                clock[0] += 1
                yield line

        with patch.object(baseline.time, "perf_counter", side_effect=lambda: clock[0]):
            answer, first, _ = baseline.read_stream(stream())
        self.assertEqual((answer.strip(), first), ("{}", 5))

    def test_incomplete_and_error_streams_fail(self):
        for lines in ([event(**END)], [event(content="{}"), b"data: [DONE]"],
                      [event(content="{}", truncated=True, **END)],
                      [event(content="{}", stop_type="limit", **END)], [event(error="oops")]):
            with self.subTest(lines=lines), self.assertRaises(RuntimeError):
                baseline.read_stream(lines)

    def test_admission_blocks_generation(self):
        cases = [
            [{"prompt": "notes<|im_start|>assistant\n<think>\n"}],
            [{"prompt": PROMPT}, {"tokens": [1] * (baseline.CONTEXT - baseline.OUTPUT + 1)}],
        ]
        for replies in cases:
            with tempfile.TemporaryDirectory() as tmp, \
                    patch.object(baseline, "request", side_effect=replies) as request:
                with self.assertRaises(RuntimeError):
                    baseline.measure("worker.sock", Path(tmp), {})
                self.assertEqual(request.call_count, len(replies))

    def test_measured_request_and_exact_fields(self):
        correct = {"documentation": "Mira", "release_testing": "Dev", "approved_date": "2026-06-24"}
        for answer in (correct, dict(correct, approved_date="2026-06-18"), dict(correct, extra="x")):
            replies = [{"prompt": PROMPT}, {"tokens": [1, 2, 3]}, (json.dumps(answer), 1.2, END)]
            row = {}
            with tempfile.TemporaryDirectory() as tmp, \
                    patch.object(baseline, "request", side_effect=replies) as request, \
                    patch.object(baseline.time, "perf_counter", side_effect=[1, 1.5]):
                if answer == correct:
                    baseline.measure("worker.sock", Path(tmp), row)
                else:
                    with self.assertRaisesRegex(RuntimeError, "Incorrect extraction"):
                        baseline.measure("worker.sock", Path(tmp), row)
                self.assertEqual(row["extraction_correct"], answer == correct)
                self.assertAlmostEqual(row["first_visible_ms"], 200)
                self.assertEqual(row["completion_ms"], 500)
                self.assertEqual(request.call_args.args[1], "/completion")
                payload = request.call_args.args[2]
                self.assertEqual(payload["prompt"], [1, 2, 3])
                self.assertFalse(payload["cache_prompt"])
                self.assertNotIn("Mira", json.dumps(payload["json_schema"]))
