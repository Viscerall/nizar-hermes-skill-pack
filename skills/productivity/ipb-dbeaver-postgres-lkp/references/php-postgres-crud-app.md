# PHP + PostgreSQL CRUD web app (XAMPP) — multi-module structure & E2E verification

Use when a course deliverable is a *working* web app over a PostgreSQL schema with business rules enforced in the application layer (the LKP 12 single-file app, or a larger phase-project app). Single-file is fine for a small lab; go multi-module once there are several entities and rules.

## Folder layout that works

```
htdocs/<project>/
  config/db.php      # pg_connect + session_start + shared helpers (h(), ambil_flash(), BASE_URL)
  config/rules.php   # business rules as pure functions — unit-testable with no HTTP
  layout/header.php  # <head> + nav + flash render; NO helper definitions here
  layout/footer.php
  index.php          # dashboard / aggregate counts
  <module>/index.php create.php edit.php delete.php
  tests/setup_test_db.sql  tests/test_rules.php
```

`BASE_URL` in `config/db.php` (e.g. `define('BASE_URL','/proyek_180dc')`) so every page emits absolute app paths; relative include/link paths break when a module page is served from a subdirectory.

## Procedure

1. **Read the real schema first** — `SELECT column_name, data_type, character_maximum_length FROM information_schema.columns WHERE table_name='<t>'`. Never infer types or lengths from the UI or from memory of the prior phase.
2. **Rules as pure functions in `config/rules.php`**, tested against a throwaway database before any HTML exists. Typical shapes: a counter (`hitungProyekAktif($conn,$id)` → `COUNT(*)` filtered by status), a validator (`validasiPeran($peran)` → bool against the CHECK domain), and a decision function that returns a **reason string or null** (`alasanTidakBolehDitugaskan(...)`) so the caller can show the user *why* it was rejected. Keep the reason text in the function, not the page.
3. **`tests/test_rules.php`**: seed a disposable DB (`<name>_test`), run N named cases, print `[PASS]/[FAIL] <case> (dapat: X | harap: Y)`, print `N/M lulus, K gagal`, and `exit(1)` on any failure so the shell exit code is meaningful. Run with `C:/xampp/php/php.exe tests/test_rules.php`.
4. **Pages**: `pg_query_params()` everywhere (never string-concatenated values); on success set a flash message and `header('Location: ...')` → expect **302**; on validation failure re-render the form with the rule's reason → **200**. Escape all output through `h()`.
5. **Verify end-to-end over HTTP**, then re-check the database — HTTP status alone is not proof the row changed.
6. **Clean up** every row the E2E pass created so the delivered database keeps its original seed counts.

## HTTP-level end-to-end verification (curl + cookie jar + psql)

Session state (flash messages) lives in cookies, so carry a jar across the sequence:

```bash
BASE=http://localhost/<project>
# read
curl -s -o /dev/null -w "%{http_code}\n" -c /tmp/cj.txt -b /tmp/cj.txt $BASE/<module>/index.php
# create — expect "302 -> <redirect_url>"
curl -s -o /dev/null -w "%{http_code} -> %{redirect_url}\n" -c /tmp/cj.txt -b /tmp/cj.txt \
  -X POST -d "id_anggota=A001&id_proyek=PRJ002&peran=Consultant" $BASE/<module>/create.php
# confirm the row actually landed
"C:/Program Files/PostgreSQL/18/bin/psql.exe" -U postgres -h localhost -d <db> -tA \
  -c "SELECT trim(id_anggota)||' | '||trim(id_proyek)||' | '||peran FROM <t> WHERE id_anggota='A001' ORDER BY id_proyek;"
```

- **Success = 302 + a Location.** A 200 from a POST means it re-rendered (i.e. the rule rejected it) — don't read it as success.
- **Assert the failure path too**: post a duplicate composite PK, a business-rule violation (e.g. the member already at the max), and an ineligible status; grep the body for the error element (e.g. `grep -oE 'flash-error[^>]*>[^<]+'`). A validator that never rejects is untested.
- After the full pass, re-run the rules unit tests and lint every file (`for f in $(find . -name '*.php'); do C:/xampp/php/php.exe -l "$f"; done`) — `lar`/`dump` nothing; grep out `No syntax errors` so only real problems print.

## Exporting the deliverable database

```bash
"C:/Program Files/PostgreSQL/18/bin/pg_dump.exe" -U postgres -h localhost -d <db> \
  --no-owner --no-privileges -f database_<db>.sql
sed -i '/restrict/d' database_<db>.sql   # drop \restrict / \unrestrict guards
```

**Pitfall:** pg_dump 18 wraps the dump in `\restrict <token>` / `\unrestrict <token>` meta-commands (new in 18). DBeaver and older clients choke on them, so strip both lines before handing the file over. In git-bash a pattern with escaped backslashes (`sed '/^\\restrict/d'`) silently matches nothing — use a plain substring (`/restrict/`) and **always confirm with `grep -c restrict file` → expect `0`**, because sed gives no error when it deletes nothing.

## Packaging the submission

`database_<name>.sql` + `source/` (the app, helpers and rules included) + `screenshots/` (see below) + `README.md` (how to restore the DB, where to drop `source/`, the URLs) + a short documentation PDF. Verify the app once more from the placed `source/` copy — a submission folder copied *before* the last round of fixes ships the old code.

**Pitfall:** the browser tool writes screenshots to its own cache dir (`.../hermes/cache/screenshots/browser_screenshot_*.png`). Copy them into the deliverable's `screenshots/` with meaningful names — leaving them in cache means the submission has no evidence, and the cache is pruned.

**Appearance:** follow the module/example styling, not a design-system dashboard. See the LKP 12 section in SKILL.md for the concrete look the user expects (plain table, `#999` borders, no emojis).
