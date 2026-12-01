---
description: Auto-download IPB course materials from class.ipb.ac.id (clean PDF only, no JSON clutter)
name: ipb-download-course
---
# IPB Course Material Downloader

## Usage
```bash
python -m ipb_download_course "KOM2206 Basis data"
```

## Working Script Location
`C:/Users/nizar/AppData/Local/hermes/tools/ipb_class_scraper/ipb_downloader.py`

## Procedure
1. **Clean target folder first** — remove any existing `KOMxxxx_CourseName` folder to avoid duplicates and JSON clutter
2. **Login via CAS SSO** — use `IPBClassScraper(username, password)` (reads from `ipb_credentials.json`); the `.session` attribute is the authenticated `requests.Session`
3. **Fetch course list** — call `get_courses_from_grades()` (returns list of dicts with `name`, `url`, `id`, `grade_url`; the course code is embedded in `name`, NOT a separate key — do not `course["code"]`)
4. **Match course** — fuzzy match by name or code (case-insensitive)
5. **Get file resources** — call `get_course_resources(course_url)` then filter for `/mod/resource/view.php?id=` only (skip folders, URLs, assignments)
6. **Download directly with requests** — bypass `download_file()` method which creates subfolders; use `session.get(url, stream=True)` and write chunks; skip files that already exist
7. **Sanitize filenames** — strip `File` suffix from Moodle names, remove invalid Windows chars, collapse whitespace
8. **Save flat directly to the course folder** — no `Files/` subfolder, no JSON metadata files; target is `Materi_Kuliah/<Course_Code>_<Name>/`
9. **Resume support** — skip if clean filename already exists

## Key Fixes (Pitfalls)
- **Use `get_courses_from_grades()` not `scrape_all()`** — `scrape_all()` returns different structure (dict with `courses` key), `get_courses_from_grades()` returns list of dicts directly
- **Course dict has no `code` key** — `get_courses_from_grades()` returns `{"name": "KEB2206 Sistem Komputer", "url": "...", "id": "9677", "grade_url": "..."}`. Parse the code from `name` (first whitespace-delimited token) or match on the full `name` string. Never do `course["code"]`.
- **Filter by `/mod/resource/view.php`** — `get_course_resources()` returns folders, URLs, files; only keep actual file resources
- **Bypass `download_file()`** — it appends server filename and creates subfolders; use direct `session.get(url, stream=True)` and write to `target_dir/filename`
- **Strip `File` suffix** — Moodle appends `File` to resource names; remove with `re.sub(r'\s+File\s*$', '', name, flags=re.IGNORECASE)`
- **No JSON files** — do not write `resources_<id>.json` or any metadata; user wants PDFs only
- **Flat structure** — save directly to `Materi_Kuliah/<Course_Code>_<Name>/`, NOT `<Files>/<resource_name>/<actual_file>`
- **Check existence before downloading** — skip if the target filename already exists to support resume
- **`IPBClassScraper.__init__` requires `username` and `password` positional args** — not optional; load from `ipb_credentials.json` first
- **Terminal CWD is unreliable for OneDrive paths** — bash terminal has a stuck CWD to a deleted path; always use `subprocess.run([python_exe, script_path])` with absolute paths, or `execute_code` + `os.path` directly, not `cd` in shell

## Config
Credentials in `C:/Users/nizar/AppData/Local/hermes/ipb_credentials.json`:
```json
{"username": "nizaradisaputra", "password": "***", "nim": "M0405251009"}
```

## Output Structure
```
Materi_Kuliah/
  KOM2206_Basis_data/
    KOM2206 - RPS - Basis Data Ganjil 2025_2026.pdf
    KOM2206 - K1 - Lingkungan Basis Data.pdf
    KOM2206 - K2 - Database System Development Lifecycle.pdf
    KOM2206 - K3 - Database Analysis and Conceptual Design.pdf
    ... (all files flat, NO Files/ subfolder)
```

## Naming Convention (User Preference)

Always rename downloaded files to: `KODE_MK - PREFIX - [Title].ext` (e.g. `KOM2206 - K03 - Database Analysis and Conceptual Design.pdf`).

| PREFIX | Use for | Example |
|--------|---------|--------|
| `K01`, `K02`, … | Lecture / modul (Modul N, Pertemuan N) | `KEB2206 - K01 - Evolusi Sistem Komputer.pdf` |
| `P01`, `P02`, … | Praktikum / lab (Praktikum N) | `KEB2206 - P01 - Komponen Komputer.pdf` |
| `L01`, `L02`, … | Latihan (exercise files, separate from Slides) | `STA2202 - L01 - Latihan Mencacah Ruang Contoh.pdf` |
| `RPS` | Kontrak perkuliahan / RPS | `KEB2206 - RPS - Contrak Kuliah Ganjil 2026-2027.pdf` |
| `REF` | Buku / referensi (Buku X, reference texts, Tabel) | `KEB2206 - REF - Buku Operating System Concepts.pdf` |

- 2-digit zero-padded numbers: `K01`, `K02` … `K10`, `K11`
- Remove Moodle suffixes (`File`), special chars (`'` → ``, `/` → `-`), collapse extra spaces
- **All files must be saved as `.pdf`** — if the downloaded file is .pptx, .docx, or .xlsx, convert to PDF before saving (user explicitly wants PDF format)
- No `Files/` wrapper — save flat under `Materi_Kuliah/<Code>_<Name>/`

## Folder Naming (User Preference)

Folder name: `KODE_MK_Nama_Mata_Kuliah/` — the course code prefix plus a human-readable name with underscores replacing spaces.

Examples:
- `KEB2206_Sistem_Komputer/`
- `KOM2204_Struktur_Diskrit/`
- `STA2211_Metode_Statistika/`
- `STA2202_Teori_Peluang/`

If the folder already exists, merge new files into it (do not recreate).

## Download Procedure (Proven Working Pattern)

Use `subprocess.run()` with the Hermes Python interpreter and the scraper:

```python
import subprocess, json, os

PYTHON = r"C:\\Users\\nizar\\AppData\\Local\\hermes\\tools\\python-3.14.7+20260901-win32-x64\\python.exe"

script = f'''{{"""
import sys, json, os, re
sys.path.insert(0, r"C:\\Users\\nizar\\AppData\\Local\\hermes\\tools\\ipb_class_scraper")
from ipb_class_scraper import IPBClassScraper

creds = json.load(open(r"C:\\Users\\nizar\\AppData\\Local\\hermes\\ipb_credentials.json"))
scraper = IPBClassScraper(creds["username"], creds["password"])
session = scraper.session

course_url = "{course_url}"
resources = scraper.get_course_resources(course_url)
file_resources = [r for r in resources if "/mod/resource/view.php" in r.get("url", "")]

target_dir = r"{target_dir}"
os.makedirs(target_dir, exist_ok=True)

for item in file_resources:
    raw_name = item["name"]
    # Strip Moodle 'File' suffix, clean title
    clean = re.sub(r"\\s+File\\s*$", "", raw_name, flags=re.IGNORECASE).strip()
    # ... determine K/P/L/RPS/REF prefix and save as PDF
''"}}""}}

result = subprocess.run([PYTHON, "-c", script], capture_output=True, text=True, timeout=300)
```

### Direct Module/Assignment Download (LKP / Modul Praktikum specific)

For specific module or assignment IDs (e.g., from course page HTML), use direct Moodle URLs with authenticated session:

```python
import requests, re
from bs4 import BeautifulSoup

creds = json.load(open(r"C:\\Users\\nizar\\AppData\\Local\\hermes\\ipb_credentials.json"))
service_url = "https://class.ipb.ac.id/login/index.php?authCAS=CAS"
cas_base = "https://cas.ipb.ac.id"

s = requests.Session()
s.headers.update({"User-Agent": "Mozilla/5.0"})

# 1. GET CAS login form
r = s.get(f"{cas_base}/cas/login", params={"service": service_url}, timeout=60)
soup = BeautifulSoup(r.text, "html.parser")
fd = {}
for inp in soup.find("form").find_all("input"):
    n = inp.get("name")
    if n:
        if inp.get("type") == "hidden":
            fd[n] = inp.get("value", "")
        elif n in ("username", "casUser", "user"):
            fd[n] = creds["username"]
        elif n in ("password", "casPass", "passwd"):
            fd[n] = creds["password"]

# 2. POST credentials
s.post(f"{cas_base}/cas/login", data=fd, params={"service": service_url}, allow_redirects=True, timeout=120)

# 3. Download module resource (mod/resource) — use &download=1 for direct PDF
module_id = 108273  # example: Modul Praktikum 10
r = s.get(f"https://class.ipb.ac.id/mod/resource/view.php?id={module_id}&download=1", timeout=90)
if r.content[:4] == b"%PDF":
    open(target_path, "wb").write(r.content)

# 4. Download assignment (mod/assign) — use &forceview=1
assign_id = 95651  # example: LKP 10 Assignment
r = s.get(f"https://class.ipb.ac.id/mod/assign/view.php?id={assign_id}&forceview=1", timeout=90)
# Parse HTML for download links if needed
```

**Key findings**:
- `mod/resource/view.php?id=<ID>&download=1` returns the PDF directly (check `Content-Type: application/pdf`)
- `mod/assign/view.php?id=<ID>&forceview=1` shows the assignment page; parse for file links
- Avoid regex on iframe/pluginfile URLs — they often match `core_admin/logo` instead of the real file
- Cookie jar expires quickly (Moodle session drops); must re-login within the same script run
- `curl -I https://class.ipb.ac.id/` — server reachable, CAS ticket validation timeout was transient

Pitfalls:
- **Terminal CWD is unreliable for OneDrive paths** — bash terminal may have a stuck CWD to a deleted path; always use `subprocess.run([python_exe, script])` with absolute paths, or `execute_code` + `os.path` directly, not `cd` in shell.
- **Course dict has no `code` key** — `get_courses_from_grades()` returns `{"name": "KEB2206 Sistem Komputer", "url": "...", "id": "9677", "grade_url": "..."}`. Parse the code from `name` (first whitespace-delimited token).
- **Strip `File` suffix** — Moodle appends `File` to resource names; remove with `re.sub(r'\\s+File\\s*$', '', name, flags=re.IGNORECASE)`.
- **No JSON files in the output folder** — user wants clean PDFs only; save download metadata to scratch, not to the course folder.
- **Dedupe before saving** — some courses have duplicate uploads (e.g. "Introduction" ×3, or "Materi" vs "Slide" for the same week). Prefer the larger file (usually the full slide deck) and delete the smaller duplicate.