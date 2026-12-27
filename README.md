# Local Cowork

A local folder assistant for Apple silicon, with Linux as the second target. The first workflow will turn notes and a CSV into a cited brief for review before saving.

**Current state** — The Rust CLI plans a context budget from token counts. An experimental [multi-agent scheduler](src/agents.rs) accepts a worker adapter. The Python experiments test retrieval and [direct local inference](#measure-the-first-mac-profile) on synthetic documents. The [first M2 extraction](handoffs/002-runtime-baseline.md) passed. Rust worker integration, file actions and the desktop app are pending.

## Resume work

**On a new Mac**, start with [Apple silicon setup in IntelliJ IDEA](docs/MAC-SETUP.md). All project documentation lives in Markdown in this repository.

Open this directory as the project root in a new session. Ask the agent to **read AGENTS.md and resume the current handoff**. The pointer in [handoffs/CURRENT](handoffs/CURRENT) selects one small file. To inspect it locally, run `python3 tools/handoff.py`. No previous chat is required.

**When to switch** — Start a new chat after a completed task or before an unrelated one. If the context meter is visible, checkpoint around 70% used and switch near 80% at a safe stopping point. If context is tight mid-task, refresh the same handoff first. See [session rules](AGENTS.md).

## Run the offline experiment

Use Python 3.10+ with SQLite FTS5. No packages or weights are required.

```sh
python3 -m unittest discover -s tools -v
python3 evals/retrieval.py
python3 evals/decomposition.py
```

The [first experiment](docs/EXPERIMENT-001.md) compares line-only retrieval with adding filenames and headings. It uses [synthetic inputs](evals/workspace/) and [labeled cases](evals/cases.json).

## Check the Rust CLI

Use stable Rust with Cargo, rustfmt and Clippy.

```sh
cargo fmt --check
cargo clippy --offline --all-targets -- -D warnings
cargo test --offline
cargo run --offline -- budget 1280 1200 900 600
```

The first count is the rendered input before evidence. Remaining counts represent ranked passages including their delimiters. With 4,096 tokens and 768 reserved for output, the example has 2,048 tokens for evidence. Expect zero-based indices `[0, 2]`. The second passage does not fit. The future runtime must tokenize the final assembled prompt again and surface any missing evidence.

## Measure the first Mac profile

For a new Apple silicon Mac with Python 3.10+, Xcode command line tools and the local server described below, run this from the project root in macOS Terminal.

```sh
python3 tools/run_baseline.py
```

The helper checks private socket access before downloading anything. It reuses installed Rust tools or installs [rustup](https://rust-lang.github.io/rustup/installation/other.html) and stable Rust under `.local-tools/` without editing shell profiles. It checks the installer against the published checksum and verifies the [pinned trial A file](https://huggingface.co/unsloth/Qwen3.5-2B-GGUF/blob/7938c998e44eb9f079e01a966c2d1431c6b8ef16/Qwen3.5-2B-Q5_K_M.gguf) (1.44 GB) before use. An existing mismatched file stops setup. The helper runs the Rust checks and the local measurement, saving their output in `runs/checks-*.log`. A failed Rust check still allows the measurement to run. Repeat the command to reuse verified dependencies.

For the [Rust checks](#check-the-rust-cli) alone, activate the project-local toolchain in the current shell if the helper installed it.

```sh
export CARGO_HOME="$PWD/.local-tools/cargo" RUSTUP_HOME="$PWD/.local-tools/rustup"
export PATH="$CARGO_HOME/bin:$PATH" RUSTUP_TOOLCHAIN=stable
```

### Manual offline run

Use the verified trial A model in `models/` and a local Qwen3.5-capable Metal build of `llama-server` with permission to bind a private Unix socket. The experiment looks on `PATH` and then in `~/.docker/bin/inference/`. To repeat Task 002 on the original Mac, select the bundled worker explicitly.

```sh
python3 evals/runtime_baseline.py --server "$HOME/.docker/bin/inference/llama-server"
```

For a like-for-like replay, compare the profile with these Task 002 identifiers. Worker build 1 (`3191462`) used AppleClang 17.0.0.17000013 on Darwin arm64 with embedded Metal.

| Artifact | SHA-256 |
|---|---|
| `llama-server` executable | `ee3a8e7bf2405c914e35e14cf88d3e23588744ba4635a5b5c8edd4b6a5b945c8` |
| `Qwen3.5-2B-Q5_K_M.gguf` | `1885b3a9195f8cc09da9a7a7a75afdc1e8d5cbf9fc4a499c3961dddea37098ac` |
| Rendered Cedar prompt | `968bc0c2ca6dcb53a11e06846e2c640738765ab79970d2800eb40c521d6b7182` |

This offline experiment starts one fresh worker with 4,096 tokens and no projector. It verifies Metal allocation and offloaded layers, checks the rendered non-thinking template, and counts the exact input tokens before sending the two synthetic Cedar notes directly. The answer must match the approved date and both owners. The worker stops after the attempt.

Inspect the printed `runs/<UTC>/profile.json` path and the adjacent server log. Keep raw files local. Startup includes worker initialization. First visible text and completion are timed from the uncached generation request, excluding template rendering and tokenization. The physical footprint peak covers the worker's lifetime. Metal buffers share memory with the process and should not be added to it. Missing system readings are null. This single smoke test cannot establish the [screening or beta targets](docs/PLAN.md#5-evaluation-and-performance-experiments).

## Project documents

- [Approved engineering plan](docs/PLAN.md) covers the architecture, experiments, roadmap and release criteria.
- [Runtime decision](docs/ADR-001.md) explains Rust, llama.cpp and which data stays local.
- [Selective multi-agent design and experiment 002](docs/ADR-002.md) describes the direct route, specialist roles and promotion criteria.
- [Retrieval experiment](docs/EXPERIMENT-001.md) and [M2 runtime baseline](handoffs/002-runtime-baseline.md) record the first measurements.
- [Session guidelines](AGENTS.md) explain how to close one task and prepare the next.
