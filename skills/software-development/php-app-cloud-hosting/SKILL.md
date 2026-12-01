---
name: php-app-cloud-hosting
description: Use when a local PHP+Postgres app must go online.
---

# Hosting a local PHP + Postgres app

For course projects / internal tools that only run on XAMPP + local Postgres and now must be opened by other people.

## Split the stack first

Supabase is Postgres + REST + Auth + Storage — **it cannot run PHP**. So the shape is always:

- **DB** → Supabase project (import a sanitized dump)
- **App** → a PHP-capable host running the repo as Docker (Render, Railway, Koyeb) or shared hosting (alwaysdata)

Say this out loud before touching anything, because the user's own plan is usually "host it on Supabase".

Then work, don't lecture: do every step that can be done from here — write `config/db.php`, sanitize the dump, import, probe, push the branch — and report the result. A numbered guide handed over in place of an action reads as "not working". Post a one-line status before each multi-minute tool chain; silence during a long chain gets interrupted with "why has nothing progressed".

## 1. Build a self-contained deploy dir

Copy only runtime files (`index.php`, page dirs, `layout/`, `config/`) into `deploy_supabase_render/`. Drop `tests/`, screenshots, docs.

Required files:

- `config/db.php` — env-driven, in this precedence: `DATABASE_URL` (URI) → `DB_HOST`/`DB_PORT`/`DB_NAME`/`DB_USER`/`DB_PASS` → local XAMPP defaults. Append `sslmode=require` **only when the host is not** `localhost` / `127.0.0.1` / `::1` / `0.0.0.0` / `db`.
- `Dockerfile` — `php:8.3-apache` + `docker-php-ext-install pgsql` (and `pdo_pgsql` if used).
- `docker-entrypoint.sh` — rewrite Apache's `Listen 80` to `Listen ${PORT:-80}` so Render's assigned port works, then `exec apache2-foreground`.
- `.htaccess` — deny `*.sql`, `*.md`, `*.sh`, `.env`.
- `_deploy/DEPLOY.md` — the step-by-step the user follows, plus the free-tier caveats.

## 2. Sanitize the dump for Supabase

A local `pg_dump` carries the local major version's settings. Strip before import:

- `SET transaction_timeout`, `SET idle_in_transaction_session_timeout`, `SET default_table_access_method`, `SET row_security` when the target version rejects them
- owner/role lines (`ALTER ... OWNER TO`, `SET SESSION AUTHORIZATION`)
- normalize `search_path` to `'public'` (Supabase default schema)

Then import with the real client and let errors stop the run:

```bash
psql "$URI" -v ON_ERROR_STOP=1 -q -f _deploy/setup_supabase.sql
```

Verify by comparing counts against the local DB, table by table — `select count(*)` for every table, not just the one you care about.

## 3. Prove the app works against the remote DB **before** deploying

Do not let the host be the first place the code meets Supabase.

```bash
cd deploy_supabase_render
DATABASE_URL="postgresql://..." php -S 127.0.0.1:8101 -t .
```

Then: GET every page (200 + rendered rows from the remote data), POST a duplicate (must be rejected), POST an invalid business case (must be rejected), POST a valid row (must succeed), edit it, delete it — then re-check the row count returned to the original number. Clean up by `psql` delete if the UI delete is a redirect.

Repeat the pass against the public URL once it exists: `urllib`/`curl` with a form-encoded POST, grep the flash text out of the response, then confirm the row with `psql`. localhost:200 is not the deliverable — the page a friend's phone loads is.

Pick fixtures that isolate one rule each. A member already assigned to that project trips the duplicate rule first and hides whether the non-Active rule fires at all — choose a member with no row on that project to test status, and one with two Active projects to test the cap.

## 4. Push a dedicated branch, then deploy

- Push the deploy dir to its own branch (`deploy-<host>`) so the graded `main` stays clean.
- Render: **New → Web Service → Public Git repo → branch → Root Directory = deploy dir → Runtime Docker → Dockerfile Path ./Dockerfile → Free**, env `DATABASE_URL` set by the user in the dashboard.
- Tell the user to paste `DATABASE_URL` only into the host's env settings, never into chat.

## 5. Deploy and verify the public host

For Render API automation, first verify the key with a read-only request (`GET /v1/services?limit=5`), then inspect the owner and existing services. Create the Docker web service only after confirming repository, branch, root directory, Dockerfile path, region, plan, and secret environment values. Keep API keys and `DATABASE_URL` out of chat, command output, repository files, and logs; use the host's secret settings or a securely handled request. If a user pastes a token in chat, treat it as compromised: do not echo it, use it only if authorized for the immediate action, and advise revoking it afterward.

Do not assume a free plan can be provisioned without billing setup. A valid Render API service-create request can return HTTP 402 with a payment-information requirement, even when the requested instance plan is free. On 402, stop retries, confirm no service was created with `GET /v1/services`, and tell the user the exact billing gate; do not claim deployment succeeded or speculate about verification charges. Resume only after the user resolves the account gate.

A temporary Cloudflare quick tunnel is an optional diagnostic/demo only, never the substitute for the permanent deploy. Before sharing any URL, verify the local PHP server is running, the tunnel process is alive, and the public hostname resolves and returns the expected HTTP status/content. Explicitly say the URL is temporary, depends on the laptop and tunnel process, and is write-open to anyone with the link unless authentication exists. After any credential rotation, restart PHP with the new environment and re-test; an existing server keeps its old `DATABASE_URL`.

## Pitfalls

- **`FATAL: (ENOTFOUND) tenant/user postgres.<ref> not found` is a wrong ref or wrong pooler region — never a wrong password.** Confirm the ref exists with `nslookup <ref>.supabase.co` (NXDOMAIN = typo; OCR of dashboard screenshots routinely swaps `q`/`g`, `o`/`0`, `l`/`1`). Then probe the region variants `aws-0-<region>` and `aws-1-<region>`; the one that authenticates is the project's cluster. See `references/supabase-connection.md`.
- Use the **Session pooler** (port 5432, `...pooler.supabase.com`) on IPv4-only networks and on Render; the direct host `db.<ref>.supabase.co` is IPv6-only and silently fails.
- The `[YOUR-PASSWORD]` placeholder is replaced **including the brackets**. Passwords with `@ : / ? # %` must be percent-encoded — or reset to an alphanumeric password, which is faster than debugging encoding.
- Never accept the DB password in chat. Have the user save the URI to a file outside any repo (e.g. `%LOCALAPPDATA%\hermes\supabase_url.txt`) and read it from disk. If a secret does arrive in chat anyway, tell them to rotate it in the same reply.
- Mask secrets in every command's output: `| sed -E 's#//[^@]*@#//***:***@#'`.
- `pg_last_error()` and friends are undefined when ext `pgsql` is missing — use `error_get_last()['message']` for the connection-failure flash so the page degrades instead of 500ing.
- On Windows, `pgpass.conf` supplies the password only when the DSN host string is literally `localhost`; the same DB reached as `127.0.0.1` fails with "no password supplied". Keep `localhost` in local test DSNs.
- Kill stale `php -S` listeners (`netstat -ano | grep :<port>`, `taskkill //F //PID <pid>`) before re-testing — a surviving process keeps serving the old `DATABASE_URL` and makes a fixed config look broken.
- Verify current account/service provisioning requirements instead of promising that Render Free is card-free: free services may still be blocked by a workspace billing requirement (API create can return 402). Separately, explain verified free-tier runtime limits before sharing: Render sleeps after about 15 minutes idle and cold starts; Supabase may pause after inactivity according to its current plan. Do not invent a payment verification fee.
- A `confirm()` dialog is not access control, and mobile in-app browsers suppress JS dialogs — a stray tap on **Hapus** silently deletes a real row. Snapshot `count(*)` per table before sharing a link, re-count after the user has clicked around, and restore anything missing with `INSERT ... ON CONFLICT DO NOTHING` rather than re-importing the dump.
- The root URL is what a grader or friend opens first. If the landing page is read-only stats and the CRUD is one nav click away, the app reads as "I cannot edit anything": put an explicit **Kelola …** button on the landing page pointing at the CRUD list, and name the direct URL when answering.

## Related

- `postgres-schema-migration` — for changing a schema that is already live.
- `references/supabase-connection.md` — connection-string forms and the error→cause table.
