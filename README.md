# nizar-hermes-skill-pack

Handover of a complete **Hermes Agent** skill library for **Claude Code**.

- **90 skills**: 75 profile skills + 15 process skills (superpowers plugin)
- All skills include `SKILL.md`, `references/`, `scripts/`, `templates/`, `assets/`
- Master instructions in `CLAUDE.md` (copy to `~/.claude/CLAUDE.md` or `.claude/CLAUDE.md`)

## Quick install

```bash
# Clone
git clone https://github.com/Viscerall/nizar-hermes-skill-pack.git nizar-skills && cd nizar-skills

# Option A — global (all projects)
mkdir -p ~/.claude/skills && cp -r skills/* ~/.claude/skills/

# Option B — project-scoped
mkdir -p .claude && cp -r skills/* .claude/skills/ && cp CLAUDE.md .claude/
```

> **Important:** Install the **whole skill folder**, not just `SKILL.md`. Skills
> reference their own `references/`, `scripts/`, `templates/`, `assets/` by
> relative path. A lone SKILL.md installs a skill whose every pointer dangles.

## Direct link for Claude Code

If you just want the instructions without cloning, drop this raw URL into
Claude Code:

```
https://raw.githubusercontent.com/Viscerall/nizar-hermes-skill-pack/main/CLAUDE.md
```

## Skill categories

| Category | Skills | Highlights |
|---|---|---|
| autonomous-ai-agents | 5 | claude-code, codex, computer-use, hermes-agent, opencode |
| creative | 13 | architecture-diagram, design-taste-frontend, baoyu-infographic, manim-video, p5js, popular-web-designs, humanizer, tulis-tangan, ... |
| devops | 1 | sdlc-review |
| email | 2 | email-inbox-triage, himalaya |
| media | 3 | gif-search, songsee, youtube-content |
| note-taking | 1 | obsidian |
| productivity | 15 | airtable, box, docx, google-workspace, ipb-class-scraper, notion, pdf, powerpoint, trello-task-template, xlsx, ... |
| research | 4 | arxiv, competitor-news-monitor, grounded-citations, llm-wiki |
| software-development | 25 | github, codebase-inspection, dogfood, hermes-agent-skill-authoring, installing-third-party-skills, postgres-schema-migration, systematic-debugging, test-driven-development, ... |
| web | 2 | blocked-page-recovery, tiktok-ytdlp-analysis |

Plus 15 process skills from the **superpowers** plugin (upstream:
[NouResearch/superpowers](https://github.com/NousResearch/superpowers)):
brainstorming, systematic-debugging, test-driven-debugging, writing-plans,
receiving-code-review, and more — loaded under the `superpowers:` namespace.

---

## What this is / isn't

| Included | Not included |
|---|---|
| Skill definitions, references, scripts, templates | **No secrets, tokens, API keys, credentials** |
| Conventions (IPB naming, Trello labels, file layouts) | Live cron jobs, personal memory, integration endpoints |
| Portable practices (skill-first, evidence-before-claims) | Machine-specific paths, OS quirks |

## Provenance

Exported from a Hermes Agent `default` profile on Windows 11 (git-bash/MSYS).
Every skill retains its original frontmatter (name, description, version,
author, license, tags) for upstream attribution.

## License

Each skill keeps its own license (mostly MIT). This repo is an aggregation —
no additional license is imposed.
