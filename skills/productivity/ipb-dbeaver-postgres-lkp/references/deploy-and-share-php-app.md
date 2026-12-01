# Taking the PHP + PostgreSQL app live so the user can share it

Trigger: the user wants friends/classmates to open the *working app* at a URL (not the report), or asks "bisa hosting di X?". The submitted deliverable stays the PHP source + SQL dump; the shared thing is a separate, hosted copy.

## What can and cannot host this stack

- **GitHub Pages**: static files only — no PHP, no PostgreSQL. Legitimate as a showcase (screenshots, README, docs), never as the app. A "share the website" request must not be answered by pushing the report/docs to Pages.
- **Supabase**: managed PostgreSQL + auto REST API (PostgREST) + auth/storage. It does **not** run PHP. Two workable combos:
  - Supabase (DB) + a PHP host (Render / Railway / Zeabur running a PHP or Docker service): app source unchanged, only the connection block in `config/db.php` changes — use the **pooler** host, `sslmode=require`; Supabase direct connections are IPv6-only.
  - Static UI on GitHub Pages calling Supabase's REST API from JS, with cross-row business rules moved into DB triggers/RLS; PHP is retired for the demo only.
- **alwaysdata (free tier)**: PHP 8 + PostgreSQL in one account, no card, ~100 MB. The best all-in-one when the user has no payment card. Site root is `~/www`, `localhost` is not the DB host, and DB/user names carry an `<account>_` prefix.
- **Cloudflare Tunnel** (`cloudflared tunnel --url http://localhost:80`; binary lives at `C:/Users/nizar/tools/bin/cloudflared.exe`): instant public HTTPS URL in front of the local XAMPP app — GET *and* POST verified through it. It is a stopgap: the URL dies with the process, and the app has **no login**, so anyone holding the link can read *and write* the data. Say that plainly before he shares it; never present the tunnel URL as the finished deliverable.

## Make the app host-agnostic before deploying

Derive `BASE_URL`, never hardcode it, so one source tree runs both in the XAMPP subfolder and at a hosting domain root:

```php
$dir = rtrim(dirname($_SERVER['SCRIPT_NAME'] ?? '/'), '/');
if (substr($dir, -11) === '/penugasan') { $dir = substr($dir, 0, -11); }   // module pages live one level deeper
if (!defined('BASE_URL')) { define('BASE_URL', $dir); }   // '/proyek_180dc' under htdocs, '' at a domain root
```

Keep the 4 connection vars at the top of `config/db.php` with local values plus a comment naming the hosting target, and ship the package with a placeholder password — never commit a real credential. Have the user paste the hosting password into that host's own file manager; do not accept a password in chat.

## Verify the deploy setup locally before claiming it works

1. Lint the edited bootstrap: `C:/xampp/php/php.exe -l config/db.php`, then re-run the rules tests.
2. Simulate a **domain-root** deploy: copy the app to `htdocs/` root, but move XAMPP's own `htdocs/index.php` aside first — otherwise the root URL serves the XAMPP dashboard and every path returns 200 no matter what the app does (a false pass).
3. `curl` the root paths (`/index.php`, `/penugasan/`, `/penugasan/create.php`) and fire one real POST; expect the module's normal 302 + redirect, then confirm the row in psql.
4. Clean up: delete only the copied `config/ layout/ penugasan/ tests/` from `htdocs/` root, restore `index.php`, re-curl the original subfolder URL.
5. Restoring the exported dump on a shared host: strip pg_dump ≥17-only statements first — `SET transaction_timeout = 0;` errors on PG ≤16 (`SET default_table_access_method = heap;` is fine, PG12+). Keep the `\restrict` strip from the packaging recipe, and confirm it with `grep -c restrict` → 0.

If `patch`/`write_file` refuses while making these edits (partial-read guard, escape-drift on Windows backslash literals), see the file-edit quirks in MEMORY and rewrite the block by line index with a scratch python script.

## Working with the user on this

- He decides in one word ("3"). Present 2–3 concrete hosting paths, the real trade-off in one line each, and a recommendation — then execute the chosen path instead of re-explaining it.
- Account creation is his (email, sometimes a card). Do everything up to that line: build the upload package, the sanitized dump, and the exact step list — then ask only for the account/subdomain name, never the password.
- His priority is a link that keeps working when his laptop is off; say which options are permanent and which need the machine running.
