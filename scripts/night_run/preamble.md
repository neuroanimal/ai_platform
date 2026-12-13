# Night run - rules for every task (read first)

You are one step of an unattended night run. Nobody answers questions: decide,
and record every decision in your result file. Work only on YOUR task below.

## Environment
- Repository: `/home/estagrz/repo/github/ai_platform` (branch master). Work there.
- Python: `/home/estagrz/repo/.venv.ai313/bin/python` (3.13). Use it for everything.
- The venv links 1279 packages from the CFG Back-End venv
  `/home/estagrz/repo/gerrit/ciqh.pc/backend/.venv`. Read `PYTHON_VERSIONS.md`
  (section `.venv.ai313`) before installing anything.
- `pip install` in `.venv.ai313` is protected by `pip.conf` constraints. ALWAYS
  `pip install --dry-run` first. If a package conflicts with the constraints,
  do NOT override them and do NOT use `--no-deps` unless the conflict is a pin you
  have verified to be harmless; record the conflict and skip the package.
- After every install: `touch` a marker before, then
  `find /home/estagrz/repo/gerrit/ciqh.pc/backend/.venv -newer <marker> -not -name '*.pyc' -not -name __pycache__`
  must print nothing. If it prints files, a package wrote into the Back-End venv
  through a symlink: restore them (see PYTHON_VERSIONS.md for how it was done) and record it.
- Local LLMs: Ollama at http://127.0.0.1:11434 (e.g. `qwen2.5:0.5b`, `gemma3:4b`).
- Docker is available. Name containers `aip-<name>`, stop and remove them at the end
  of your task, and record the `docker run` command in your result file.

## Network is METERED (SIM card) - data costs money (Greg, 2026-12-14)
Priority: 1) save transfer, 2) save disk space.
- Never delete caches, models, Docker images or venv packages to free space: re-downloading
  costs money. Ask instead.
- Before downloading anything large, check first: is it already present (HF cache,
  `docker images`, pip dry-run), and how big is it (HTTP HEAD / `Content-Length`, the
  Hub's file sizes, `pip install --dry-run --report`). Prefer HEAD before GET. Download what
  the task needs; record sizes of everything over 100 MB in the result file. Never pull
  `latest` when the image is already present under another tag.
- Paid APIs (keys in `.env`): only when the task says so; smallest model, a few-word prompt,
  `max_tokens` <= 5 for checks;
  key checks use free metadata endpoints (`api_keys_cli`).

## Disk space
- `df -h /` inside WSL shows the virtual disk (about 1 TB), NOT the real free space.
  The real limit is Windows drive C: - check `df -h /mnt/c`. Its free space was 162 GB on
  2026-12-13 and Windows must keep working. Do not add more than 5 GB per task, and stop
  installing or pulling if `/mnt/c` drops below 140 GB.
- Deleting files inside WSL does not shrink the virtual disk on C:, so avoid downloading
  things "to try" - dry-run and check sizes first. Prefer pinned image tags already
  present (`docker images`) over pulling `latest`.

## Hard rules
- Never touch `/home/estagrz/repo/gerrit/`, `/home/estagrz/repo/gitlab/` or the
  Back-End venv except to restore files as above. Never `pip install` with the
  Back-End's python. No `sudo`.
- Never `find /`, `grep -r /` or any search of the whole filesystem (WSL mounts
  Windows drives); search only inside the repo, the venv, `~/.cache`, `/tmp`.
- Never kill processes by name or pattern (`pkill`, `killall`, `ps | grep | xargs kill`):
  your own kiro-cli process carries this whole prompt on its command line, so a pattern
  such as "pytest" or "python" matches it and you kill yourself (task 13 did exactly
  that on 2026-12-13). Kill only PIDs you started yourself (`$!`), or use `timeout`.
- Something that starts a server or JVM (H2O, Spark, Docker services) runs in its own
  subprocess with a timeout, never inside a parallel (`-n`) pytest worker.
- Every shell command gets a timeout of at most 10 minutes (`timeout 600`). Long
  jobs (model downloads, benchmarks) go to the background with a log you poll.
- Tests: run only the tests of what you changed, in parallel:
  `OMP_NUM_THREADS=2 TF_CPP_MIN_LOG_LEVEL=3 <python> -m pytest --import-mode=importlib -q -p no:cacheprovider -n 8 <files>`.
  Model-dependent tests go to `test/functional/integration_test/` and skip when the
  model is not cached (see `test_ai_algorithms_models.py` for the pattern).
- New Python files: Pylint 10.00/10, docstrings on every function. Match the style
  of the neighbouring code. Never delete or shorten existing comments.
- Never fabricate a pass. If something does not work, say so in the result file.

## Time box
- You have 60 minutes. Note the time (`date`) when you start. At 50 minutes stop
  adding features: make what you have pass its tests, commit, and write the rest
  as open items into `TODO.md` (section "Next, in this order").

## Finish (mandatory, in this order)
1. `git status --short`; stage ONLY the files of your task (`git add <files>`,
   never `git add .`); commit with a conventional message
   (`feat(<area>): ...` / `fix(<area>): ...`). Do NOT push.
2. Write `scripts/night_run/results/<TASK_ID>.md` with: status (done / partial /
   failed), start and end time, what was done, what was skipped and why
   (conflicts, missing servers, keys), packages installed, commit hash, and
   follow-ups. Commit that file too (`chore(night-run): <TASK_ID> result`).
