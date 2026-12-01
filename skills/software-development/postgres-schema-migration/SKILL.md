---
name: postgres-schema-migration
description: Use when migrating a live Postgres schema safely.
---

# Postgres schema migration for a live app

Applies whenever a deployed app reads a Postgres DB (Supabase, RDS, local) and the schema has to change under it: adding a table, scoping rows to a tenant/branch, or changing a unique key.

## Order of work

1. Write the migration as a **file in `sql/`**, never as ad-hoc statements typed into a console. It must be idempotent (see below) so it can be re-run after a partial failure.
2. Run it on the **local** DB first, twice.
3. Verify the behavioural change with a rollback-only test script (see `scripts/verify_unique_scope.sql`).
4. Make the **app code tolerate the un-migrated schema** before pushing (see "Deploy lag" below).
5. Commit + push the code and SQL together.
6. Apply to the remote DB last, after confirming the target host.

Steps 4 and 6 in that order are the whole trick: the code ships by auto-deploy the moment you push, the remote DDL does not.

## Deploy lag: code ships before the migration runs

A Streamlit Cloud / Vercel / any git-auto-deploy app goes live on push. If the new code `JOIN`s a table that the remote DB does not have yet, **the live app breaks between push and migration** — every query 500s.

Gate every tenant-aware query behind a cached existence check and degrade to the legacy shape:

```python
_HAS_BRANCHES: bool | None = None

def _has_branches_table() -> bool:
    global _HAS_BRANCHES
    if _HAS_BRANCHES is None:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1 FROM information_schema.tables WHERE table_name = 'branches'")
            _HAS_BRANCHES = cur.fetchone() is not None
    return _HAS_BRANCHES
```

Then: build the SELECT with the JOIN only when the flag is true (literal `'PUSAT' AS branch_code, 'Cabang Utama' AS branch_name` in the legacy branch), apply tenant filters only when true, and have the id resolver return the column default (`1`) instead of raising when the table is absent. Do **not** raise a "please run the migration" error on the read path — it turns a cosmetic feature into a total outage.

Caveat: the flag is cached per process, so it must be re-evaluated after a restart or after a manual in-session reset (`_HAS_BRANCHES = None`).

## Verify the target before running DDL remotely

`.env` on the dev machine usually still points at `localhost`, even when the hosted app talks to Supabase. Print the masked target and read it every time:

```bash
URL=$(grep -E '^DATABASE_URL=' .env | head -1 | sed 's/^DATABASE_URL=//' | tr -d '"' | tr -d '\r')
echo "$URL" | sed -E 's#//[^@]*@#//***:***@#'
```

If that says `localhost`, you are holding the local URL — stop, do not run the migration there and call it done, and do not print the raw URL or password anywhere (chat, logs, commit messages).

## Idempotency is not optional

Every statement must be re-runnable: `create table if not exists`, `insert ... on conflict do nothing`, `add column if not exists`, index creation guarded by name, and constraint swaps inside a `DO $$ ... $$` block. Prove it by running the file twice in a row — the second run must exit 0 with no `already exists` noise.

Order inside the DO block matters: **create table → seed default row → add column (with a literal default) → backfill with UPDATE → add NOT NULL/index → drop old constraint → add new one**. Backfilling before the column exists is the classic failure.

Postgres does not allow a subquery in `DEFAULT`. Use `EXECUTE format('ALTER TABLE ... ALTER COLUMN ... SET DEFAULT %s', ...)` inside plpgsql when the default must reference a lookup row.

## Tenant / branch scoping

See `references/multitenant-scoping.md` for the column-addition table, the per-tenant unique key pattern, and where the app must pass the tenant through. Rule of thumb: the uniqueness key becomes `(tenant_id, external_id)`, never the natural key alone — two branches legitimately issue the same invoice number, and the old global unique index will reject the second one.

## When the remote credential is missing

Do not go spelunking the filesystem for a database URL, and do not ask the user to paste a password into chat. Do this instead:

1. Finish everything that does not need it: local migration (run twice), verification test, code hardening, commit + push.
2. Ship a **single paste-ready SQL file** for the one manual step (a minimal file containing only the new migration, not the whole 250-line setup), so it is one copy-paste in the SQL Editor — workable from a phone.
3. In the handoff, name exactly one action ("paste this file in Supabase → SQL Editor → Run") and offer the alternative ("or drop the connection string in `.env.supabase` and I'll run it with psql").

This respects "finish it yourself" without pretending a secret you do not have can be guessed.

## Pitfalls

- `psql` is often the only working client. Check `psql --version` before writing a psycopg script; DDL does not need the app's Python deps at all.
- If the project's Python has the deps but is not `python3`, resolve the interpreter by glob rather than copying a path out of tool output (long tool paths get partially redacted): `P=$(ls -d ~/AppData/Local/hermes/tools/python-*/python.exe | head -1)`.
- An `ON CONFLICT (a, b)` clause needs a matching unique index on exactly `(a, b)`; adding the index in the same migration is part of the change, not a follow-up.
- Row Level Security on Supabase: new tables need `alter table ... enable row level security` in the same file, otherwise the public PostgREST endpoint exposes them.
- Idempotent files drift: when the base schema file gains the new columns, keep the incremental migration as the thing you actually run against the remote — re-running a 250-line setup file risks touching tables you did not mean to.

## Parent-row replacement (rename vs replace semantics)

When the requirement is "replace X with Y" (not just rename) and other tables FK into the parent:

1. **INSERT / UPSERT the new rows first** (idempotent with `ON CONFLICT DO UPDATE`).
2. **Remap FKs in dependent tables** — UPDATE `branch_id` (or `tenant_id`, etc.) in every referencing table from the old parent id to the new parent id. Use `to_regclass('public.' || tbl)` to guard against missing tables so the DO block is re-runnable.
3. **DELETE the old parent rows only after** all referencing rows have been moved. This avoids FK violations and preserves data history.
4. If the user actually wants the old data **gone** (not remapped), confirm explicitly — the default assumption is remap.

## Idempotent verification: run twice locally

Before shipping, execute the migration file twice in a row on the local DB:

```bash
psql -U postgres -d ai_accounting -v ON_ERROR_STOP=1 -f sql/004_replace_branches.sql
psql -U postgres -d ai_accounting -v ON_ERROR_STOP=1 -f sql/004_replace_branches.sql
```

Both runs must exit 0. The second run must produce **zero** `already exists` / `duplicate key` noise. Verify with a counts query (select from parent + counts per child table) that output is identical both runs.

## Local .env ≠ production DB

The `.env` on the dev machine usually points at `localhost`. The deployed app (Streamlit Cloud, Vercel, etc.) uses a different DB (Supabase, RDS). Always:

```bash
URL=$(grep -E '^DATABASE_URL=' .env | head -1 | sed 's/^DATABASE_URL=//' | tr -d '"' | tr -d '\r')
echo "$URL" | sed -E 's#//[^@]*@#//***:***@#'
```

If it prints `localhost:5432`, **do not run the migration there and call it done**. Ship a minimal paste-ready SQL file (the incremental migration only, not the full setup) for the one manual step in the remote SQL Editor, or use a separate `.env.supabase` that the user creates and you execute with psql.
