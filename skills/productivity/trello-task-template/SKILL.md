---
name: trello-task-template
description: Create Trello tasks on 2026 produktif mpruy board.
category: productivity
---

# Trello Task Template — Board: 2026 produktif mpruy

## Quick Reference

| Project / Context | List | Label | Color |
|-------------------|------|-------|-------|
| Capstone (kuliah) | Tugas Kulyeah | vanyuy | pink |
| IFC (IPB Finance Club) | Organisasi lain | nizuy | blue |

## Deadline Keywords → Due Date (23:59 default)

- `senin` → Next Monday
- `selasa` → Next Tuesday
- `rabu` → Next Wednesday
- `kamis` → Next Thursday
- `jumat` → Next Friday
- `sabtu` → Next Saturday
- `minggu` → Next Sunday
- `tanggal <N>` or `tgl <N>` → This month, day N
- `minggu depan` → Next Monday (start of next week)
- `besok` → Tomorrow
- `hari ini` → Today

## Task Format (send as plain text)

```
OWNER: nizar|vanya
PROJECT: capstone|ifc
TASK: <task name>
DEADLINE: <deadline keyword or date>
DESC: <optional description>
```

**Minimal required:** `OWNER`, `PROJECT`, `TASK`, `DEADLINE`

## Examples

```
OWNER: vanya
PROJECT: capstone
TASK: Rapihin post it dokumen
DEADLINE: senin
```

```
OWNER: nizar
PROJECT: ifc
TASK: Upload tugas 2 ICI
DEADLINE: tanggal 21
DESC: Link drive sudah dikirim ke grup
```

## Auto-Logic

1. **Owner → Label**
   - `nizar`/`nizuy` → label `nizuy` (blue)
   - `vanya`/`vanyuy` → label `vanyuy` (pink)

2. **Project → List**
   - `capstone`/`kuliah` → list `Tugas Kulyeah`
   - `ifc`/`ipb finance club`/`organisasi` → list `Organisasi lain`

3. **Deadline → Due Date**
   - Parsed from keyword, set to 23:59 WIB

4. **Description**
   - Empty string if `DESC:` omitted or empty

## Python Helper Script

```python
# tools/trello/add_task_from_template.py
# Usage: python add_task_from_template.py "OWNER: nizar\nPROJECT: ifc\nTASK: Upload tugas\nDEADLINE: tanggal 21\nDESC: Catatan"
```

## Usage in Chat

Just send the task in the format above. I'll parse it and create the card automatically.

---

## Implementation Notes

- Config: `C:/Users/nizar/AppData/Local/hermes/trello_token.json`
- API wrapper: `tools/trello/trello_api.py`
- Board shortLink: `q980RCmi` (2026 produktif mpruy)
- Labels already created: `nizuy` (blue), `vanyuy` (pink)
- Lists (live, 5): `Tugas Kulyeah`, `Organisasi lain`, `180DC`, `Lomba`, `Daily`
- CLI (deterministic, for cron): `python tools/trello/trello_api.py cards --board q980RCmi` (add `--include-undated`)

## API Wrapper Usage

The Python wrapper at `tools/trello/trello_api.py` provides:

| Method | Purpose |
|--------|---------|
| `get_board(board_id)` | Fetch board info (returns `id`, `name`, `shortLink`, `lists`, `labels`, `members`) |
| `get_lists(board_id)` | Get all lists on a board |
| `get_labels(board_id)` | Get all labels (useful to get ID to assign to cards) |
| `get_cards(board_id)` | List all cards (returns `id`, `name`, `desc`, `idList`, `idLabels`, `due`, `dueComplete`, `closed`, `idMembers`) |
| `create_card(list_id, name, desc, idMembers=None, idLabels=None, due=None)` | Create a new card with optional member/label assignments and due date |
| `update_card(card_id, **kwargs)` | Update card fields (`dueComplete='true'` marks done while `_due` stays)
| `add_checklist(card_id, name)` | Create a checklist on a card |
| `post(f'/checklists/{cl_id}/checkItems', {\"name\": item})` | Add an item to an existing checklist |

**To reliably create cards:** first resolve board/list/label/member IDs:

```python
from trello_api import TrelloAPI
api = TrelloAPI()
board = api.get_board('q980RCmi')  # or board ID
lists = {l['id']: l['name'] for l in api.get_lists(board['id'])}
labels = {l['id']: l['name'] for l in api.get_labels(board['id'])}
members = {m['id']: m.get('fullName') or m.get('username') for m in api.get_board_members(board['id'])}
card = api.create_card(
    list_id='LIST_ID_FROM_abOVE',
    name='Card Name',
    desc='Description',
    idMembers=['MEMBER_ID_FROM_ABOVE'],
    idLabels=['LABEL_ID_FROM_ABOVE'],
    due='2026-10-29T16:59:00.000Z'
)
```

To mark a task done via API (not move to DONE), use `dueComplete='true'`: `api.put(f'/cards/{card_id}', {'dueComplete':'true'})`. Using `closed='true'` instead will move the card to the DONE column — use only when appropriate.

**To mark a task complete and keep it in its list** (user preference: centang di list asal, bukan pindah ke DONE):
```python
api.put(f'/cards/{card_id}', {'dueComplete': 'true'})
# atau via put with dueComplete=true
```
Resolve the exact card by the full course and assignment name before updating it. Do not mark a similar-looking card, and do not mark it complete merely because a PDF exists or an upload draft was saved. Only update `dueComplete` after IPB Class visibly confirms the final submitted state and filename. After the update, fetch the card again and verify `dueComplete == true`; report the card name and verified state, not merely that the PUT returned successfully.

## Common Workflows

### 1. Create task card from text template
```python
from trello_api import TrelloAPI
api = TrelloAPI()

KUL = '69d3990d8dfc319ba287212d'   # Tugas Kulyeah (example value)
NIZ = '69d397e91d0e0b111b3970ec'   # label nizuy (example value)
NIZAR = '69d39636d4db62c594e2835d'  # Nizar's member ID

card = api.create_card(
    list_id=KUL,
    name='Metstat - Tugas Mandiri Pertemuan 5',
    desc='Mandiri responsi metstat ya\nDeadline-nya: Kamis, 29 Oktober 23:59\nLink: https://drive.google.com/...',
    idMembers=[NIZAR],
    idLabels=[NIZ],
    due='2026-10-29T16:59:00.000Z'
)
```

### 4. Project / multi-task scheduling → separate per-task cards

User preference: a multi-part project (competition, e-book, campaign) is NEVER a single card. Create one card per discrete sub-task/chapter/session, and give each its **own accurate due date** matching its Google Calendar slot — do NOT stamp every card with the same hard end-of-project deadline.

- **List per task type** (resolve IDs live with `get_lists`):
  - competition / lomba / CTF → list `Lomba` (`69d3acb9010fad6183080ac1`)
  - IFC / organisasi → list `Organisasi lain` (`69d399106da824b9e451377c`)
  - kuliah → list `Tugas Kulyeah`
- **Member: always add the owner.** `create_card(idMembers=[NIZAR])` or follow-up `POST /cards/{id}/idMembers` — so the card appears in the owner's "Your Items". (The create call's `idMembers` is honored; if omitted, add via the endpoint afterwards.)
- **Label by owner:** nizuy (blue `69d397e91d0e0b111b3970ec`) / vanyuy (pink `69d397e822e6b633d70061ea`).
- **Due date = the calendar session's END time, per card**, not the global project deadline. Only the final submit/last-sweep card gets the hard deadline (e.g. `2026-11-20T23:59:00+07:00`). Use ISO with `+07:00` offset; Trello normalizes to its own storage, and the display date stays correct. Example mapping: weekday evening slot `19:00–23:00` → due `T23:00:00+07:00`; weekend `09:00–13:00` → due `T13:00:00+07:00`; `14:00–18:00` → `T18:00:00+07:00`.
- **Verify both fields landed:** re-`GET` a sample card, assert `due` and `idMembers` contain the owner. The raw Trello API does NOT reliably return `idMembers` on create — trust a follow-up GET.
- **Description** = per-card focus (topics, tools, target, deliverable), not a giant shared project dump.

```python
# create per-card with accurate due + owner
for name, desc, due in sessions:      # sessions aligned to the Calendar schedule
    c = api.create_card(list_id=LOMBA, name=name, desc=desc,
                        idLabels=[NIZ], idMembers=[NIZAR], due=due)
    # if a global hard deadline card is also wanted, add it separately
```

### 5. IPB class → Trello: only add assignments not yet submitted

**IPB card naming rule (USER PREFERENCE — applies to every card created from IPB Class):**
`{Nama Matkul} - {Judul Tugas/Kuis}` — the full course name **without** its course code, no brackets, no `[KODE]` prefix, and the trailing `Assignment`/`Quiz` suffix stripped from the activity name.

| Benar | Salah |
|---|---|
| `Basis Data - LKP Praktikum 11` | `LKP Praktikum 11` (no course) |
| `Sistem Komputer - Kuis 9 Instruction Sets` | `[KEB2206] Kuis 9` (code prefix) |
| `Metode Statistika - Tugas Mandiri Pertemuan 10` | `KEB2206 Sistem Komputer - LKP 11` (code + name) |
| `Teori Peluang - Tugas Praktikum` | `LKP Praktikum 11Assignment` (suffix not stripped) |

**Semester scope (per user):** never create or keep cards for these courses — filter them out before creating cards, not only inside the scraper:

| Course | Code | ID | Reason |
|---|---|---|---|
| Pengantar Ilmu Komputer / Algoritme dan Dasar Pemrograman | KOM2101 | 9239 | user does not want it tracked |
| Berpikir Komputasional | KOM2102 | 5314 | last semester |
| Kalkulus I | MAT2112 | 9299 | last semester |
| "Matematika Berpikir Logis" | — | — | last semester; no active MK matches, skip by name if it appears |

If the user later excludes a course, archive its existing cards (not delete) so they can be restored: `api.put(f'/cards/{id}', {'closed':'true'})`. Delete outright only when the underlying work is already done (see dedupe rule below), which keeps the board honest without burying real history.

**Status gates — check before creating a card:**
- Assignment: `div.submissionstatustable` says `Submitted for grading` → skip. `No submissions have been made yet` / `Add submission` → candidate.
- Quiz: `mod/quiz/view.php?id=...` `Your attempts` table. Every attempt `Finished`, or any attempt `In progress` → skip. No attempt at all → candidate. Merely seeing `Attempt 3` in the table does NOT mean the quiz is outstanding — read the `Status` column, not the attempt count.

**Dedupe by activity ID, not by name.** The IPB activity name rarely matches the card title (IPB shows `LKP 11`, the card reads `Basis Data - LKP Praktikum 11`), so fuzzy/substring matching either misses real items or falsely matches an unrelated activity that shares a token like `praktikum`. Store `ID: <assign/quiz id>` in the card description at creation time, then dedupe by scanning descriptions for that ID.

**Due dates:** read the assignment's `div[data-region='activity-dates']` (text `Opened: … Due: …`) — the course-page list entry is enough for a quick pass, but confirm on the activity page before writing the card. Convert WIB→UTC (`T{HH-7}:{MM}:00.000Z`). Filter out anything overdue by more than 7 days so stale deadlines are not re-surfaced as urgent.

After `scrape_courses.py` (course list), run `assign_status.py` for status + due:
```
python assign_status.py   # writes ipb_data_cron/assign_detail.json
```
`assign_status.py` prints:
```
NOT SUBMITTED | Basis data | LKP Praktikum 10 | due=2026-11-03 23:59 | https://class.ipb.ac.id/mod/assign/view.php?id=96249
NOT SUBMITTED | Algoritme dan Dasar Pemrograman | Kunjungi Gemini on Campus | due=None | ...
OVERDUE | ...
```
Create one Trello card per assignment in the NOT SUBMITTED / OVERDUE list (skip the others), using:
- list `Tugas Kulyeah` (KUL above), label `nizuy` (NIZ), member Nizar
- name: `<Nama Matkul> - <activity name>` per the naming rule above
- desc: `IPB Class - <course>\nDue: <due>\nLink: <course_url>\nID: <activity id>`
- due: parse `due=YYYY-MM-DD HH:MM` from assign_status.py output → WIB→UTC `T{HH-7:MM}:00.000Z`. If null, no due; keep the card visible.
Skip cards whose description already carries the same activity `ID:` (not name comparison — see the dedupe rule above).

**Create cards through the board endpoint.** `POST /boards/{id}/cards` works; a bare `POST /cards` 404s on this account's token scope and silently yields zero cards. Resolve the list/label IDs live with `get_lists`/`get_labels` each run instead of hardcoding — the `Tugas Kulyeah` ID has changed before, and a stale ID posts into the wrong list or fails.


### 2. Add checklist to card
```
cl = api.add_checklist(card['id'], 'Langkah')
api.post(f'/checklists/{cl["id"]}/checkItems', {'name': 'Siapkan file jawaban'})
```

### 3. Mark task complete (centang, tetap di list asal)
```python
api.put(f'/cards/{card_id}', {'dueComplete': 'true'})
# Verifikasi: GET card → cek dueComplete === true
```