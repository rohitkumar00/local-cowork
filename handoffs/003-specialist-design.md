# 003 · Selective specialist design

Goal — Add optional multi-agent scheduling and session switch guidance.

Status — Design and scheduler scaffold complete. This planning task ran before the pending runtime baseline. Keep CURRENT on 002.

Verified — Six Python tests passed. Experiment 002 measured lower recall from naive splitting at three and five lines. See docs/ADR-002.md. Session triggers live in AGENTS.md.

Blockers — Rust and the worker are unavailable here. Rust tests and live quality comparisons are pending.

Next — Resume 002 for the direct baseline. Integrate the specialist worker after the tool broker exists. Use 004 for the next unused task number.
