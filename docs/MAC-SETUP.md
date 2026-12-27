# Start on a second Apple silicon Mac

Open the cloned `local-cowork` folder in IntelliJ IDEA with **File → Open**. Start with [README.md](../README.md). The bundled [Markdown plugin](https://www.jetbrains.com/help/idea/markdown.html) supports editing and preview. If preview is missing, check **Settings → Plugins → Installed → Markdown**.

## 1. Read the handoff

The [session rules](../AGENTS.md), [engineering plan](PLAN.md), [decisions](ADR-001.md) and [handoffs](../handoffs/) travel with Git. Open [CURRENT](../handoffs/CURRENT) and read the Markdown file it names. From the project root you can also run the following commands.

```sh
git status --short --branch
python3 tools/handoff.py
```

If you received a Git bundle instead of a clone, use the following command from the parent directory before opening the project. Adjust the path to the transferred file.

```sh
git clone -b main ~/Downloads/local-cowork.bundle local-cowork
```

A bundle is a snapshot. Its clone initially uses the bundle as `origin`. Once the shared repository is available, use `git remote set-url origin <repository-url>` with its actual clone URL and run `git fetch origin`.

## 2. Prepare the M4 Pro

Run these checks in macOS Terminal. Use native Apple silicon Python 3.10 or newer. If Apple command line tools are missing, run `xcode-select --install` and finish installation first.

```sh
xcode-select -p
python3 -c 'import platform, sys; print(platform.machine(), sys.version)'
system_profiler SPHardwareDataType | grep -E 'Chip:|Memory:'
```

The Python architecture should be `arm64`. Record the reported chip and memory with results. If needed, install Python with `brew install python`. The [Homebrew llama.cpp package](https://formulae.brew.sh/formula/llama.cpp) supplies the local worker and benchmark tools. If Homebrew is missing, follow [its installation instructions](https://brew.sh/).

```sh
brew install llama.cpp
llama-server --version
llama-server --list-devices
```

## 3. Establish a local baseline

From the project root, run the tests and the first profile.

```sh
python3 -m unittest discover -s tools -v
python3 tools/run_baseline.py
```

The helper checks private socket access, installs missing Rust tools locally, verifies the 1.44 GB trial A model and runs the Rust checks and a synthetic extraction. The first setup needs internet access. Inference uses a private Unix socket. If socket access is denied in a coding sandbox, use macOS Terminal.

Check for a passing extraction and positive Metal layer count. Find timings and memory in the printed profile path under `runs/`. See [the measurement procedure](../README.md#measure-the-first-mac-profile) for details. The original M2 used a Docker-bundled server. Homebrew may supply a different build. Record the build and keep it fixed across both model trials on the M4 Pro.

## 4. Continue on either laptop

Treat the [M2 results](../handoffs/002-runtime-baseline.md) as a separate measurement. For Task 004, run both models on the M4 Pro with the same settings before comparing them. No M4 performance has been measured in the original baseline.

Before switching machines, update the active Markdown handoff, commit the intended files and push. On the other laptop, check for local edits and run `git pull --ff-only` on a clean branch tracking the shared remote. Reopen the handoff. Keep models, raw runs, local toolchains and IDE settings on each laptop.
