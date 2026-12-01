# CLAUDE.md — Nizar Adi Saputra's skill pack

Handover of a full Hermes Agent skill library: **90 skills** (75 profile + 15
process/superpowers skills), plus the conventions and preferences they were
tuned to.

## Quick start

```bash
git clone https://github.com/Viscerall/nizar-hermes-skill-pack.git nizar-skills && cd nizar-skills

# Option A — global for Claude Code (every project)
mkdir -p ~/.claude/skills && cp -r skills/* ~/.claude/skills/

# Option B — project-scoped
mkdir -p .claude && cp -r skills/* .claude/skills/ && cp CLAUDE.md .claude/
```

Claude Code auto-discovers skills in `~/.claude/skills/<name>/SKILL.md`.
The **trigger name is the frontmatter `name:` field**, not the folder name —
they differ for some skills (e.g. folder `design-taste-frontend` stays the
same, but `taste-skill` installs as `design-taste-frontend`). Always read the
frontmatter when a skill doesn't fire.

> **Copy the whole folder**, never just `SKILL.md`. Skills address their own
> `references/`, `scripts/`, `templates/`, and `assets/` by relative path; a
> lone SKILL.md installs a skill whose every pointer dangles.

## Layout

```
skills/                 75 profile skills, grouped by category
  <category>/<skill>/SKILL.md  + references/ scripts/ templates/ assets/
plugins/superpowers/    15 process skills (upstream: NousResearch/superpowers)
CLAUDE.md               this file
SKILLS.md               flat index of every skill
```

---

## How the skills are meant to be used

These skills were authored for an agent that must **load a skill before acting**
on the matching task. The operating rules they encode:

- **Skill-first.** Before any creative/building/debugging work, load the
  matching skill and follow it exactly. "This is a simple question" is not an
  exemption.
- **Process skills before implementation skills.** Brainstorming and
  systematic-debugging set the approach; the domain skill executes it.
- **Evidence before claims.** Never report "done", "passing", or "merged"
  without fresh tool output proving it.
- **Whole-folder installs, verify registration.** Prove the skill loads; don't
  assume a copy worked.

## Standalone conventions (apply even without a skill)

- Prefer direct HTTP / APIs / terminal over browser automation. Playwright is
  a last resort.
- Never type or ask for passwords, API keys, card numbers, or 2FA codes.
- Files delivered to the user are referenced by absolute path or URL.
- Answer style: concise, plain, no filler. Action over explanation.

## Domain conventions baked into these skills

**Academic (IPB)**
- Course folder: `Materi_Kuliah/<COURSE_CODE>_<Course_Name>/`
- File naming: `KODE_MK - K## - Title.ext` (lecture), `- P## -` (practicum),
  `- RPS -` (contract), `- REF -` (reference)
- Downloads converted to PDF; submissions keep their original filenames.

**Task tracking (Trello)**
- Due dates stored as 23:59 WIB (= 16:59 UTC).
- Urgency buckets: URGENT ≤24h, HIGH ≤2d, MEDIUM ≤7d, LOW >7d.
- Labels: `nizuy` (blue), `vanyuy` (pink).

---

## Skill index (75 profile skills)

#### Apple (4)

| Skill | Description |
|---|---|
| `apple-notes` | Manage Apple Notes via memo CLI: create, search, edit. |
| `apple-reminders` | Apple Reminders via remindctl: add, list, complete. |
| `findmy` | Track Apple devices/AirTags via FindMy.app on macOS. |
| `imessage` | Send and receive iMessages/SMS via the imsg CLI on macOS. |

#### Autonomous Ai Agents (5)

| Skill | Description |
|---|---|
| `claude-code` | Delegate coding to Claude Code CLI (features, PRs). |
| `codex` | Delegate coding to OpenAI Codex CLI (features, PRs). |
| `computer-use` | Drive the desktop background-first; escalate on signal. |
| `hermes-agent` | Use, configure, theme, extend, and orchestrate Hermes Agent. |
| `opencode` | Delegate coding to OpenCode CLI (features, PR review). |

#### Creative (13)

| Skill | Description |
|---|---|
| `architecture-diagram` | Dark-themed SVG architecture/cloud/infra diagrams as HTML. |
| `ascii-video` | ASCII video: convert video/audio to colored ASCII MP4/GIF. |
| `baoyu-infographic` | Infographics: 21 layouts x 21 styles (信息图, 可视化). |
| `buka-spotify` | Use when Nizar asks to open Spotify on this Windows machine, or when Spotify shows a black window / "Reload" error page and needs recovering. Opens... |
| `claude-design` | Design one-off HTML artifacts (landing, deck, prototype). |
| `design-md` | Author/validate/export Google's DESIGN.md token spec files. |
| `design-taste-frontend` | >- |
| `humanizer` | Humanize text: strip AI-isms and add real voice. |
| `manim-video` | Manim CE animations: 3Blue1Brown math/algo videos. |
| `p5js` | p5.js sketches: gen art, shaders, interactive, 3D. |
| `popular-web-designs` | 54 real design systems (Stripe, Linear, Vercel) as HTML/CSS. |
| `songwriting-and-ai-music` | Songwriting craft and Suno AI music prompts. |
| `tulis-tangan` | Use when the user asks for a document, presentation, PDF, DOCX, PPTX, poster, infographic, note, HTML or SVG that must render in Nizar's custom han... |

#### Devops (1)

| Skill | Description |
|---|---|
| `sdlc-review` | Review Kanban handoffs and route verified outcomes. |

#### Email (2)

| Skill | Description |
|---|---|
| `email-inbox-triage` | Triage an inbox: prioritize threads, draft replies safely. |
| `himalaya` | Himalaya CLI: IMAP/SMTP email from terminal. |

#### Graphify (1)

| Skill | Description |
|---|---|
| `graphify` | Use for any question about a codebase, its architecture, file relationships, or project content — especially when graphify-out/ exists, where the q... |

#### Ipb Download Course (1)

| Skill | Description |
|---|---|
| `ipb-download-course` | Auto-download IPB course materials from class.ipb.ac.id (clean PDF only, no JSON clutter) |

#### Media (3)

| Skill | Description |
|---|---|
| `gif-search` | Search/download GIFs from Tenor via curl + jq. |
| `songsee` | Audio spectrograms/features (mel, chroma, MFCC) via CLI. |
| `youtube-content` | YouTube transcripts to summaries, threads, blogs. |

#### Note Taking (1)

| Skill | Description |
|---|---|
| `obsidian` | Read, search, create, and edit notes in the Obsidian vault. |

#### Productivity (19)

| Skill | Description |
|---|---|
| `airtable` | Airtable REST API via curl. Records CRUD, filters, upserts. |
| `box` | Box manages cloud files, sharing, search, and metadata. |
| `document-to-action-items` | Extract cited obligations, deadlines, tasks from documents. |
| `docx` | Create, read, edit, template, and review Word .docx files. |
| `google-workspace` | Gmail, Calendar, Drive, Docs, Sheets via gws CLI or Python. |
| `ipb-class-scraper` | Login ke CAS IPB & scrape tugas, materi, dan deadline dari class.ipb.ac.id. Jadwal kuliah ada di Student Portal. |
| `ipb-dbeaver-postgres-lkp` | Use for IPB Basis Data LKP labs and reports. |
| `maps` | Geocode, POIs, routes, timezones via OpenStreetMap/OSRM. |
| `meeting-action-items` | Turn meeting notes into cited decisions, owners, tickets. |
| `notebooklm-automation` | Automate NotebookLM from Drive via Playwright. |
| `notion` | Notion API + ntn CLI: pages, databases, markdown, Workers. |
| `pdf` | PDF files: create, read, merge, fill, OCR, edit text. |
| `powerpoint` | Create, read, edit .pptx decks with python-pptx. |
| `product-price-monitor` | Watch product, flight, or listing prices; alert on target. |
| `prompt-enhancer` | Optimize prompts using Lyra's 4-D methodology. |
| `teams-meeting-pipeline` | Teams meeting summaries, job replay, Graph subscriptions. |
| `trello-task-template` | Create Trello tasks on 2026 produktif mpruy board. |
| `weekly-review-planning` | Weekly reset: commitments, stalled work, next-week plan. |
| `xlsx` | Create, read, edit Excel .xlsx workbooks and CSVs. |

#### Research (4)

| Skill | Description |
|---|---|
| `arxiv` | Search arXiv papers by keyword, author, category, or ID. |
| `competitor-news-monitor` | Watch named companies for material news; cited digests. |
| `grounded-citations` | Ground answers and documents in cited, verifiable sources. |
| `llm-wiki` | Karpathy's LLM Wiki: build/query interlinked markdown KB. |

#### Social Media (1)

| Skill | Description |
|---|---|
| `xurl` | X/Twitter via xurl CLI: raw post search, posting, DM, media. |

#### Software Development (16)

| Skill | Description |
|---|---|
| `codebase-inspection` | Inspect codebases w/ pygount: LOC, languages, ratios. |
| `dogfood` | Exploratory QA of web apps: find bugs, evidence, reports. |
| `github` | GitHub via gh CLI: PRs, issues, reviews, repos, auth. |
| `hermes-agent-skill-authoring` | Author in-repo SKILL.md files: frontmatter and structure. |
| `inspecting-hermes-desktop-dom` | Read the live Hermes desktop DOM/CSS over CDP. |
| `installing-third-party-skills` | Use when installing a third-party agent skill from a repo. |
| `node-inspect-debugger` | Debug Node.js via --inspect + Chrome DevTools Protocol CLI. |
| `php-app-cloud-hosting` | Use when a local PHP+Postgres app must go online. |
| `postgres-schema-migration` | Use when migrating a live Postgres schema safely. |
| `python-debugpy` | Debug Python: pdb REPL + debugpy remote (DAP). |
| `requesting-code-review` | Pre-commit review: security scan, quality gates, auto-fix. |
| `simplify-code` | Parallel 4-agent cleanup of recent code changes. |
| `spike` | Throwaway experiments to validate an idea before build. |
| `streamlit-app-development` | Use when building, debugging, or deploying Streamlit apps. |
| `systematic-debugging` | 4-phase root cause debugging: understand bugs before fixing. |
| `test-driven-development` | TDD: enforce RED-GREEN-REFACTOR, tests before code. |

#### Static Site Optimize And Host (1)

| Skill | Description |
|---|---|
| `static-site-optimize-and-host` | Use when a static site needs speed and private hosting. |

#### Third Party Package Audit (1)

| Skill | Description |
|---|---|
| `third-party-package-audit` | Audit just-installed packages for safety. |

#### Web (2)

| Skill | Description |
|---|---|
| `blocked-page-recovery` | Use when a fetch fails: 403/429, paywall, WAF, bot wall. |
| `tiktok-ytdlp-analysis` | Use when analyzing TikTok links with yt-dlp. |

---

## Process skills (15, `superpowers:` namespace upstream)

| Skill | Description |
|---|---|
| `superpowers:brainstorming` | You MUST use this before any creative work - creating features, building components, adding functionality, modifying behavior, or planning anything ne |
| `superpowers:diagnosing-superpowers` | Use when a superpowers session went wrong and your human partner wants to know why — repeated work, ignored plans, stumbles, poor results, a skill tha |
| `superpowers:dispatching-parallel-agents` | Use when facing 2+ independent tasks that can be worked on without shared state or sequential dependencies |
| `superpowers:executing-plans` | Use when executing an implementation plan in the current session as the implementer yourself — your human partner chose inline execution, or no subage |
| `superpowers:finishing-a-development-branch` | Use when implementation is complete, all tests pass, and you need to decide how to integrate the work |
| `superpowers:receiving-code-review` | Use when receiving code review feedback, before implementing suggestions, especially if feedback seems unclear or technically questionable - requires  |
| `superpowers:requesting-code-review` | Use when completing tasks, implementing major features, or before merging to verify work meets requirements |
| `superpowers:subagent-driven-development` | Use when executing implementation plans with independent tasks in the current session |
| `superpowers:systematic-debugging` | Use when encountering any bug, test failure, or unexpected behavior, before proposing fixes |
| `superpowers:test-driven-development` | Use when implementing any feature or bugfix, before writing implementation code |
| `superpowers:using-git-worktrees` | Use when starting feature work that needs isolation from current workspace or before executing implementation plans - ensures an isolated workspace ex |
| `superpowers:using-superpowers` | Use when starting any conversation - establishes how to find and use skills, requiring skill invocation before ANY response including clarifying quest |
| `superpowers:verification-before-completion` | Use when about to claim work is complete, fixed, or passing, before committing or creating PRs - requires running verification commands and confirming |
| `superpowers:writing-plans` | Use when you have a spec or requirements for a multi-step task, before touching code |
| `superpowers:writing-skills` | Use when creating new skills, editing existing skills, or verifying skills work before deployment |

Upstream: https://github.com/NousResearch/superpowers

---

## Not included (stays local)

Credentials, tokens, API keys, OAuth tokens, live integration configs, cron
jobs, and personal memory. Everything in this repo is documentation and
instructions only — no secrets, no live endpoints.

## Provenance

Exported from a Hermes Agent profile (`default`) on Windows 11.
Every `SKILL.md` retains its original frontmatter (name, description, version,
author, license, tags) so upstream attribution is preserved.
