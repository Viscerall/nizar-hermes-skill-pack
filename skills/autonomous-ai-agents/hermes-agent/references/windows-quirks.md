# Windows-Specific Quirks

Hermes runs natively on Windows (PowerShell, cmd, Windows Terminal, git-bash
mintty, VS Code integrated terminal). Most of it just works, but a handful
of differences between Win32 and POSIX have bitten us — document new ones
here as you hit them so the next person (or the next session) doesn't
rediscover them from scratch.

### Input / Keybindings

**Alt+Enter doesn't insert a newline** — Windows Terminal (and mintty) grab it
for fullscreen before prompt_toolkit sees it. Use **Ctrl+Enter** instead (the
CLI binds it to newline on Windows; raw Ctrl+J does the same, harmlessly).
To inspect how your terminal reports a keystroke, run
`python scripts/keystroke_diagnostic.py` from the repo root.

### Config / Files

**HTTP 400 "No models provided" on first run** — `config.yaml` was saved with
a UTF-8 BOM (Notepad does this). Re-save as UTF-8 without BOM;
`hermes config edit` writes correctly.

**A text-mode rewrite of `config.yaml` converts CRLF to LF.** Hermes's config on
Windows is CRLF. A `read()` → `splitlines()` → `write()` round-trip silently
rewrites every line ending, and YAML still parses, so nothing reports an error —
the damage is a whole-file diff and a changed byte count. For a single-key edit,
back up first and replace on the raw bytes, matching the FULL line (indent
included) as the token so the match is unique:

```python
raw = open(cfg, "rb").read()
assert raw.count(token) == 1          # token = the entire line, with its indent
open(cfg, "wb").write(raw.replace(token, new_token))
```

Then confirm `raw.count(bytes([13, 10]))` is unchanged and the size delta equals
`len(new_token) - len(token)`. Prefer `hermes config set` whenever a setter
exists.

### `execute_code` / Sandbox

**WinError 10106** from the sandbox child process — it can't create an
`AF_INET` socket. Root cause is usually Hermes's env scrubber dropping
`SYSTEMROOT`/`WINDIR`/`COMSPEC` (Python's `socket` needs `SYSTEMROOT` to find
`mswsock.dll`), not a broken Winsock LSP. The `_WINDOWS_ESSENTIAL_ENV_VARS`
allowlist in `tools/code_execution_env.py` covers it; if you still hit it,
echo `os.environ` inside an `execute_code` block to confirm `SYSTEMROOT` is set.

### Testing on Windows

Prepare the checkout through PM first. With its Python 3.14, build an independent
test environment at a fresh path:

```powershell
python -m pm.build_env --source . --out .venv --group dev --group test
```

The output must not exist. Before regeneration, stop its processes and explicitly
remove only that disposable environment. Do not install into the application
payload or modify a selected dependency generation.

Run the canonical runner through Git Bash:

```bash
scripts/run_tests.sh tests/foo/test_bar.py -v --tb=short
```

The runner discovers `.venv/Scripts/python.exe`, clears credentials and
`PYTHONPATH`, and isolates each test file. For an external test environment,
set `HERMES_PYTHON` to its Python executable. PM shell activation alone does
not supply pytest after the runner clears `PYTHONPATH`.

### Path / Filesystem

**Line endings.** Git may warn `LF will be replaced by CRLF`. Cosmetic — the
repo's `.gitattributes` normalizes. Don't let editors auto-convert committed
POSIX-newline files to CRLF.

**Forward slashes work almost everywhere.** `C:/Users/...` is accepted by
every Hermes tool and most Windows APIs. Prefer forward slashes in code
and logs — avoids shell-escaping backslashes in bash.

### Tooling / PATH

**Check whether the binary is already on disk before installing it.** A running
service means its CLI is already installed — it is simply not on `PATH`.
PostgreSQL is the usual case: `which psql` fails while
`C:/Program Files/PostgreSQL/<ver>/bin/psql.exe` exists. `uv` had the same
shape (present under the Hermes `tools/` directory, absent from `PATH`).

Fix by wrapping into a directory that IS on `PATH` — Hermes puts the user's
`~/bin` first, so it wins over everything else:

```bash
mkdir -p ~/bin
printf '#!/bin/bash\nexec "/c/Program Files/PostgreSQL/18/bin/psql.exe" "$@"\n' > ~/bin/psql
chmod +x ~/bin/psql
```

Wrap the whole client set a task needs (`pg_dump`, `pg_restore`, `createdb`,
`uv`, ...), then verify with the tool's own version banner (`psql --version`,
`uv --version`) — `which` succeeding only proves the shim runs, not that the
real binary answered.

