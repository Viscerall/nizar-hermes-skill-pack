---
name: ipb-dbeaver-postgres-lkp
description: Use for IPB Basis Data LKP labs and reports.
---

# IPB Basis Data — DBeaver + local PostgreSQL LKP labs

Nizar's DBeaver practicals (Basis Data / KOM2206, e.g. "LKP Praktikum 11 — Transactions & ACID") run against a **local PostgreSQL**, not a cloud DB, and always need **two parallel SQL sessions** (SESI A / SESI B). Set the whole thing up for him — he expects the app open with both session files ready, not instructions to do it himself.

## Identify a personal LKP vs group project

When the user says they forgot which assignment is theirs, identify it from actual course folders and filenames before inferring from the current database topic. Search the course folder and Downloads for `LKP<n>` / `LKP <n>` names, then inspect the candidate PDF's extracted first page or opening text to confirm course code, topic, and student details. A numbered practical (`P<n>`) PDF is usually the module, while a `LKP<n>_...` PDF is likely the student's report; report both separately and include exact paths. Scope the search to relevant course folders/Downloads—recursive scans through broad roots like the entire class materials tree can time out. Distinguish personal coursework from a group's phase-project deliverable, and state uncertainty if file contents do not confirm the match.

## Paths

**Pitfall:** Do not conclude that a personal LKP does not exist just because the database course folder has only one numbered module; search Downloads and likely course folders for the LKP number, because the report and its source module may be stored in different locations.

**Pitfall:** Do not label the current group project as the user's personal LKP based on topic overlap; confirm the numbered report's course and title from its document contents.- Executable: `C:\Users\nizar\AppData\Local\DBeaver\dbeaver.exe`
- Workspace: `C:\Users\nizar\AppData\Roaming\DBeaverData\workspace6`
- Scripts folder: `...\workspace6\General\Scripts\`
- Connection config: `...\workspace6\General\.dbeaver\data-sources.json` (conn name `IPB Basis Data (postgres)`, user `postgres`, auth-model `native`, trust so password is blank)
- Autocommit pref (must be OFF/manual): `...\workspace6\.metadata\.plugins\org.eclipse.core.runtime\.settings\org.jkiss.dbeaver.core.prefs`
- Local PG: PostgreSQL 18, `localhost:5432`, user `postgres`, trust auth, db `postgres`.

## Launch and connect (most reliable)
```bash
cmd /c start "" "C:\Users\nizar\AppData\Local\DBeaver\dbeaver.exe" "...\Scripts\SESI_A_LKP11.sql" "...\Scripts\SESI_B_LKP11.sql"
```
Passing the files as CLI args opens the requested editor tabs. For an existing local PostgreSQL datasource, verify its state in DBeaver's Connections navigator: a live/connected datasource and expanded database tree confirm the connection. Select the target database under `Databases`, then expand its schema and `Tables` node to show tables; open a data grid only if the user asks to inspect rows. A database Properties tab or ER Diagram alone does not show the requested table browser.

**PITFALL:** Do not claim the connection or table view is confirmed merely because a SQL tab is associated with a datasource or a database Properties/Diagram editor is open; these views can be present without showing the table list. Verify the live connection and leave the navigator on the target database/schema tables.

### PITFALL: process runs but no window
`tasklist` shows `dbeaver.exe` but `MainWindowTitle` is empty and nothing appears. Cause: a stale lock from a crashed prior run, usually `...\workspace6\.metadata\.lock` and `...\.metadata\dbeaver-instance.properties.lock`.
Fix: kill the process (`powershell -NoProfile -Command "Stop-Process -Id <pid> -Force"` — `taskkill //F` fails in git-bash), delete both lock files (`rm -f` may report "Device or resource busy" until the process is really dead — re-check), then relaunch with the CLI args above. Verify after ~10s: `Get-Process dbeaver | Select-Object Id,MainWindowTitle` should show `DBeaver ... - <IPB Basis Data (postgres)> SESI_A_LKP11.sql`.

## Keyboard shortcuts (get these right)
- **Ctrl+Enter** = execute the statement at the cursor (or the selected block). This is the safe default for labs.
- **Alt+X** = execute the whole script. **Never** for transaction labs — the trailing COMMIT/ROLLBACK runs too and destroys the experiment.
- There is **no** Ctrl+Shift+Enter in DBeaver.

If a "syntax error at end of input" appears mid-block, the cursor sat between two lines of one statement (e.g. inside `INSERT ... \n VALUES ...`); tell the user to put the cursor on one line or select the whole statement.

## Lab DB setup (schema `lab_simple`)
Seed used by LKP 11: `stock`(SKU-01 USB Cable qty 5, SKU-02 Keyboard qty 3), `orders`(1 Rina NEW), `order_items`(1 SKU-01 qty 2 price 30000), `accounts`(1 Alice 1000, 2 Bob 500). Always `SET search_path TO lab_simple;` at the top of each session script. The two session files live in the Scripts folder and are opened via the launch command above. Setup script: `C:\Users\nizar\AppData\Local\hermes\cache\scratch\setup_praktikum_transaksi_sederhana.sql` (recreate it if the scratch dir was pruned).

## PITFALLS
- **Executing a transaction block twice is cumulative.** If the user re-runs a BEGIN..COMMIT block, the effect stacks (e.g. SKU-01 3→1 then →0). Diagnose by querying the real state via psql, then reset the affected value and have them run the block exactly once, step by step.
- **`ERROR: duplicate key value violates unique constraint`** on a fresh INSERT usually means an earlier identical transaction is still open, or the seed row is already committed — not always a real duplicate. Check with `SELECT *` and `SELECT pid, state, query FROM pg_stat_activity WHERE datname='postgres' AND state LIKE '%transaction%'`.
- **`SQL Error [25P02]: current transaction is aborted`** — a prior error poisoned the transaction; run `ROLLBACK;` first, then redo the block.
- **Hanging `idle in transaction` sessions** block repeated runs. Kill with `SELECT pg_terminate_backend(<pid>);`.
- To reset: `TRUNCATE lab_simple.order_items, lab_simple.orders RESTART IDENTITY CASCADE;` + re-seed, or re-run the full setup script.
- psql from git-bash: `psql -U postgres -h localhost -c "SET search_path TO lab_simple; SELECT ...;"` (needs `SET search_path` in the same `-c` or it can't find the tables).

## Phase-project implementation (schema + seed SQL, no report unless asked)

For a multi-phase database project, treat the submitted prior-phase schema and the current assignment rubric as the source of truth. Produce the requested database artifact only: if the user asks through the physical design and sample-data section, do not create a report/write-up. Preserve the prior relational schema and its names unless the current assignment explicitly asks for changes; distinguish constraints physically enforceable by PK/FK/UNIQUE/CHECK from cross-row/business rules that need triggers or are not part of the requested scope.

Workflow:
1. Read the current assignment and prior submitted phase documents; enumerate exact tables, attributes, keys, domains, business rules, and requested deliverable sections before drafting SQL.
2. Design types and constraints table-by-table; create tables in dependency order (parents before child/subtype and junction tables). Seed rows in the same dependency order. For every table, count seed rows and ensure the rubric minimum is met; subtype rows must reference existing supertype rows, and junction/evaluation rows must reference valid participants and projects.
3. Separate database bootstrap (`CREATE ROLE` / `CREATE DATABASE`) from schema-and-seed SQL where practical. Do not embed a real or reusable account password in a deliverable; use an explicitly documented local setup choice or omit role creation when not requested. Avoid hard-coded locale names unless verified on the target PostgreSQL installation.
4. Execute against a disposable clean local PostgreSQL database with `psql -v ON_ERROR_STOP=1 -f <script>` (or DBeaver's script execution). A successful file write is not verification. Re-run from a clean database after every structural change; inspect final table row counts and execute the included representative queries. For `GENERATED ... AS IDENTITY`, omit the identity column in INSERT rather than manually assigning generated values.
5. Report only what was actually verified. If constraints/business rules are not implemented, label them as not enforced instead of claiming they exist; do not include malformed or speculative sample queries.

Pitfalls: PostgreSQL locale names are installation/OS-specific, so a guessed `LC_COLLATE` can abort `CREATE DATABASE`; use the server default unless the target locale has been checked. Sample data often fails on a hidden FK because subtype rows were added without corresponding parent rows, so verify every FK path before execution. `CREATE DATABASE` is not transactional and cannot be safely replayed into an existing database; drop/recreate only a disposable test database, never a user's working database without explicit authorization.

## LKP write-up (laporan) — the deliverable**Note:** For LKP write-ups, the report workflow below applies; it does not override a user's request for SQL-only project deliverables.

After the experiments are verified, produce the report as **PDF** (Word .docx exported via COM). Never submit to IPB Class unless Nizar explicitly says to — by default deliver the file to the chat for QC. He has said "jangan kumpulkan dulu, saya mau QC".

**Final handoff is a Google Doc he can edit, not just a PDF.** After the PDF is verified, convert the `.docx` into a **native** Google Doc (Drive `mimeType: application/vnd.google-apps.document`, then share `--type anyone --role writer`) and hand him the `docs.google.com/document/...` link. He asks for this repeatedly ("coba masukin google docs biar bisa saya edit"), so do it as part of the deliverable instead of waiting to be asked. Full procedure, the `rtpof=true` tell that the upload did NOT convert, and the verification rule: see the `google-workspace` skill's "Docs — uploading a local .docx as a real, editable Google Doc" plus its `scripts/verify_gdoc.py`. Never send the link before checking the image count and the NIM/key-number strings survived conversion — a half-empty Doc is worse than no link. Still ship the `.docx` and `.pdf` alongside it.

**Document format (hard requirement).** Build ONE standalone document that flows question → answer. Do NOT try to reproduce the original IPB Class module page by page, and do NOT splice answer pages in after the module pages — he rejected both, repeatedly ("jawaban masih di halaman yang beda", "lkp-nya jangan diotak-atik yang dari ipb class"). The shape he wants:

1. Header block: `LKP <n> — <KODE MK> <Topic>` as the title, then `Mata Kuliah:`, `Nama: Nizar Adi Saputra`, `NIM: M0405251009`, `Semester:`.
2. One section per question (a–m): copy the question text **verbatim** from the module, then `**Jawaban:**` immediately below it, then `**Bukti:**` with the screenshot(s). The answer belongs directly under its own question in the reading flow — never on a later page, never in an appendix.
3. Close with the author line.

The module pages carry no answers, so imitating them costs a whole build and lands the answer on a different page than the question — the exact thing he rejected. Start from the standalone format.

**Tone is graded.** He has called a previous draft "terlalu keliatan seperti ai slop". Write as a **semester-3 student wrote it**: short direct sentences, Indonesian/English mix, casual connectors ("jadi", "ternyata", "ini ngebuktiin", "enggak"), no "Tentu, berikut analisis…" framing, no em-dash-heavy polished prose, no exhaustive sub-bullets for every point. Keep numbers exact and answers complete (a–m), just deliver them plainly. One table or screenshot per point, not three.

**Embed the screenshots he sent.** He expects the DBeaver screenshots inside the document, each with a short caption, one per answer it proves. Reference them in markdown as a standalone line `![caption](img_xxxxxxxxxxxx.jpg)`; the converter script inserts the picture. Image files live in `C:\Users\nizar\AppData\Local\hermes\cache\images\` and may be pruned — copy any you need into the skill's `assets/` or another durable dir before building the doc.

**Pipeline** (all verified this session):
1. Write `C:\Users\nizar\Desktop\LKP<n>_<Topik>_Laporan_<Nama>.md`.
2. Convert with `scripts/md2docx_images.py` (run: `python <skill_dir>/scripts/md2docx_images.py <in.md> <out.docx> <images_dir>`) — it embeds the screenshots and only builds tables on a real separator row.
3. Export .docx → .pdf via Word COM: `win32com.client.DispatchEx("Word.Application")` with `Visible=False; DisplayAlerts=0`, then `doc.ExportAsFixedFormat(pdf, 17)` (or `doc.SaveAs(pdf, FileFormat=17)`); read `doc.ComputeStatistics(2)` for page count.
4. Verify the PDF with pypdf: assert the page count and that key strings are present (`40001`, the final balances, `SAVEPOINT`, NIM, etc.) before sending. Attach the PDF to the chat.
5. Keep the table-of-screenshots section at the end mapping each `img_*` to the sub-question it answers.

**Word COM pitfalls.** Never `Documents.Open()` the module **PDF** in Word to convert it — Word's PDF reflow hangs the process (the docx is never written and you end up `taskkill`-ing WINWORD). Build the .docx from the markdown source instead; PDF is only ever the *output* of the conversion. If re-running the export fails with `Permission denied` on the target PDF, the previous copy is still open in a viewer — close it or write to a new filename.

**Converter pitfall (cost a broken 420 KB PDF once).** A naive md→docx parser treats *any* line containing `|` as a table, so plain data rows like `1 | Rina | NEW` render as broken tables. Only start a table when the **next** line matches the separator pattern `|---|` (regex `\|[\s:\-|]+\|` with a `-` in it). Same for the header separator detection. `scripts/md2docx_images.py` already does this — use it, don't hand-roll.

## Reproducing / verifying a lab result headlessly
When a screenshot is ambiguous or you need the exact final number (e.g. B.6 serializable), reproduce it yourself with two psql subprocesses instead of guessing. Pattern: session A does `BEGIN; SET TRANSACTION ISOLATION LEVEL SERIALIZABLE; UPDATE …; SELECT pg_sleep(5); COMMIT;` while session B starts ~1s later with the conflicting UPDATE — B gets `ERROR: could not serialize access due to concurrent update` (SQLSTATE 40001) and A wins. Launch via `subprocess.Popen([r"C:\Program Files\PostgreSQL\18\bin\psql.exe", "-U", "postgres", "-h", "localhost", "-f", script], env={**os.environ, "PGPASSWORD": ""})`. This gives real numbers to quote; never invent a value you did not read from the DB.

## Auditing which screenshot proves which sub-question

He will send a large, unordered batch of screenshots mixed across sessions and blocks, then say "banyak bukti screenshot yang salah, coba periksa lagi dan temukan yang benar". Do NOT re-run vision on the whole batch by status-quo order and do NOT trust the first mapping — the failure mode is subtle: two screenshots look nearly identical (same grid, same columns) but come from *different sessions* or *different table tabs*, so the wrong one gets attached to an answer and still looks plausible.

Workable procedure:
1. Read each image's **mtime** and sort chronologically. The batch is a recording of one sitting, so timestamp order reconstructs the experiment order (B.1 → B.2 → … ) and immediately exposes out-of-order files.
2. For each image capture only five fields: which session tab is active (`SESI_A_LKP11.sql` vs `SESI_B_LKP11.sql`), the visible `-- B.x` block label, which **result tab** is in front (grids hold several tabs — `orders`, `order_items`, `stock`, `accounts`, `Statistics` — and only the front one's numbers are visible), the numeric values, and any error text or `Execute query - Ns` spinner.
3. Map to sub-questions by *semantics*, not by theme: a stock table proves a stock claim, an `accounts` table proves a balance claim. Attaching an `accounts` screenshot to a `stock` question is a real mistake that reads as correct at a glance.
4. Sanity-check against the known ground truth for the lab (final balances, the `40001` error, the qty sequence). Any image whose numbers contradict the reproduction is either from a different attempt or mis-mapped — resolve it, don't average it.

Vision caveat: object-detection OCR on DBeaver screenshots mangles labels (`SESI_B` → `SESI_8`, `B.3` → `8.3`), drops or invents digits, and occasionally states the value it *expects* from the course material. Treat any field that came from a single read as provisional; when a value matters, re-read it with a cropped `region` around the grid, and mark a field you could not read as unread rather than filling it in. Never quote a number in the report that no read actually produced.

## LKP 13 — NoSQL with local MongoDB (mongosh screenshots)

The lab is a blogging-platform CRUD walkthrough done entirely in `mongosh`, and the report is one screenshot per step. MongoDB here is a **portable zip install, not a Windows service**, so `sc query MongoDB` and `winget list` both come back empty and do not mean it is uninstalled.

Paths:
- Server: `C:\Users\nizar\MongoDB\server\bin\mongod.exe` (Community 9.0.8)
- Shell: `C:\Users\nizar\MongoDB\mongosh\bin\mongosh.exe` (in User PATH for new shells)
- Data: `C:\Users\nizar\MongoDB\data\db`
- Logs: `C:\Users\nizar\MongoDB\log\`

Before telling him to install anything, check these four paths exist.

Start the server yourself in the background via PowerShell `Start-Process` and verify it responds to `ping` before having him open `mongosh` — do not tell him to run `mongod.exe` in a foreground PowerShell window, because `--logpath` redirects `Waiting for connections` to the log file and leaves the terminal looking frozen after `Shuffling initializers`:
```bash
powershell.exe -NoProfile -Command "Start-Process -FilePath 'C:\Users\nizar\MongoDB\server\bin\mongod.exe' -ArgumentList '--dbpath C:\Users\nizar\MongoDB\data\db --logpath C:\Users\nizar\MongoDB\log\mongo.log --bind_ip 127.0.0.1 --port 27017' -WindowStyle Hidden"
sleep 3
"C:/Users/nizar/MongoDB/mongosh/bin/mongosh.exe" --quiet --eval "db.runCommand({ping:1})"
```
Avoid `cmd /c start ...` from git-bash for launching `mongod.exe` — MSYS/cmd quoting strips backslashes from nested paths.

Once `{ ok: 1 }` is confirmed, have him open **one** new PowerShell window and run `mongosh` (or `& "C:\Users\nizar\MongoDB\mongosh\bin\mongosh.exe"` if he reuses a PowerShell opened before PATH was updated).

**Pitfall:** If `mongosh` returns `MongoNetworkError: connect ECONNREFUSED 127.0.0.1:27017`, `mongod.exe` is not running (no Windows service auto-starts it). Relaunch `mongod.exe` in the background with `Start-Process` and re-verify `ping` before he retries.

**Pitfall:** Do not dump all 7 steps upfront when guiding the lab — give strictly one step at a time, wait for his screenshot to verify output, then give the next step.

Report shape he follows from a classmate's example: title + identity table (Nama/NIM/Tanggal), then one section per step with a short explanation paragraph, the command block, and exactly one screenshot, closed by a kesimpulan. Screenshot list for this lab: (1) `mongosh` banner + `test>` prompt, (2) `show dbs` / `use blog` / `createCollection` for `posts` and `comments`, (3) `insertOne` + `insertMany` with `acknowledged`/`insertedIds`, (4) `db.posts.find()`, (5) comment referencing `postId` via `findOne`, (6) `updateOne` with `$set` then `find`, (7) `deleteOne` then an empty `find`.

**Pitfall:** the explanation prose and commands can be reused from the example, but the screenshots must be his own — each document's `_id` ObjectId differs per run, so a copied screenshot is detectable.

## LKP 12 — CRUD Web App (PHP + PostgreSQL)

LKP 12 spec: build a single-page CRUD web app at `C:\xampp\htdocs\lab_simple_crud\` with `db.php` (PostgreSQL connection, `search_path TO lab_simple`) and `index.php` (dashboard + CRUD for `stock`, `orders` (status NEW/PAID/CANCELLED), `order_items` (join `stock` for item name)). Report: PDF + ZIP of source.

For a **multi-module** CRUD app (`config/` + `layout/` + per-module folders, business rules enforced in the application layer) plus the full HTTP-level end-to-end verification, database export, and submission-packaging recipe, see `references/php-postgres-crud-app.md`. To take that app live for the user to share (free PHP+PostgreSQL hosting, tunnels, what GitHub Pages and Supabase can and cannot run, and the deploy-time config changes), see `references/deploy-and-share-php-app.md`.

### XAMPP + Apache + PHP PostgreSQL setup (verified)
1. Install XAMPP to `C:\xampp` (avoid `C:\Program Files` — UAC + installer rejection). If installer refuses a non-empty folder, rename the existing folder (e.g. `C:\xampp_old`) and keep its `htdocs\lab_simple_crud`; copy back after install.
2. Edit `C:\xampp\php\php.ini`:
   - Uncomment `extension=pdo_pgsql`
   - Uncomment `extension=pgsql`
   - Keep `extension=pdo_sqlite` enabled (pdo_pgsql depends on it at load time; leaving it commented causes Apache to fail silently)
3. Copy the project into `C:\xampp\htdocs\lab_simple_crud` and lint it with `C:\xampp\php\php.exe -l <index.php>`.
4. Start Apache from **XAMPP Control Panel**. Verify port 80 responds and request the project URL with `curl.exe -i http://127.0.0.1/lab_simple_crud/index.php` before telling the user it is working; a running process alone is not proof that PHP rendered successfully.
5. Test a real write/read/delete cycle using a short temporary SKU that respects the schema's actual varchar length, then remove the test row. Check the table definitions in `information_schema.columns` first; the UI placeholder is not evidence of column types or length.
6. Test: `http://localhost/lab_simple_crud/index.php` — should render dashboard with seeded data.

**Pitfall:** For `pg_query_params`, parameter array positions must match SQL placeholders and target column order exactly. For `INSERT INTO stock (sku, name, qty) VALUES ($1, $2, $3)`, pass `[$sku, $name, $qty]`; do not validate an insert only by rendering the GET page. Exercise a temporary DB write/read/delete before claiming CRUD works.

**Pitfall (CHAR padding).** PostgreSQL `character(n)` / `CHAR(n)` comes back **space-padded**, so `trim()` every fetched `char` value before comparing it, printing it, or using it as a CSS class or `<option>` label. Untrimmed values silently fail `!== 'Active'` / `=== 'Active'` checks, produce dead classes (`b-active    ` never matches the stylesheet), and render labels like `(Active )`. `varchar`/`text` are unaffected — if a comparison mysteriously never matches, check the column type in `information_schema.columns` (e.g. `status_proyek there was character(20)`, not varchar).

**Pitfall (shared helper placement).** Put helpers every page needs — `h()` HTML-escape, the flash-message getter, `BASE_URL` — in the bootstrap/config file that each page `require_once`s **first**, never in `layout/header.php`. Module pages build their `<option>` lists and call `h()` *before* they include the header, so a header-defined helper throws `Call to undefined function h()`. Guard each shared helper with `function_exists()` so a stray duplicate definition is harmless instead of fatal.

**Pitfall:** The `orders.id` column in the `lab_simple` schema is a plain `integer NOT NULL` with no sequence default. Before shipping the CRUD app, add a sequence: `CREATE SEQUENCE IF NOT EXISTS lab_simple.orders_id_seq; SELECT setval('lab_simple.orders_id_seq', COALESCE((SELECT MAX(id) FROM lab_simple.orders), 0) + 1, false); ALTER TABLE lab_simple.orders ALTER COLUMN id SET DEFAULT nextval('lab_simple.orders_id_seq'); ALTER SEQUENCE lab_simple.orders_id_seq OWNED BY lab_simple.orders.id;`. Without this, any `INSERT INTO orders` (omitting `id`) fails with `null value in column "id" violates not-null constraint`.

**Appearance:** When the student asks to follow the LKP, use the module's plain example as the target: Arial, 40px page margin, centered heading, simple collapsed table with `#999` borders, 8px cells, `#eee` header. Avoid adding dashboard-style cards, shadows, rounded corners, decorative color system, or extra styling not shown in the module. **No emojis in headings or CSS** — the user called that "slop". Keep `h2`/`h3` text plain (`Data Stock`, `Tambah Data Stock`, `Daftar Pesanan`).

**Pitfall:** PHP CLI shows `pdo_pgsql`/`pgsql` in `php -m` but Apache's `phpinfo()` may differ if `php.ini` is not the same. XAMPP uses the same `php.ini` for both; verify with a `phpinfo()` page if CLI and Apache disagree.

**Pitfall:** The installer UIA tree often blocks background automation; do not rely on computer_use to click through it. Launch the installer interactively (`cmd /c start "" installer.exe`), let the user click Next, then take over for config.

**Pitfall:** `httpd.exe -k start` fails from a non-admin terminal with `AH00436: No installed service named "Apache2.4"`. The invocation that works unattended is running the EXE directly as a **background** process:
```bash
C:/xampp/apache/bin/httpd.exe -d C:/xampp/apache   # background=true
sleep 5
curl -s -o /dev/null -w "%{http_code}\n" --max-time 10 http://localhost/<project>/index.php
```
`000` means Apache never bound — check port 80 and re-read the httpd error log. Port 80 bind fails silently if Apache isn't started correctly.
- Verify the course before identifying an LKP by number. The same LKP number can exist in multiple courses (e.g. Basis Data LKP 12 = CRUD, Sistem Komputer LKP 12 = GPU/CPU comparison). When the user shows IPB Class evidence, use the course and title visible there; do not infer from whichever local file is easiest to find.
- He sends screenshots of DBeaver for verification at each checkpoint. Read them, confirm the *concept* is demonstrated, and keep a running list of which screenshot answers which sub-question (a, b, c, ...) so the final LKP write-up can cite them.
- Verify DB state from psql after each "did it work?" — do not trust only the screenshot; committed vs pending is invisible in the grid alone.
- Reply in Indonesian, terse, one instruction per step. When the user asks to connect/open a database so they can look, perform the UI work directly and leave the navigator on the target database's schema > Tables list (or a visible data grid if they asked to see rows). Confirm a live/connected datasource indicator and the expanded target tree before claiming success; a schema name merely visible in a navigator is not proof of an active connection. Do not stop at Properties or an ER Diagram. If UI interaction cannot be verified, say exactly what is and is not confirmed; do not turn failed automation attempts into a claimed connection or recommend an untested alternate client.
- When he says he wants the report "seperti mahasiswa semester 3", that is a hard style gate — see the LKP write-up section above.
- **He iterates on the deliverable's shape, not just its wording.** When he rejects a build ("gada yang berubah", "masih di halaman yang beda"), the fix is a different document structure — changing tone, captions, or alignment is invisible to him and reads as ignoring the feedback. Re-read what he actually asked for as a layout requirement, state the new structure back in one line, then rebuild from the markdown source.
- Ship the `.docx` alongside the `.pdf` and mention it. He often wants to hand-edit before submitting, and the docx is the only editable artifact.
- When he asks for "file LKP aslinya dari IPB Class", send the raw downloaded module PDF from `C:\Users\nizar\AppData\Local\hermes\cache\scratch\` as-is — not a reconstruction of it.
