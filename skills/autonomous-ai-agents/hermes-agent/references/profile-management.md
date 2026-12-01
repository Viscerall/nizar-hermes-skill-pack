# Hermes Profile Management Workflow

Profiles isolate config, skills, plugins, cron, and memory per context. Use them when you have distinct workstreams that shouldn't share state.

## When to Create a New Profile

- Distinct role: work vs study vs personal
- Different toolchains: one profile needs Notion + Airtable, another needs only arxiv + pdf
- Different memory needs: client facts vs research notes vs personal todos
- Scheduled jobs that shouldn't cross-pollinate

## Procedure

1. **Create profile directory**
   ```bash
   mkdir -p ~/.hermes/profiles/<name>/{skills,plugins,cron,memories}
   ```
   (Or use `hermes profile create <name>` if available)

2. **Switch to profile**
   ```bash
   export HERMES_HOME=~/.hermes/profiles/<name>
   hermes
   ```
   Or launch desktop app with profile flag: `hermes desktop --profile <name>`

3. **Install profile-specific skills**
   Load only what that profile needs. Example:
   ```bash
   # Work profile
   hermes skill load notion airtable github docx pdf xlsx meeting-action-items
   
   # Study profile
   hermes skill load arxiv grounded-citations llm-wiki pdf obsidian
   
   # Personal profile
   hermes skill load obsidian maps himalaya youtube-content
   ```

4. **Configure profile-specific connectors**
   ```bash
   hermes connect notion  # only in work profile
   hermes connect airtable
   ```

5. **Set up profile-specific cron**
   ```bash
   hermes cron add "daily-review" --profile work -- "hermes chat -q 'Summarize today's work'"
   ```

## Pitfalls

- **Never hardcode `~/.hermes`** in scripts — use `$HERMES_HOME` which resolves to the active profile.
- **Skills are global by default** — they install to `~/.hermes/skills/`. To make a skill profile-local, symlink or copy it into `~/.hermes/profiles/<name>/skills/`.
- **Memory is per-profile** — `memories/` directory isolates user/memory stores. Don't expect cross-profile recall.
- **Connector auth is per-profile** — `~/.hermes/profiles/<name>/.env` and `auth.json` are separate. Re-run `hermes connect` in each profile.
- **Desktop app profile switching** — the desktop app has a profile picker in settings; CLI uses `HERMES_HOME`.

## Verification

- `echo $HERMES_HOME` shows the active profile path
- `hermes skill list` shows only that profile's skills
- `hermes connect status` shows only that profile's connections
- `ls ~/.hermes/profiles/<name>/memories/` shows isolated memory files

## Example: This User's Setup

| Profile | Purpose | Key Skills | Connectors |
|---------|---------|------------|------------|
| `nizar-work` | Consultant, entrepreneur | notion, airtable, github, docx, pdf, xlsx, meeting-action-items, weekly-review-planning | Notion, Airtable |
| `nizar-study` | AI student, research | arxiv, grounded-citations, llm-wiki, pdf, obsidian | — |
| `nizar-personal` | Personal | obsidian, maps, himalaya, youtube-content | — |