---
name: installing-third-party-skills
description: "Use when installing a third-party agent skill from a repo."
---

# Installing a third-party skill

A skill from a URL is untrusted code plus instructions that will shape every later session. Read it before it can act, install it where the runtime actually looks, and prove registration rather than assuming the copy worked.

## Standing rules

- **Never run an upstream `install.sh` before reading it.** These scripts usually target another agent's directory tree; running one is a side effect you cannot describe afterwards.
- **The install name is the frontmatter `name:`, not the folder name.** A repo folder called `taste-skill` can install as `design-taste-frontend`. Registering under the folder name makes the skill invisible to the trigger that is supposed to load it.
- **Report the audited commit sha** with the result. "Installed" without provenance is not a claim anyone can check later.
- **Do not diagnose a repo as missing until you have separated a wrong URL from a broken network.** A `404` on both the repo and the owner means the path is wrong; a DNS failure means the network is. They are different problems with different fixes.

## Step 1 — Prove the repo exists before anything else

```bash
curl -s -o /dev/null -w "repo -> %{http_code}\n" https://api.github.com/repos/<owner>/<repo>
curl -s -o /dev/null -w "user -> %{http_code}\n" https://api.github.com/users/<owner>
GIT_TERMINAL_PROMPT=0 git ls-remote https://github.com/<owner>/<repo>.git | head
```

`ls-remote` is the strongest of the three: it proves the refs are readable, so a later clone failure is a local problem, not a phantom repo.

## Step 2 — Clone into a throwaway probe directory and read it

```bash
cd "$HOME" && git clone --depth 1 <url> probe && find probe -path "*/.git" -prune -o -type f -print | sort
```

Read, in this order: the tree, the `SKILL.md` frontmatter, `install.sh`, and every bundled script. The tree tells you whether the skill lives at the repo root or under `skills/<name>/` — repositories that ship several skills keep them in subdirectories, and the root `SKILL.md` will not exist.

Scan for network and execution patterns, then **read the hits in context**:

```bash
grep -rInE 'curl|wget|eval |exec\(|base64 -d|rm -rf|\.ssh|token|api[_-]?key|password' <skill_dir>/SKILL.md <skill_dir>/references/ install.sh
```

A bare keyword match is not a finding. `token` in a design skill means design token; `password` in a reference about form validation means form copy. Report what the hits actually are, not that they exist.

## Step 3 — Install by copying the whole skill folder

Find the runtime's real skills root from `skill_view(name)` → `skill_dir` instead of guessing a path; on Windows it is typically `~/AppData/Local/hermes/skills`, elsewhere under `~/.hermes` or `~/.local/share/hermes`.

```bash
SRC="$HOME/probe/skills/<folder>"
DST="$SKILLS_ROOT/<category>/<frontmatter-name>"
mkdir -p "$DST" && cp -r "$SRC"/. "$DST"/
```

Copy the **whole folder**, not just `SKILL.md`. Skills address their own support files as `<skill>/references/...`, `<skill>/scripts/...`, `<skill>/assets/...`, so a lone `SKILL.md` installs into a skill whose every pointer dangles. Exclude repo-level `tests/`, `.github/`, and CI config — they belong to the repo, not the skill.

## Step 3b — Alternative: Install via `hermes plugins install` for plugin-format repos

Some third-party repos ship as **Hermes plugins** (a `.hermes-plugin/` folder with `plugin.yaml` and `__init__.py`) rather than raw skill folders. These install via the CLI:

```bash
hermes plugins install <owner>/<repo> --enable
```

**Security scan runs automatically.** Community plugins show a verdict (CAUTION/OK) with findings. HIGH findings include destructive commands (`rm -rf`), exfiltration patterns, persistence, supply-chain, and traversal risks. Review findings before accepting. Use `--force` to override a BLOCKED verdict.

**Plugin structure expected:**
- `.hermes-plugin/plugin.yaml` with `name`, `version`, `provides_hooks`
- `.hermes-plugin/__init__.py` with `register(ctx)` that calls `ctx.register_skill()` for each skill
- `skills/<skill-name>/SKILL.md` folders at repo root

**After install:** skills appear in `skills_list` prefixed with `plugin-name:` (e.g. `superpowers:systematic-debugging`). Load via `skill_view("plugin-name:skill-name")`.

## Step 4 — Verify registration and integrity

1. `skills_list(category=...)` — the skill must appear with the frontmatter name and description. This is the only check that proves the runtime will load it.
2. `node --check` every bundled `.mjs`/`.js`, and parse every bundled JSON. A skill that ships broken scripts fails at the moment the user needs it, in the middle of their task.
3. Report the file count and total size so "installed" is a measured statement.

Leave the probe clone in place if the user wants cheap updates: `git pull` there, then re-copy. A `--depth 1` clone still pulls.

## Pitfalls

- **Native `git.exe` on Windows translates MSYS paths, so a clone can succeed into a directory your shell tools cannot see.** `/tmp/x` becomes `C:\tmp\x` and `/c/Users/...` becomes `C:\c\Users\...`; `git -C <path>` still works because it is translated identically, while `find` and `du` report the directory does not exist. `cd "$HOME"` and clone to a **relative** path — relative paths are never translated.
- **An upstream `install.sh` that symlinks into `~/.claude/skills` or `~/.codex/skills` installs nothing for Hermes.** Read the target list before running it, and skip it in favour of Step 3 rather than reporting an install that never happened.
- **A skill directory and its install name can differ**, so `skills_list` showing nothing under the folder name is not evidence the copy failed — check the frontmatter name first.
- **Overlap with existing skills is the norm, not a defect to fix silently.** Installing a third frontend-design skill when two already exist means several will compete for the same trigger; name the overlap when reporting, and tell the user to call the skill explicitly when the wrong one fires.
- **Plugin installs (`hermes plugins install`) are NOT the same as skill installs.** A plugin bundles multiple skills and registers them via a bootstrap hook (`pre_llm_call`). The plugin's skills appear namespaced (e.g. `superpowers:brainstorming`). Do not expect a plugin's skills to appear under their raw names in `skills_list`.
- **Security scan on plugin install is mandatory and non-skippable.** Community source = CAUTION verdict by default. HIGH findings (destructive `rm -rf`, exfiltration, persistence, supply-chain) require manual review. The scan checks docs, tests, and specs too — findings in test files still block. If the repo is trusted, `--force` bypasses; otherwise audit findings first.
