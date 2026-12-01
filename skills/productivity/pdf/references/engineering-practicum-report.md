# Engineering/Computing Practicum Reports → Multi-Page PDF

Class: a practicum or lab-assignment report that combines
- a Markdown/prose draft (analysis, explanations, answer sections)
- complete source code (C, C++, Python, …) embedded as listings
- results tables (benchmarks, timings, correctness checks)
- real console-screenshot evidence
- an identity cover page (dosen, NIM, matakuliah, soal, environment)

…into a single clean multi-page PDF.

This session's concrete instance was an OpenMP multicore-practicum report
(histogram + parallel merge sort) with GCC-built executables.

## Non-negotiable rules

### Working folder must NOT contain "hermes" / cache paths
User has explicitly rejected deliverables whose execution path or location
leaks an internal Hermes path (`C:\...\hermes\cache\...`).
- Set up a clean project directory under `C:\Users\nizar\Documents\<course>_practicum<NN>_<topic>\`
  (or an equivalent user-owned path with no Hermes/Agent tokens in it).
- Copy all `.c`/`.exe`/`.py`/source files there; compile and run every program FROM that folder.
- The report's cover page and any "jalur eksekusi" line must show that clean path, not the scratch path.
- The PDF file itself also lives in that folder (a Desktop copy is fine as a convenience duplicate).

### Screenshots: single fullscreen console, no stacked tabs, no notification toasts
The capture MUST show exactly ONE maximized console window occupying the screen, with:
- no overlapping/stacked `cmd.exe` windows
- no Windows 11 notification flyout / toast popups (Telegram, Discord, etc.) visible
- program output complete (reached the final `=== SELESAI ===` / prompt) before the shot

The working PowerShell capture recipe:
1. Close any open notification center / toasts first:
   `$ws = New-Object -ComObject WScript.Shell; $ws.SendKeys("{ESC}")`
2. Spawn ONE maximized cmd that runs the program and signals completion via a marker file:
   ```powershell
   $inner = "mode con: cols=150 lines=50 & title KEB2206 - $Cmd & cd /d `"$dir`" & $Cmd & echo. & echo === SELESAI === & echo done> `"$marker`" & pause"
   Start-Process -FilePath "cmd.exe" -ArgumentList "/c", $inner -WorkingDirectory $dir -WindowStyle Maximized
   ```
3. Poll for the marker file (bounded, e.g. max 180 s). Do NOT use a fixed `Start-Sleep` that assumes the program's runtime — long merges will be mid-output.
4. After the marker: one more `{ESC}` (dismiss any toast that appeared during the run) + 2 s paint delay, then capture:
   ```powershell
   $b  = [System.Windows.Forms.SystemInformation]::VirtualScreen
   $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
   $g = [System.Drawing.Graphics]::FromImage($bmp)
   $g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
   $g.Dispose()
   $bmp.Save($OutFile, [System.Drawing.Imaging.ImageFormat]::Png)
   ```
5. Verify each PNG:
   - `light pixels in right 25% of image < 0.05` → no open notification flyout
   - `dark pixels > 0.85` overall → one console fills the screen (no tab stacking)
   - Optionally `vision_analyze` the PNG and ask "is there any Telegram/notification panel visible?" before committing.
6. Taskbar is acceptable to remain visible (user said "gappa taskbar biarin aja"); do NOT crop it off unless asked.

### Reportlab TTF font registration
`TTFont` lives in `reportlab.pdfbase.ttfonts`, not `reportlab.pdfbase`. Wrong import is the
fastest way to lose an hour on this class of task:
```python
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
```
Register Segoe UI / Consolas under aliases (`FB`, `FBB`, `FM`, `FMB`) with Helvetica / Courier
fallback so the build never hard-fails on missing fonts:
```python
def _font(names):
    for n in names:
        p = os.path.join("C:/Windows/Fonts", n)
        if os.path.exists(p): return p
    return None
reg = _font(["segoeui.ttf","calibri.ttf","arial.ttf"])
# ...
if reg: pdfmetrics.registerFont(TTFont("FB", reg));  body_f = "FB"
```

### Long source-code listings must be split across pages
A single `Preformatted` block for a 7 KB `.c` file exceeds one A4 page and overflows the frame.
Split into page-sized chunks:
```python
PAGE_H     = A4[1] - topMargin - bottomMargin - 14
CODE_CHUNK = int((PAGE_H - 20) / 8.5)      # 8.5 pt = code-line leading
for s in range(0, n_lines, CODE_CHUNK):
    chunk = lines[s:s+CODE_CHUNK]
    story.append(_code_box(chunk))
    if s + CODE_CHUNK < n_lines:
        story += [Paragraph("(lanjutan)", cont_style), PageBreak()]
```

### Safe inline-markdown rendering
When embedding prose with `` `code` ``, `**bold**`, `*italic*` into reportlab Paragraphs:
- HTML-escape first, then split on backtick spans with `re.split(r"(`[^`]+`)", t)`
- Apply the `code` font to backtick parts ONLY; apply bold/italic regex to the non-code parts.
- Applying `*` regex over the whole escaped string corrupts contents of code spans that contain `*` (e.g. `int *a`, `t*blk`). Split-first is the only correct order.

### Benchmark methodology: median of N runs, not mean
Small-problem timing on low-core CPUs is noisy; use median-of-5 runs and state the
median explicitly in tables. Reset any accumulation arrays between repetitions with
`memset`/`=0` — a missed reset makes "parallel" appear arbitrarily slower and the
number becomes indefensible.

### Verify content after build
After `doc.build(story)`, run a `pypdf` script that prints `page_count`, per-page image
count, total embedded image count, and keyword hit-counts for the important section
headers and numbers (soal numbers, method names, CPU model, "Lampiran"). This is the
fastest way to catch "table silently dropped" or "code block overflowed" regressions
before handing the file to the user.

### Deliverable location
Always:
1. Build the PDF in the clean course folder (`Documents\...`).
2. `shutil.copy2` to `C:\Users\nizar\Desktop\<name>.pdf` for easy retrieval.
3. In chat, attach with `MEDIA:C:\Users\nizar\Desktop\<name>.pdf` (Telegram renders it inline).

## Pitfalls specific to this class

- **Fixed sleep in capture script** → long programs (20 M-element sort ~10 s, 5-run bench ~45 s)
  get shot mid-output. Use the marker-file polling loop, never a hardcoded `Start-Sleep`.
- **Reusing one maximized window across programs** → `mode con:` doesn't shrink a larger
  buffer; the console keeps its biggest size so far. Spawn a fresh `cmd.exe` per capture.
- **`taskkill /F /IM cmd.exe`** before a capture kills your own capture shell if it's a
  child of cmd. Skip the pre-kill on Windows unless you are certain the PowerShell capture
  is not nested under a `cmd.exe` you need.
- **Sending `Enter` to a maximized `cmd` waiting at `pause`** closes the window and
  ruins the next capture. Do NOT press Enter on the `pause`; just capture then let the
  script continue (or `taskkill` that specific `cmd` by PID after saving the PNG).
- **Notification-center toast during run**: even if you closed it before spawning the
  console, a new toast can appear during the 10–60 s program run. Send `{ESC}` again
  right before capture; that is why the recipe has a second `{ESC}` after the marker.
- **Windows fonts not found under `execute_code`'s kernel**: `C:/Windows/Fonts/*.ttf`
  paths work in subprocess Python, but calling `os.path.exists` from the kernel on a
  backslash path can fail — use forward slashes in Python strings.

## What NOT to capture
- The specific benchmark numbers (they change with every run on the user's machine).
- Which exact `.c` files / which questions — that is task-specific, not class-level.
- The specific cover-page field values (dosen names, NIM, etc.).
