# Local Cowork session rules

1. Start at the project root. Run `python3 tools/handoff.py` and `git status --short`. With no Python, read `handoffs/CURRENT` and only the file it names. Follow the user's latest instructions.
2. Work on one task per session. Load only the relevant source files and plan sections. Consult only relevant research notes. Keep raw logs, model data and full transcripts out of handoffs.
3. When context grows, before pausing, or when blocked, overwrite the active task summary with the goal, status, relevant paths, verified facts, blockers, next command and completion check. Stay below 300 words. Mark unfinished work explicitly.
4. On completion, mark the task done. Create the next handoff with `python3 tools/handoff.py --new 003-task-name "One clear goal"` using the next free number. Fill in the template. Keep completed files for history. A new chat can resume from the pointer without replaying earlier chats.
5. Keep runtime code in Rust. Python is for experiments and developer tooling. Run the relevant checks from README.md and distinguish measured results from targets. Preserve user edits. Keep tests independent of model downloads.
6. The application runs locally. Do not send user files, prompts, answers, secrets or raw traces to remote services. For documentation boundaries see docs/ADR-001.md.
