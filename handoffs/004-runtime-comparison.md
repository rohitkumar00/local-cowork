# 004 · Compare the second Mac profile

Goal — Compare trials A and B on the same Mac with identical Cedar evidence. On the M4 Pro, measure both trials locally and keep the M2 results separate.

Status — Ready. Task 002 completed the first direct extraction. Task 003 already occupies the specialist design number. Stay on the direct route.

Read only — README.md Mac profile, docs/PLAN.md §§4–5, handoffs/002-runtime-baseline.md, evals/runtime_baseline.py, tools/run_baseline.py and their offline tests.

Verified — Apple M2, 8 GB, macOS 15.8.1. The local worker build 1 (3191462) ran trial A with 25/25 layers on Metal. One uncached 162-token input produced 40 output tokens, all three fields correct, first visible text 500.9 ms, completion 1732.5 ms. Raw profile stays in runs/20261227T165145.442862Z/. Formatting, Clippy, 8 Rust tests, the budget example and 15 Python tests passed.

Blockers — Trial B has not been measured. The original sandbox denied downloads and socket binding. Use Mac Terminal for live checks if needed. Raw runs, models and toolchains stay on each machine.

Next command — `python3 -m unittest discover -s tools -v`. On the M4 Pro, follow docs/MAC-SETUP.md and measure trial A locally first. Add explicit selection and checksum verification for Qwen3.5-4B-Q4_K_M.gguf. Keep trial A as default. Compare both on the same Mac and worker with identical evidence, sampler, one slot and 4096 context.

Done when — Record reproducible results for both profiles including actual offload, extraction, latency, memory and swap, or document a concrete trial B blocker. Preserve failed attempts. Distinguish smoke tests from the repeated screening protocol. Keep raw data local and tests independent of weights.
