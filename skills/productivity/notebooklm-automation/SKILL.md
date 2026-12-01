---
name: notebooklm-automation
category: productivity
description: Automate NotebookLM from Drive via Playwright.
---

# NotebookLM Automation Skill

## When to Use
- User wants to create a NotebookLM notebook from a Google Drive folder
- Recurring need to populate notebooks with course materials, research papers, project docs
- Avoid manual UI clicking for bulk uploads

## Prerequisites
- Python 3.10+ installed with `py` launcher on Windows
- Playwright installed: `py -m pip install playwright && py -m playwright install chromium`
- Google account with access to target Drive folder
- Drive folder already exists with files (use `google-workspace` skill to upload first)

## Procedure

### 1. Generate/Update Automation Script
Create `notebooklm_automation.py` with robust selectors and manual fallbacks:
```python
# Core pattern: try multiple selectors, fall back to manual wait
selectors = [
    'button:has-text("New notebook")',
    'button:has-text("Create new")',
    '[aria-label*="new" i]',
    # ... more fallbacks
]
for selector in selectors:
    try:
        await page.locator(selector).first.click(timeout=3000)
        break
    except:
        continue
else:
    # Manual fallback
    print("⚠️  Click manually...")
    await page.wait_for_url("**/notebook/**", timeout=120000)
```

### 2. Create Windows Launcher (`run_notebooklm.bat`)
Use `py` launcher (not `python`) for Windows compatibility:
```bat
py --version >nul 2>&1 || (echo Install Python & exit /b 1)
py -c "import playwright" >nul 2>&1 || (py -m pip install playwright && py -m playwright install chromium)
py notebooklm_automation.py --folder-name "..." --notebook-name "..."
```

### 3. Run Automation
```powershell
cd C:\Users\nizar
.\run_notebooklm.bat
```

### 4. Handle First-Run Login
- Browser opens to `https://notebook.google.com/`
- User logs in manually (Google SSO)
- Script detects login completion via URL change
- Subsequent runs use existing session (if browser profile persists)

### 5. Drive Picker Navigation
- Wait for iframe with `drive` or `picker` in URL
- Search folder by name in Drive picker search box
- Click folder → Ctrl+A to select all → Click Insert/Select
- Fallback: manual completion with 5-min timeout

## Pitfalls & Rules
- **Selector brittleness**: NotebookLM UI changes frequently. Always provide 5+ selector fallbacks per action + manual wait fallback. Never assume a single selector works.
- **`py` vs `python` on Windows**: Use `py` launcher in scripts/launchers. `python` command often missing from PATH even when Python installed.
- **Drive picker iframe**: The Google Drive picker loads in a cross-origin iframe. Must iterate `page.frames` to find it by URL containing `drive` or `picker`.
- **First-run login**: Cannot automate Google SSO. Script MUST pause and wait for manual login on first run. Use `page.wait_for_url("https://notebook.google.com/**", timeout=120000)`.
- **File processing time**: Large PDFs take minutes to index in NotebookLM. Script should wait for `networkidle` + extra timeout after insert.
- **Session persistence**: Playwright uses fresh profile each run. User must log in each time unless `user_data_dir` is configured (add if recurring need).

## Input Parameters
- `--folder-name`: Exact Google Drive folder name (case-sensitive)
- `--notebook-name`: Desired NotebookLM notebook title
- `--headless`: Optional, run browser hidden (not recommended for first run)

## Output
- New NotebookLM notebook at `https://notebook.google.com/notebook/<id>`
- All files from Drive folder added as sources
- Browser stays open for verification

## References
- `references/playwright-patterns.md` — robust selector patterns, iframe handling, manual fallbacks
- `references/drive-picker.md` — Google Drive picker iframe navigation quirks

## Related Skills
- `google-workspace` — upload files to Drive folder first (prerequisite)
- `ipb-class-scraper` — scrape course materials, then upload to Drive → NotebookLM pipeline