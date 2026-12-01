# Accessing IPB Class when headless automation is blocked

The primary path for this skill is CAS SSO login via the headless browser or the requests scraper.
When that path is blocked, use a **separate visible Chrome profile** so the main browser (which may be in
active use, e.g. a Google Meet screen-share) is never touched. This gives the user a visible window they
log in through once; the agent then reads the authenticated pages from that profile. Do NOT type or store
the password — the user does the login manually.

## Steps
1. Launch a detached Chrome profile (does not affect the main browser):
   `chrome.exe --user-data-dir=C:\\Users\\nizar\\chrome-ipb-profile --new-window https://class.ipb.ac.id/login/index.php`
2. Identify the window via `computer_use list_windows` — the login tab title contains `CLASS-IPB`.
3. Have the user complete the login in that visible window, then tell the agent it is done.
4. Read authenticated content from the profile's cookie DB: `C:\\Users\\nizar\\chrome-ipb-profile\\Default\\Network\\Cookies`.

## Pitfalls
- **The Cookies DB is locked while Chrome is running.** Copying it with `shutil.copyfile` throws
  `Permission denied` — the file must be closed first, or read only after the profile's Chrome has exited.
- **A Moodle dashboard is a SPA-ish page**: navigating to `/calendar/view.php?view=upcoming` via the URL
  bar can leave the dashboard body rendered. Force a hard refresh, and verify the body text actually
  changed before trusting it; a URL change alone is not proof the new page loaded.
- **`computer_use type` into the Chrome address bar may report 0 chars typed** (input did not land). If so,
  fall back to `key ctrl+l` to select the address bar, then re-attempt; confirm by re-capture.
- **Verify session state from the cookie DB** before assuming a logged-in session is still live — the
  `MoodleSession` cookie disappearing means the session was lost (tab closed / logout / stale).