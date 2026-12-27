# Local Cowork

A local folder assistant for Apple silicon, with Linux as the second target. The first workflow will turn notes and a CSV into a cited brief for review before saving.

**Current state** — Project foundation. The Rust CLI plans a context budget from token counts. The Python experiment tests retrieval on synthetic documents. Model inference, file actions and the desktop app are pending.

## Resume work

Open this directory as the project root in a new session. Ask the agent to **read AGENTS.md and resume the current handoff**. The pointer in [handoffs/CURRENT](handoffs/CURRENT) selects one small file. To inspect it locally, run `python3 tools/handoff.py`. No previous chat is required.

## Run the offline experiment

Use Python 3.10+ with SQLite FTS5. No packages or weights are required.

```sh
python3 -m unittest discover -s tools -v
python3 evals/retrieval.py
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

## Project documents

- [Approved engineering plan](docs/PLAN.md) covers the architecture, experiments, roadmap and release criteria.
- [Runtime decision](docs/ADR-001.md) explains Rust, llama.cpp and documentation boundaries.
- [Session guidelines](AGENTS.md) explain how to close one task and prepare the next.
