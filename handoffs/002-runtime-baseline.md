# 002 · Verify the runtime baseline

Goal — Build the Rust CLI and establish the first real local inference measurement on the M2 Mac.

Status — Ready. No Rust toolchain, llama.cpp executable or GGUF model was available in the initial sandbox. DNS for static.rust-lang.org failed. Check again in the new environment.

Read only — README.md checks, docs/PLAN.md sections 4 and 5, src/main.rs and src/lib.rs. Check src/agents.rs if scheduler tests fail.

Verified — Python retrieval works offline. No model performance has been measured. The Rust CLI budgets input. The experimental specialist scheduler lacks a model adapter. Measure the direct route first.

Next command — `command -v cargo rustc llama-server llama-bench`. Check the tools individually if needed. Run the Rust checks in README.md. With local tools and weights, start with Qwen3.5-2B-Q5_K_M, one slot and 4096 context. Verify actual Metal offload. Use synthetic text only.

Done when — Rust checks pass and a reproducible first profile records build and model identifiers, memory, time to first visible token and extraction correctness. Keep raw runs under runs/. If blocked, record the exact missing dependency and resume this same task next session.
