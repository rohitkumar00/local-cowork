# Local Cowork session rules

1. Start at the project root. Run `python3 tools/handoff.py` and `git status --short`. With no Python, read `handoffs/CURRENT` and only the file it names. Follow the user's latest instructions.
2. Work on one task per session. Load only the relevant source files and plan sections. Keep documentation, research, decisions and handoffs in Markdown in this repository. Keep raw logs, model data and full transcripts out of handoffs.
3. When context grows, before pausing, or when blocked, overwrite the active task summary with the goal, status, relevant paths, verified facts, blockers, next command and completion check. Stay below 300 words. Mark unfinished work explicitly.
4. On completion, mark the task done. Create the next handoff with `python3 tools/handoff.py --new 004-task-name "One clear goal"` using the next free number. Fill in the template. Keep completed files for history. A new chat can resume from the pointer without replaying earlier chats.
5. Keep runtime code in Rust. Python is for experiments and developer tooling. Run the relevant checks from README.md and distinguish measured results from targets. Preserve user edits. Keep tests independent of model downloads.
6. The application runs locally. Do not send user files, prompts, answers, secrets or raw traces to remote services. For documentation boundaries see docs/ADR-001.md.

## When to recommend a new session

- Start fresh after a task passes its completion checks and the next handoff is ready. Also start fresh before switching to an unrelated workstream.
- For long tasks, checkpoint at about 70% context used if the meter is visible. Recommend a fresh session at the next safe stopping point around 80%, or sooner if a compaction warning appears. These are guidelines. Never guess a percentage.
- Without a meter, checkpoint when repeated log review or re-reading earlier decisions starts displacing the active goal. Resume the same file after a blocker or mid-task checkpoint.
- Before recommending a switch, save verification results and the exact next command, then run `python3 tools/handoff.py`. Tell the user which task to resume and provide the one-line restart prompt. Continue authorized work until a safe handoff. Opening a fresh chat is manual.
