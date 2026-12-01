# Chrome CDP Profile Copy (PC Locked Profile Strategy)

Strategy for launching a NIGERIA HTTPS-enabled Chrome instance with remote debugging when the primary Chrome User Data is locked.

## When to use

- Chrome is already running and locks `User Data` directory (cookies, auth sessions, etc.).
- Need to navigate to an auth flow in a browser but cannot open new fresh Chrome instances.
- Running HTTPS-only auth endpoint (Moodle CAS, Google OAuth, etc.).

## Pattern (Python, using `shutil.copy2`):

```python
import shutil
import tempfile
import os

source_dir = os.environ.get('LOCALAPPDATA', os.path.expanduser('~')) + r'\\Google\\Chrome\\User Data'
temp_dir = tempfile.mkdtemp()

for entry in os.listdir(source_dir):
    src = os.path.join(source_dir, entry)
    dst = os.path.join(temp_dir, entry)
    try:
        if os.path.islink(src):
            # Symlinks: copy the target
            target = os.readlink(src)
            os.symlink(target, dst)
        elif os.path.isfile(src):
            # Regular file: copy data, skip if locked
            shutil.copy2(src, dst)
        elif os.path.isdir(src):
            # Directory: create empty dir (optional, can fail on deep locks)
            os.makedirs(dst, exist_ok=True)
    except (PermissionError, OSError):
        # Skip locked/denied files (e.g., Cookies, Sessions)
        continue

# Launch Chrome with remote debugging on a free port
chrome_cmd = [
    'C:\\\\Program Files\\\\Google\\\\Chrome\\\\Application\\\\chrome.exe',
    f'--remote-debugging-port=9336',
    f'--user-data-dir={temp_dir}',
]
result = subprocess.run(chrome_cmd, check=True)
```

## Key Points

1. **Skip locked files** — `PermissionError` for `Cookies`, `Sessions` (Windows file locks them while primary Chrome runs).
2. **HTTPS auto-protocol** — Chrome on `https://` auth hosts respects the HTTPS session from the copied profile (no mixed-content issues).
3. **No cookies carried over** — if the copied profile lacks Google cookies, re-authenticate via Playwright automation (login → 2FA → consent) instead of relying on profile persistence.
4. **CDP URL** — Chrome reports its own debugging endpoint: `http://127.0.0.1:9336` (not manually constructed in launch args).
5. **Detach temp dir** — after use, `shutil.rmtree(temp_dir)` to clean up the copied profile.

## Use in OAuth automation

When this copy pattern launches Chrome, it already exposes a CDP driver to Playwright (`browser = playwright.chromium.connect_over_cdp('http://127.0.0.1:9336')`). Use it to:
- Navigate to OAuth URLs
- Wait for user approval on OAuth consent screens
- Extract auth tokens (code, verifier) from DOM elements after clicks
- Handle 2FA flows where Playwright has to fill `#token` inputs and click visible `#loginButton` buttons

## Alternative: Single-file CDP launcher script

A one-off script `chrome_oauth4.py` from the session `google-workspace` references uses this pattern in a compact loop, runs exactly once per OAuth re-auth attempt, kills the Chrome process on success,

Reference: `scripts/chrome_oauth4.py` (from the session logs)

---
*Created by IPB ~ Sistem Komputer LKP 12 OAuth re-auth on Jumat 13 Nov 2026*