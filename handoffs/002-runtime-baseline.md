# 002 · Verify the runtime baseline

Goal — Build the Rust CLI and verify a real direct extraction on the M2 Mac.

Status — **Done, 2026-12-27.** All Task 002 checks passed. Rust 1.101.0 passed formatting, Clippy, 8 tests and the budget example [0, 2]. All 15 offline Python tests and both retrieval experiments ran successfully.

Reproduce — See README.md for artifact hashes and setup. Run `python3 evals/runtime_baseline.py --server "$HOME/.docker/bin/inference/llama-server"` in Mac Terminal. Local profile `runs/20261227T165145.442862Z/profile.json`. The earlier attempt stopped before generation because the parser missed MTL0_Mapped. It remains recorded as failed.

Verified — Apple M2, 8 GB, macOS 15.8.1, llama-server 1 (3191462), Qwen3.5-2B-Q5_K_M. One slot, 4096 context, non-thinking template, temperature 0, seed 42, 768 output reserve. Metal offloaded 25/25 layers. No tool calls, retries, cached tokens or truncation.

Measured — Worker ready in 1.158 s. For 162 input and 40 output tokens, first visible text took 500.9 ms and completion 1732.5 ms after submission. Prompt processing reached 323.86 tokens/s and generation 32.48 tokens/s. Cedar extraction matched all three fields in 1/1 completed requests.

Memory — Darwin worker physical footprint rose from 114.77 to 119.71 MiB peak. Separately, llama.cpp reported 1934 MiB of Metal allocations including a 1358.30 MiB mapped model buffer. These figures overlap. System swap used stayed at 1410.44M.

Limits — One short request cannot establish typical latency, sustained memory behavior or beta readiness. Follow CURRENT for the next task.
