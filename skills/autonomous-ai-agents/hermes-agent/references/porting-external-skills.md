# Porting an External Agent Skill into Hermes

Use when installing and adapting a skill that was written for a DIFFERENT agent host —
Claude Code, Cursor, Codex CLI, Gemini CLI — so it actually runs inside Hermes.
Most such projects ship per-host variants (`skill-<platform>.md`) or an installer with a
platform list; your job is to run that installer, then repair the host-specific constructs
it left behind.

This is NOT about authoring an in-repo skill (see `hermes-agent-skill-authoring`) and not
about delegating work TO another agent CLI (see the `claude-code` / `codex` / `opencode` skills).

## Procedure

1. **Install through the project's own installer — do not hand-copy files.**
   Look for `install.py`, `skillgen.py`, or a `--platform` flag before writing anything.
   Many already carry a Hermes target; use it, because it places the SKILL.md *and* its
   `references/` sidecar together.

   ```bash
   python -m <pkg> install --platform hermes
   ```

   Target directory is `$HERMES_HOME/skills/<name>/` (on Windows:
   `%LOCALAPPDATA%\hermes\skills\<name>\`).

2. **Confirm the loader sees it.**
   `skill_view(name='<name>')` must return `readiness_status: available` and list the
   reference files under `linked_files`. Discovery in the system-prompt index is cached for
   the running session — `skill_view` works immediately, index-based auto-loading picks the
   skill up in the next session. That caching is expected, not a failed install.

3. **Grep the installed SKILL.md for host-specific constructs and repair each one.**
   Substitute the following, then re-grep to confirm none survive:

   | Construct written for another host | Repair for Hermes |
   |---|---|
   | `Agent` tool, `subagent_type="general-purpose"`, "dispatch all calls in one message" | `delegate_task(tasks=[...])` — every chunk as its own entry in ONE call; that single call is what makes them parallel |
   | "`Explore` subagents are read-only and silently drop results" | Hermes children have file tools; the equivalent failure is a child that never writes its output, so put the ABSOLUTE output path in each child's `context` and verify the file exists afterwards |
   | "read token counts from the Agent result's `usage` field" | Hermes children return a summary, not token usage. Degrade gracefully (merge zeros) instead of stalling on a field that is never there |
   | Bare `python3` in fenced bash | Resolve an interpreter that already imports the package (see below) — do not assume `python3` exists |
   | Bare CLI assumed on `PATH` (`mytool export html`) | `"$(cat <outdir>/.<pkg>_python)" -m <pkg> <subcommand>` |
   | `which <cli>` / `uv tool run --from <pkg>` install chains | Keep them as a fallback, but prepend a fast path that wins when the package is already importable |
   | `~/.claude/...`, `CLAUDE.md` wiring, host-specific hooks | `$HERMES_HOME/...`; drop the hook sections or repoint them at Hermes equivalents |

   The interpreter fast path that works on a host without the CLI on `PATH` — insert it
   *before* the upstream chain so the original resolution still runs on hosts upstream supports:

   ```bash
   PYTHON=""
   if [ -f <outdir>/.<pkg>_python ]; then
       _CACHED=$(cat <outdir>/.<pkg>_python)
       [ -n "$_CACHED" ] && "$_CACHED" -c "import <pkg>" 2>/dev/null && PYTHON="$_CACHED"
   fi
   if [ -z "$PYTHON" ] && command -v python >/dev/null 2>&1 && python -c "import <pkg>" 2>/dev/null; then
       PYTHON="python"
   fi
   ```

   **Prepend, don't rewrite.** Keeping upstream's `uv`/shebang/pip chain intact below your
   fast path means the skill still installs correctly on the Mac/Linux hosts its author
   targeted, while this host short-circuits it.

4. **Record the adaptation in the skill body itself**, as a blockquote note on the step it
   affects (`> **Hermes host note:** invoke everything as ...`). A future session reads the
   step, not this reference, so the note has to live where the step is.

## Verification — execute the skill's own fenced bash blocks

Reading a fenced block does not tell you it runs; a broken Step 1 reads perfectly.
Extract each ```bash block, substitute its placeholders, and run them **in order** in a
scratch project directory, asserting `exit 0` at every step:

```python
import re, pathlib
sk = pathlib.Path(SKILL_PATH).read_text(encoding="utf-8")
def block_between(start, end):
    seg = re.search(re.escape(start) + r"(.*?)" + re.escape(end), sk, re.S).group(1)
    return re.search(r"```bash\n(.*?)```", seg, re.S).group(1)
# then, per step: substitute placeholders and run with the terminal tool in the project dir
code = block_between("### Step 2 - Detect files", "Omit any category").replace("INPUT_PATH", ".")
```

Substitute every placeholder the skill uses (`INPUT_PATH`, `IS_DIRECTED`, `LABELS_DICT`,
`SPEC_PATH`, `CHUNK_PATH`) — an unsubstituted literal left in a block is a silent no-op that
looks like success. Run the whole chain against a 2-3 file scratch corpus first; it is fast
and it exercises every step. Then run it once against a real corpus to confirm output quality
(node/edge/community counts, report sections populated).

## Pitfalls

- **Steps are order-dependent and share state through a sidecar file.** These skills write an
  interpreter path and a scan root into a hidden file in the output dir, and every later block
  reads that file. Running a later block first fails `exit 127` / `command not found` even
  though the block itself is correct — always run the interpreter step in the project dir first.
- **Every fenced block uses a RELATIVE output path.** `cd` to the project root before running
  any block. Running from `$HOME` scatters the output directory all over the home tree.
- **Never wrap a skill's blocks in `set -e` when testing them.** An assignment whose command
  substitution exits non-zero (`VAR=$(which <cli>)` on a host where the CLI is not on `PATH`)
  aborts the whole script under `set -e`, manufacturing a failure the block itself tolerates.
  Test harnesses that add `set -e` produce false negatives — the first probe you run should be
  the block alone.
- **A skill for a code-only corpus needs no API key.** When the ported skill's LLM path is
  "the host agent is the LLM", a code-only run is fully deterministic and free; the subagent
  dispatch path only matters for docs/papers/images. Say so rather than letting a missing
  provider key look like a blocker.
- **Don't leave the scratch corpus behind.** Delete the probe directories when done — a stray
  `<pkg>-out/` next to real work gets picked up by later runs as if it were project output.
