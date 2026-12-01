---
name: buka-spotify
description: Use when Nizar asks to open Spotify on this Windows machine, or when Spotify shows a black window / "Reload" error page and needs recovering. Opens the Store app, detects the black-window and reload-page failure modes, restarts or clicks Reload, then verifies the app really loaded.
---

# buka-spotify — open and recover Spotify desktop on Windows

Spotify on this machine (Microsoft Store package
`SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify`) has three failure modes:

1. **Black window** — process alive, window painted but nothing rendered.
2. **Reload error page** — Spotify shows "Something went wrong" with a
   **Reload** button.
3. **Nothing opens** — no process at all.

This skill handles all three and confirms real content before reporting
success. Never claim "Spotify sudah terbuka" from `Start-Process` alone — a
launched process is not a working window.

## Run it

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "$LOCALAPPDATA\hermes\skills\creative\buka-spotify\scripts\buka_spotify.ps1"
```

Add `-Verbose` for a step log. Exit code `0` = loaded and verified.

The script prints a single JSON object:

```json
{"ok":true,"phase":"loaded","restarts":0,"reloadClicked":true,
 "windowTitle":"Kahitna - Masihkah Ada Diriku","signals":["Home","Search","Browse"]}
```

`ok:false` means it gave up — read `phase` (`no_process`, `black_window`,
`reload_stuck`, `no_window`, `no_window_after_restart`, `no_window_after_reload`,
`still_empty_n_times`, `unverified`) and report that honestly instead of retrying
blindly. For `reload_stuck`, the script auto-escalates to full process kill
and fresh restart before giving up.

## The flow it implements

```
start app (shell:AppsFolder)
  └─ wait up to 40s for a Spotify window
     └─ window missing?  → restart once → still missing? → fail "no_window"

check window for UI signals (Home / Search / Browse buttons)
  └─ zero signals in BOTH attempts → black window
     → kill all Spotify.exe → relaunch → re-check
        └─ still black after 2 restarts → fail "black_window"

look for a "Reload" button
  └─ found → invoke it → wait for content to replace the error page
     └─ still showing Reload after 2 clicks → "reload_stuck"
        → kill ALL Spotify.exe processes → fresh restart via shell:AppsFolder
           └─ re-check for content signals → ok:true if Home+Search present

final verify: content signals present AND no Reload button
  → ok:true
```

## Why each step exists

**Black window is detected by missing UI signals, not by screenshots.**
Screenshots time out on this box (30s) and can't distinguish a black window
from a slow one. Instead the script reads the UI Automation tree: a healthy
Spotify window always exposes `Home`, `Search`, and `Browse` buttons; a black
window exposes none. This is deterministic and fast.

**Reload is clicked via `InvokePattern`, not mouse coordinates.** Coordinates
break on DPI scaling and window position. The button is located by accessible
name (`Reload`, `Muat ulang`, `Muat Ulang`, `Refresh` — Spotify localizes it)
and invoked directly.

**Restart is a hard kill of every `Spotify.exe`.** Spotify runs 8–9 helper
processes; killing only the main one leaves the renderer holding the
broken window.

**Verification requires positive signals.** Absence of an error is not
success — a half-painted window also has no error. The script demands
`Home`+`Search` before returning `ok:true`.

## Known quirks

| Symptom | Cause | Handling |
|---|---|---|
| `Start-Process spotify` exits 0 but nothing appears | `WindowsApps\Spotify.exe` is a stub alias | always launch via `shell:AppsFolder\<PackageFamilyName>!Spotify` |
| 8+ `Spotify.exe` in tasklist | normal — Spotify is multi-process | count is not a health signal |
| Window title is a song name | Spotify titles the window after the current track | match window by process owner, not by title |
| A browser tab opens during recovery | Spotify's WebView2 error page exposes itself as a page | cosmetic; the skill ignores browser tabs |
| `$` disappears from inline PowerShell | bash eats `$var` before PowerShell sees it | write `.ps1` files and run with `-File`, never inline `-Command` with variables |
| Reload button clicked but error page persists | WebView2 renderer stuck | kill ALL Spotify.exe, fresh restart via shell:AppsFolder |
| Search/URI returns "Couldn't find that song" | Track not available in current region | try artist page or album page instead |

## Files

```
scripts/buka_spotify.ps1        the whole flow, JSON output
scripts/spotify_state.ps1       read-only probe: window tree, buttons, texts
```

`spotify_state.ps1` is useful on its own to inspect what Spotify is showing
without changing anything. Run it first to diagnose state before deciding
on recovery action — it reports process IDs, window title, all button names,
and all text elements (including error messages like "Something went wrong").
