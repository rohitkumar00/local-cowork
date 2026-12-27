# 004 · Compare the second Mac profile

Goal — Run trial B on the M2 with identical Cedar evidence and compare it with trial A.

Status — Ready. Task 002 completed the first direct extraction. Task 003 already occupies the specialist design number. Stay on the direct route.

Read only — README.md Mac profile, docs/PLAN.md §§4–5, handoffs/002-runtime-baseline.md, evals/runtime_baseline.py, tools/run_baseline.py and their offline tests.

Verified — Apple M2, 8 GB, macOS 15.8.1. The local worker build 1 (3191462) ran trial A with 25/25 layers on Metal. One uncached 162-token input produced 40 output tokens, all three fields correct, first visible text 500.9 ms, completion 1732.5 ms. Raw profile stays in runs/20261227T165145.442862Z/. Formatting, Clippy, 8 Rust tests, the budget example and 15 Python tests passed.

Blockers — Trial B has not been measured. The current sandbox denies downloads and socket binding. Use Mac Terminal for model setup and live checks if needed. Preserve the installed trial A model and project-local Rust tools.

Next command — `ls -lh models && python3 -m unittest discover -s tools -v`. Add explicit selection and checksum verification for Qwen3.5-4B-Q4_K_M.gguf. Keep trial A as default. Run models sequentially with the same worker, evidence, sampler, one slot and 4096 context.

Done when — Record reproducible results for both profiles including actual offload, extraction, latency, memory and swap, or document a concrete trial B blocker. Preserve failed attempts. Distinguish smoke tests from the repeated screening protocol. Keep raw data local and tests independent of weights.
