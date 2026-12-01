# Durable & Background Systems

Four systems run alongside the main conversation loop. Quick reference
here; full developer notes live in `AGENTS.md`, user-facing docs under
`website/docs/user-guide/features/`.

### Delegation (`delegate_task`)

Spawn a subagent with an isolated context + terminal session.

- **Single:** `delegate_task(goal, context)`.
- **Batch:** `delegate_task(tasks=[{goal, ...}, ...])` runs children in
  parallel, capped by `delegation.max_concurrent_children` (default 3).
- **Background:** `delegate_task(background=true)` returns a handle
  immediately and keeps the parent loop going; the child's result
  re-enters the conversation as a new turn when it finishes.
- **Roles:** `leaf` (default; cannot re-delegate) vs `orchestrator`
  (can spawn its own workers, bounded by `delegation.max_spawn_depth`).
- **Not durable.** A backgrounded child is still process-local — if the
  parent process exits, the child is lost. For work that must outlive
  the process, use `cronjob` or
  `terminal(background=True, notify_on_complete=True)`.

Config: `delegation.*` in `config.yaml`.

### Cron (scheduled jobs)

Durable scheduler — `cron/jobs.py` + `cron/scheduler.py`. Drive it via
the `cronjob` tool, the `hermes cron` CLI (`list`, `add`, `edit`,
`pause`, `resume`, `run`, `remove`), or the `/cron` slash command.

- **Schedules:** duration (`"30m"`, `"2h"`), "every" phrase
  (`"every monday 9am"`), 5-field cron (`"0 9 * * *"`), or ISO timestamp.
- **Per-job knobs:** `skills`, `model`/`provider` override, `script`
  (pre-run data collection; `no_agent=True` makes the script the whole
  job), `context_from` (chain job A's output into job B), `workdir`
  (run in a specific dir with its `AGENTS.md` / `CLAUDE.md` loaded),
  multi-platform delivery.
- **Invariants:** 3-minute hard interrupt per run, `.tick.lock` file
  prevents duplicate ticks across processes, cron sessions pass
  `skip_memory=True` by default, and cron deliveries are framed with a
  header/footer instead of being mirrored into the target gateway
  session (keeps role alternation intact).
- **Authoring a job.** The job runs in a FRESH session with no chat context
  and cannot ask questions, so the prompt must be fully self-contained:
  absolute paths to any helper script, the board/project IDs it needs, the
  exact output format, and an explicit fallback for the empty case ("if
  nothing matched, reply exactly one line"). The job's FINAL RESPONSE is
  what gets delivered.
- **A cron `script` must live in the Hermes scripts dir, not in the
  project it acts on.** A relative `script` path resolves under
  `~/.hermes/scripts/`, and a script that derives its project root from
  `Path(__file__).parent` silently breaks once copied there. Keep the real
  script in the project and add a thin launcher under the Hermes scripts
  dir that `subprocess.run`s it with `cwd` set to the project, so the
  script's relative imports and data paths resolve. The launcher's stdout
  is injected into the job prompt as context — have it print the
  machine-readable result (exit code, key output) and let the prompt turn
  that into the delivered message, instead of making the job re-derive the
  command from scratch each run.
- **Knobs worth setting at creation time.** `attach_to_session: true` for
  conversational recurring jobs (briefings the user will reply to) — leave
  it off for fire-and-forget alerts. `continuity: true` for watchers and
  dedup jobs, so each run sees its own previous output and reports only
  what changed. `enabled_toolsets` narrowed to what the prompt actually
  needs (e.g. `["terminal", "file"]`) to cut per-run token overhead.
- **Put a secret-hygiene clause in every cron prompt** ("never print
  passwords, tokens, credentials, or config file contents"). Cron output is
  delivered verbatim into a chat, so one careless `cat` of a credential
  file leaks it permanently.
- **The prompt AND every attached skill body are threat-scanned before each
  run.** A job fails instantly with
  `Blocked: prompt matches threat pattern '<id>'` and never executes. The
  scan sees the ASSEMBLED prompt (job prompt + the SKILL.md of each skill
  the job attaches), so a clean job prompt proves nothing — the offending
  sentence is usually in a skill's own wording. `deception_hide` matches any
  "do not … tell … the user …" phrasing (a few words may sit between the
  tokens), which is easy to write by accident in a skill's reporting rules;
  write the same rule as "do not report X as Y" instead. Diagnose from the
  `executions` table (`$HERMES_HOME/cron/executions.db`, column `error`) for
  rows where `status != 'completed'` — the `error` text names the pattern
  id. Confirm a fix in code before re-running: `scan_for_threats(text)` from
  `tools.threat_patterns` returns the matched pattern ids, and
  `tools.cronjob_prompt_scan._scan_cron_prompt(prompt)` checks the job
  prompt. Both the prompt and every attached skill body must scan empty.
- **Never ask a cron prompt to pre-flight the environment.** An instruction
  to check whether `python3`/`psql`/`graphify` exist — or a defensive
  "don't check the PATH" — both end with the run reporting
  `python3 NOT on PATH` and abandoning a command that would have worked.
  Give the exact absolute-path command, then: run it, and on failure paste
  the raw stderr; never let the run conclude the environment is broken.
  On Windows the interpreter is `python`, not `python3`.
- **Timezone follows the host.** `every day at 7am` fires at local 07:00.
  The create response echoes `next_run_at` with an explicit offset — read
  it back to confirm the job will fire when the user means.

User docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/cron

### Curator (skill lifecycle)

Background maintenance for agent-created skills. Tracks usage, marks
idle skills stale, archives stale ones, keeps a pre-run tar.gz backup
so nothing is lost.

- **CLI:** `hermes curator <verb>` — `status`, `usage`, `run`, `pause`,
  `resume`, `pin`, `unpin`, `archive`, `restore`, `list-archived`, `prune`,
  `backup`, `rollback`.
- **Slash:** `/curator <subcommand>` mirrors the CLI.
- **Scope:** only touches skills with `created_by: "agent"` provenance.
  Bundled + hub-installed skills are off-limits. **Never deletes** —
  max destructive action is archive. Pinned skills are exempt from
  every auto-transition and every LLM review pass.
- **Cost:** the deterministic inactivity/prune sweep runs for free. The
  aux-model "consolidate overlapping skills into umbrellas" pass is
  **off by default** — opt in with `curator.consolidate: true` or
  `hermes curator run --consolidate`. Routine background curation costs
  zero tokens.
- **Telemetry:** sidecar at `~/.hermes/skills/.usage.json` holds
  per-skill `use_count`, `view_count`, `patch_count`,
  `last_activity_at`, `state`, `pinned`.

Config: `curator.*` (`enabled`, `interval_hours`, `min_idle_hours`,
`stale_after_days`, `archive_after_days`, `backup.*`).
User docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/curator

### Kanban (multi-agent work queue)

Durable SQLite board for multi-profile / multi-worker collaboration.
Users drive it via `hermes kanban <verb>`; dispatcher-spawned workers
see a focused `kanban_*` toolset gated by `HERMES_KANBAN_TASK`, and
orchestrator profiles can opt into the broader `kanban` toolset. Normal
sessions still have zero `kanban_*` schema footprint unless configured.

- **CLI verbs (common):** `init`, `create`, `list` (alias `ls`),
  `show`, `assign`, `link`, `unlink`, `comment`, `complete`, `block`,
  `unblock`, `archive`, `tail`. Less common: `watch`, `stats`, `runs`,
  `log`, `dispatch`, `daemon`, `gc`.
- **Worker/orchestrator toolset:** `kanban_show`, `kanban_complete`,
  `kanban_block`, `kanban_heartbeat`, `kanban_comment`, `kanban_create`,
  `kanban_link`; profiles that explicitly enable the `kanban` toolset
  outside a dispatcher-spawned task also get `kanban_list` and
  `kanban_unblock` for board routing.
- **Dispatcher** runs inside the gateway by default
  (`kanban.dispatch_in_gateway: true`) — reclaims stale claims,
  promotes ready tasks, atomically claims, spawns assigned profiles.
  Auto-blocks a task after `failure_limit` consecutive spawn failures
  (default 2; configurable via `kanban.failure_limit` or per-task
  `max_retries`).
- **Isolation:** board is the hard boundary (workers get
  `HERMES_KANBAN_BOARD` pinned in env); tenant is a soft namespace
  within a board for workspace-path + memory-key isolation.

User docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/kanban
