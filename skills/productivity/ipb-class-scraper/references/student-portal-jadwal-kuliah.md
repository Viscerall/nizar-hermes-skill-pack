# Jadwal Kuliah (hari/jam/ruang) — Student Portal

## Kenapa bukan Moodle

`class.ipb.ac.id` **tidak menyimpan hari, jam, atau ruang kuliah**. Yang ada di Moodle hanya deadline tugas/kuis/ujian. Jangan buang iterasi mencari tabel jadwal di sana:

- `/my/courses.php` tidak mengembalikan blok jadwal; isinya sering kosong.
- Halaman course (`course/view.php?id=`) hanya daftar activity — tidak ada jadwal.
- `/calendar/export.php` (export ICS) menghasilkan event **deadline saja**, tanpa jam kuliah. Berguna untuk deadline, **tidak berguna** untuk jadwal kelas.

Kalau user minta "jadwal kuliah" (hari + jam + ruang), langsung ke Student Portal.

## Login Student Portal — BUKAN CAS

`https://studentportal.ipb.ac.id` adalah aplikasi **ASP.NET** dengan form login biasa. Kredensial SSO yang sama (`credentials.json` di folder `ipb_class_scraper`) dipakai, tapi alurnya beda total dari Moodle/CAS: tidak ada `authCAS`, tidak ada `execution` token.

```python
import re, requests, json

cred = json.load(open(r"C:\Users\nizar\AppData\Local\hermes\tools\ipb_class_scraper\credentials.json"))
s = requests.Session()
s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"})

# 1. GET login page → ambil CSRF token + cookie sesi
r1 = s.get("https://studentportal.ipb.ac.id/Account/Login")
token = re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', r1.text).group(1)

# 2. POST — cek 302 sebagai bukti sukses, JANGAN cek isi body
r2 = s.post("https://studentportal.ipb.ac.id/Account/Login", data={
    "Username": cred["username"],
    "Password": cred["password"],
    "RememberMe": "false",
    "__RequestVerificationToken": token,
}, allow_redirects=False)
assert r2.status_code == 302 and r2.headers.get("Location") in ("/", "")

# 3. Follow redirect — "Beranda - Student Portal" = terautentikasi
r3 = s.get("https://studentportal.ipb.ac.id/")
```

**Verifikasi sukses = HTTP 302 + body beranda berjudul `Beranda - Student Portal`.** Status 200 saja tidak cukup; halaman login juga 200.

Gunakan **`allow_redirects=False`** pada POST. Kalau redirect diikuti otomatis, `r2.status_code` jadi 200 dan kamu kehilangan sinyal sukses/gagal yang paling andal.

`Username` adalah lowercase NIM (bukan email). Ini kredensial yang sama dengan SSO CAS — satu file `credentials.json` melayani keduanya.

## URL & Struktur Halaman

| Halaman | URL | Isi |
|---|---|---|
| Jadwal kuliah | `/Akademik/JadwalKuliah/Kuliah` | tabel hari → sesi (K/P) |
| Jadwal ujian | `/Akademik/JadwalKuliah/Ujian` | jadwal UTS/UAS |
| Jadwal per prodi | `/Akademik/JadwalKuliah/ProgramStudi` | jadwal publik per mayor |
| KRS | `/Akademik/KRS` | |
| Kehadiran | `/Akademik/Kehadiran` | presensi per matkul |
| Transkrip | `/Akademik/Transkrip` | |
| Kalender akademik | `/KalenderAkademik` | |

Cara menemukan URL lain: GET `/` lalu ekstrak semua `href` yang diawali `/Akademik/` dan `/Kegiatan/`. Menu lengkap ada di HTML beranda.

## Parse Tabel Jadwal — struktur tabel bersarang

Tabel jadwal punya **satu `<table>`** dengan 17 baris untuk 4 hari. Bentuknya: baris header (`Mata Kuliah / Kelas Paralel | Ruangan | Jam`), lalu **baris satu-sel sebagai header hari** (`Senin`), lalu baris data sampai hari berikutnya. Baris data memakai `colspan` sehingga jumlah `<td>` tidak seragam — deteksi hari dari **jumlah sel = 1**, bukan dari teks posisi tetap.

Kolom pertama berformat `"<K|P> <KODE> - <Nama> / <Kelas>"`, mis. `K STA2202 - Teori Peluang / 3`.

```python
import re
from bs4 import BeautifulSoup

HARI = {"senin","selasa","rabu","kamis","jumat","sabtu","minggu","ahad"}
soup = BeautifulSoup(s.get("https://studentportal.ipb.ac.id/Akademik/JadwalKuliah/Kuliah").text, "html.parser")

jadwal, hari = [], None
for tr in soup.find_all("table")[0].find_all("tr"):
    txts = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
    if len(txts) == 1:                      # header hari
        if txts[0].strip().lower() in HARI:
            hari = txts[0].strip()
        continue
    if len(txts) < 3 or txts[0].lower().startswith("mata kuliah") or not hari:
        continue
    m = re.match(r"^(\S)\s+(.+?)\s*/\s*(\S+)$", txts[0])
    if not m:
        continue
    jenis, nama, kelas = m.groups()
    jadwal.append({
        "hari": hari, "jenis": jenis, "nama": nama.strip(),
        "kode": nama.split(" - ")[0].strip(), "kelas": kelas,
        "ruang": txts[1], "jam": txts[2].replace("\u2013", "-"),
    })
```

- `jenis` = `K` (kuliah) atau `P` (praktikum). Satu matkul biasanya punya keduanya di hari yang sama dengan jam berbeda.
- `ruang` bisa `Ruangan Disesuaikan` untuk praktikum — jangan diperlakukan sebagai error; tetap salin apa adanya dan tandai ke user.
- Jam berformat `8:00-9:40` (bisa en-dash `–`); normalisasi ke hyphen sebelum parsing ke datetime.

## Kalau mau dimasukkan ke Google Calendar

Jangan reuse sesi Moodle untuk Google. Cek scope token dulu sebelum menjanjikan hasil:

```python
import json
d = json.load(open(r"C:\Users\nizar\AppData\Local\hermes\google_token.json"))
print(d.get("scopes"))
```

Scope yang dibutuhkan: `https://www.googleapis.com/auth/calendar`. Kalau yang ada hanya `.../auth/drive`, event tidak bisa dibuat — beri tahu user dan tawarkan re-auth lewat `skills/productivity/google-workspace/scripts/setup.py` sebelum mengklaim jadwal sudah masuk calendar.

Jadwal berulang mingguan → pakai `RRULE:FREQ=WEEKLY;BYDAY=MO;UNTIL=<akhir semester>`, bukan membuat ~16 event per sesi. Gabungkan `P` dan `K` sebagai event terpisah (ruang & jam beda), dan taruh ruang di `location` + `kode - nama (Kelas N)` di `summary`.
