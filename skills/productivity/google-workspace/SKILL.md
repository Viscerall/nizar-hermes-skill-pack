---
name: google-workspace
description: "Gmail, Calendar, Drive, Docs, Sheets via gws CLI or Python."
version: 1.2.1
author: Nous Research
license: MIT
platforms: [linux, macos, windows]
required_credential_files:
  - path: google_token.json
    description: Google OAuth2 token (created by setup script)
  - path: google_client_secret.json
    description: Google OAuth2 client credentials (downloaded from Google Cloud Console)
metadata:
  hermes:
    tags: [Google, Gmail, Calendar, Drive, Sheets, Docs, Contacts, Email, OAuth]
    homepage: https://github.com/NousResearch/hermes-agent
    related_skills: [himalaya]
---

# Google Workspace

Gmail, Calendar, Drive, Contacts, Sheets, and Docs — through Hermes-managed OAuth and a thin CLI wrapper. When `gws` is installed, the skill uses it as the execution backend for broader Google Workspace coverage; otherwise it falls back to the bundled Python client implementation.

## References

- `references/gmail-search-syntax.md` — Gmail search operators (is:unread, from:, newer_than:, etc.)
- `references/daily-brief.md` — daily/morning brief procedure: schedule + conflicts + meeting prep + urgent mail from Gmail and Calendar. Load it when the user asks for a morning brief, meeting preparation, or "what's on my calendar and what email needs attention."

## Scripts

- `scripts/setup.py` — OAuth2 setup (run once to authorize)
- `scripts/google_api.py` — compatibility wrapper CLI. It prefers `gws` for operations when available, while preserving Hermes' existing JSON output contract.
- `scripts/verify_gdoc.py` — verify a Google Doc after upload/conversion: title, inline-image count, body text, and required-string checks. Catches a conversion that dropped images or produced an empty body.

## First-Time Setup

The setup is fully non-interactive — you drive it step by step so it works
on CLI, Telegram, Discord, or any platform.

Run the setup script with Python from the Hermes environment, not an unrelated
system Python. `--install-deps` syncs Hermes' declared Google extra through PM;
after syncing, restart Hermes and rerun the OAuth command. If Hermes is not
importable, use `hermes setup` first rather than installing packages with pip.

Define a shorthand first:

```bash
GSETUP="python ${HERMES_HOME:-$HOME/.hermes}/skills/productivity/google-workspace/scripts/setup.py"
```

### Step 0: Check if already set up

```bash
$GSETUP --check
```

If it prints `AUTHENTICATED`, skip to Usage — setup is already done.

### Step 1: Triage — ask the user what they need

Before starting OAuth setup, ask the user TWO questions:

**Question 1: "What Google services do you need? Just email, or also
Calendar/Drive/Sheets/Docs?"**

- **Email only** → They don't need this skill at all. Use the `himalaya` skill
  instead — it works with a Gmail App Password (Settings → Security → App
  Passwords) and takes 2 minutes to set up. No Google Cloud project needed.
  Load the himalaya skill and follow its setup instructions.

- **Email + Calendar** → Continue with this skill, but use
  `--services email,calendar` during auth so the consent screen only asks for
  the scopes they actually need.

- **Calendar/Drive/Sheets/Docs only** → Continue with this skill and use a
  narrower `--services` set like `calendar,drive,sheets,docs`.

- **Full Workspace access** → Continue with this skill and use the default
  `all` service set.

**Question 2: "Does your Google account use Advanced Protection (hardware
security keys required to sign in)? If you're not sure, you probably don't
— it's something you would have explicitly enrolled in."**

- **No / Not sure** → Normal setup. Continue below.
- **Yes** → Their Workspace admin must add the OAuth client ID to the org's
  allowed apps list before Step 4 will work. Let them know upfront.

### Step 2: Create OAuth credentials (one-time, ~5 minutes)

Tell the user:

> You need a Google Cloud OAuth client. This is a one-time setup:
>
> 1. Create or select a project:
>    https://console.cloud.google.com/projectselector2/home/dashboard
> 2. Enable the required APIs from the API Library:
>    https://console.cloud.google.com/apis/library
>    Enable: Gmail API, Google Calendar API, Google Drive API,
>    Google Sheets API, Google Docs API, People API
> 3. Create the OAuth client here:
>    https://console.cloud.google.com/apis/credentials
>    Credentials → Create Credentials → OAuth 2.0 Client ID
> 4. Application type: "Desktop app" → Create
> 5. If the app is still in Testing, add the user's Google account as a test user here:
>    https://console.cloud.google.com/auth/audience
>    Audience → Test users → Add users
> 6. Download the JSON file and tell me the file path
>
> Important: On Windows, use forward slashes in paths for the setup script:
> `The JSON file path is: C:/Users/nizar/Downloads/client_secret_xxx.json`

Once they provide the path:

```bash
$GSETUP --client-secret "C:/Users/nizar/Downloads/client_secret_xxx.json"
```

If they paste the raw client ID / client secret values instead of a file path,
write a valid Desktop OAuth JSON file for them yourself, save it somewhere
explicit (for example `~/Downloads/hermes-google-client-secret.json`), then run
`--client-secret` against that file.

If they paste the raw client ID / client secret values instead of a file path,
write a valid Desktop OAuth JSON file for them yourself, save it somewhere
explicit (for example `~/Downloads/hermes-google-client-secret.json`), then run
`--client-secret` against that file.

### Step 3: Get authorization URL

Use the service set chosen in Step 1. Examples:

```bash
$GSETUP --auth-url --services email,calendar --format json
$GSETUP --auth-url --services calendar,drive,sheets,docs --format json
$GSETUP --auth-url --services all --format json
```

This returns JSON with an `auth_url` field and also saves the exact URL to
`~/.hermes/google_oauth_last_url.txt`.

Agent rules for this step:
- Extract the `auth_url` field and send that exact URL to the user as a single line.
- Tell the user that the browser will likely fail on `http://localhost:1` after approval, and that this is expected.
- Tell them to copy the ENTIRE redirected URL from the browser address bar.
- If the user gets `Error 403: access_denied`, send them directly to `https://console.cloud.google.com/auth/audience` to add themselves as a test user.

#### Mobile/headless fallback: OOB (Out-of-Band) flow

When the user cannot reach `localhost` (mobile device, no browser access), the setup script also supports the OOB redirect:

```bash
$GSETUP --auth-url --services calendar,drive --redirect-uri "urn:ietf:wg:oauth:2.0:oob" --format json
```

This returns an `auth_url` that shows an authorization code on a Google page instead of redirecting. The user copies the code and pastes it back. Then exchange with:

```bash
$GSETUP --auth-code "PASTED_CODE" --format json
```

#### Last resort: Chrome CDP + Playwright automation

When BOTH loopback and OOB fail (user cannot copy-paste from mobile browser), automate the entire consent flow in a Chrome instance launched via CDP:

1. **Launch Chrome with remote debugging** on a free port, copying the user's Chrome profile (skip locked `Cookies`/`Sessions` files):
   ```python
   # Launch Chrome with --remote-debugging-port=9336 using a temp profile dir
   ```
2. **Connect Playwright to CDP** and navigate to the OOB auth URL.
3. **Automate CAS login** (IPB SSO) → fill username/password → submit.
4. **Handle 2FA (TOTP)** — wait for user to provide code, fill `#token`, click `#loginButton` (NOT the hidden `#verifyButton`).
5. **Approve Google 2FA on phone** — user taps "Yes" on their device.
6. **Click Continue on account chooser** → select the correct account.
7. **Click Allow on consent screen** — all requested scopes.
8. **Capture auth code** from the OOB result page DOM: `input.SeVzkc` value.
9. **Exchange code + PKCE verifier** via `google_auth_oauthlib` (must use the same `code_verifier` from the flow that generated the auth URL). Save `{code, verifier}` to a temp file, then exchange.
10. **Verify token** has all requested scopes including `calendar`.

This flow worked when the user was on mobile and could not complete loopback or OOB manually. The key pitfalls:
- Chrome's primary profile locks `Cookies` and `Sessions` — copy files individually with `try/except PermissionError` to a temp dir.
- The copied profile lacks Google login cookies — full re-login via Playwright is required.
- 2FA form's visible submit is `#loginButton` (type=button), not the hidden `#verifyButton`.
- Consent screen redirects to `chrome://signin-dice-web-intercept.top-chrome/` after Allow — re-navigate to a fresh PKCE auth URL to capture the code from DOM.
- `flow.fetch_token(code=...)` fails "invalid_grant" if the code and verifier come from different PKCE flows — generate fresh URL, capture verifier from `flow.code_verifier`, navigate, click Allow, extract code, save both, then exchange.

### Step 4: Exchange the code

The user will paste back either a URL like `http://localhost:1/?code=4/0A...&scope=...`
or just the code string. Either works. The `--auth-url` step stores a temporary
pending OAuth session locally so `--auth-code` can complete the PKCE exchange
later, even on headless systems:

```bash
$GSETUP --auth-code "THE_URL_OR_CODE_THE_USER_PASTED" --format json
```

If `--auth-code` fails because the code expired, was already used, or came from
an older browser tab, it now returns a fresh `fresh_auth_url`. In that case,
immediately send the new URL to the user and have them retry with the newest
browser redirect only.

### Step 5: Verify

```bash
$GSETUP --check
```

Should print `AUTHENTICATED`. Setup is complete — token refreshes automatically from now on.

### Notes

- Token is stored at `~/.hermes/google_token.json` and auto-refreshes.
- If EVERY Google call fails with `AttributeError: 'int' object has no attribute 'rstrip'`, the token's `expiry` key is a number rather than an ISO 8601 string — see Troubleshooting. A token written by a hand-rolled OAuth script (rather than `setup.py`) is the usual cause.
- Pending OAuth session state/verifier are stored temporarily at `~/.hermes/google_oauth_pending.json` until exchange completes.
- If `gws` is installed, `google_api.py` points it at the same `~/.hermes/google_token.json` credentials file. Users do not need to run a separate `gws auth login` flow.
- To revoke: `$GSETUP --revoke`

## Usage

All commands go through the API script. Set `GAPI` as a shorthand:

```bash
GAPI="python ${HERMES_HOME:-$HOME/.hermes}/skills/productivity/google-workspace/scripts/google_api.py"
```

### Gmail

```bash
# Search (returns JSON array with id, from, subject, date, snippet)
$GAPI gmail search "is:unread" --max 10
$GAPI gmail search "from:boss@company.com newer_than:1d"
$GAPI gmail search "has:attachment filename:pdf newer_than:7d"

# Read full message (returns JSON with body text)
$GAPI gmail get MESSAGE_ID

# Send
$GAPI gmail send --to user@example.com --subject "Hello" --body "Message text"
$GAPI gmail send --to user@example.com --subject "Report" --body "<h1>Q4</h1><p>Details...</p>" --html
$GAPI gmail send --to user@example.com --subject "Hello" --from '"Research Agent" <user@example.com>' --body "Message text"

# Reply (automatically threads and sets In-Reply-To)
$GAPI gmail reply MESSAGE_ID --body "Thanks, that works for me."
$GAPI gmail reply MESSAGE_ID --from '"Support Bot" <user@example.com>' --body "Thanks"

# Labels
$GAPI gmail labels
$GAPI gmail modify MESSAGE_ID --add-labels LABEL_ID
$GAPI gmail modify MESSAGE_ID --remove-labels UNREAD
```

### Calendar

```bash
# List events (defaults to next 7 days)
$GAPI calendar list
$GAPI calendar list --start 2026-03-01T00:00:00Z --end 2026-03-07T23:59:59Z

# Create event (ISO 8601 with timezone required)
$GAPI calendar create --summary "Team Standup" --start 2026-03-01T10:00:00-06:00 --end 2026-03-01T10:30:00-06:00
$GAPI calendar create --summary "Lunch" --start 2026-03-01T12:00:00Z --end 2026-03-01T13:00:00Z --location "Cafe"
$GAPI calendar create --summary "Review" --start 2026-03-01T14:00:00Z --end 2026-03-01T15:00:00Z --attendees "alice@co.com,bob@co.com"

# Delete event
$GAPI calendar delete EVENT_ID
```

### Drive

```bash
# Search existing files
$GAPI drive search "quarterly report" --max 10
$GAPI drive search "mimeType='application/pdf'" --raw-query --max 5

# Look up a folder by name, then reuse its id as --parent for uploads
$GAPI drive search "name = 'Reports' and mimeType = 'application/vnd.google-apps.folder' and trashed = false" --raw-query --max 1
$GAPI drive create-folder "Reports"      # only when the search returned nothing

# Get metadata for a single file
$GAPI drive get FILE_ID

# Upload a local file (auto-detects MIME type)
$GAPI drive upload /path/to/report.pdf
$GAPI drive upload /path/to/image.png --name "Logo.png" --parent FOLDER_ID

# Download (binary files download as-is; Google-native files export to a
# sensible default — Docs→pdf, Sheets→csv, Slides→pdf, Drawings→png)
$GAPI drive download FILE_ID
$GAPI drive download DOC_ID --output ~/doc.pdf
$GAPI drive download DOC_ID --export-mime text/plain --output ~/doc.txt

# Create a folder
$GAPI drive create-folder "Reports"
$GAPI drive create-folder "Q4" --parent FOLDER_ID

# Share
$GAPI drive share FILE_ID --email alice@example.com --role reader
$GAPI drive share FILE_ID --email alice@example.com --role writer --notify
$GAPI drive share FILE_ID --type anyone --role reader        # anyone with link
$GAPI drive share FILE_ID --type domain --domain example.com --role reader

# Delete — defaults to trash (reversible). Use --permanent to skip the trash.
$GAPI drive delete FILE_ID
$GAPI drive delete FILE_ID --permanent
```

### Contacts

```bash
$GAPI contacts list --max 20
```

### Sheets

```bash
# Create a new spreadsheet
$GAPI sheets create --title "Q4 Budget"
$GAPI sheets create --title "Inventory" --sheet-name "Stock"

# Read
$GAPI sheets get SHEET_ID "Sheet1!A1:D10"

# Write
$GAPI sheets update SHEET_ID "Sheet1!A1:B2" --values '[["Name","Score"],["Alice","95"]]'

# Append rows
$GAPI sheets append SHEET_ID "Sheet1!A:C" --values '[["new","row","data"]]'
```

### Docs

```bash
# Read (a tabbed Doc returns a "tabs" array; single-tab and legacy Docs also return "body")
$GAPI docs get DOC_ID
$GAPI docs get DOC_ID --tab TAB_ID     # read one tab of a tabbed Doc

# Create a new Doc (optionally seeded with body text)
$GAPI docs create --title "Meeting Notes"
$GAPI docs create --title "Draft" --body "First paragraph..."

# Append text to the end of an existing Doc
$GAPI docs append DOC_ID --text "Additional content to append"
$GAPI docs append DOC_ID --tab TAB_ID --text "..."   # --tab required when the Doc has multiple tabs
```

### Docs — uploading a local .docx as a real, editable Google Doc

`drive upload` stores the file **as a Word document**, not a Google Doc, even though Drive happily renders it in the Docs viewer. The tell is the returned link: it contains `rtpof=true` (`.../document/<id>/edit?usp=drivesdk&...&rtpof=true&sd=true`). The user cannot edit that the way they edit a Doc, and it is not what "put it in Google Docs so I can edit" means. Do not hand over that link.

Convert on ingest instead — set the Drive `mimeType` to the Docs native type and send the .docx bytes as the media:

```python
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

creds = Credentials.from_authorized_user_file(TOKEN)   # never pass scopes= (rule 9)
drive = build("drive", "v3", credentials=creds)

f = drive.files().create(
    body={"name": TITLE, "mimeType": "application/vnd.google-apps.document"},
    media_body=MediaFileUpload(
        DOCX_PATH,
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        resumable=True),
    fields="id,name,mimeType,webViewLink",
).execute()
```

The returned `mimeType` must read `application/vnd.google-apps.document` and the `webViewLink` must **not** contain `rtpof=true`. Trash the intermediate non-native copy afterwards with `drive.files().update(fileId=..., body={"trashed": True}).execute()`.

**Always verify the converted Doc before sending the link.** Conversion can silently drop embedded images or leave the body empty, and a link that opens to a half-empty Doc is worse than no link. Run `python scripts/verify_gdoc.py <doc_id> --expect-images 18 --require "M0405251009" "40001"`. A naive text walk over `body.content` returns 0 characters — paragraph text sits at `body.content[].paragraph.elements[].textRun.content`, table text needs recursion through `table.tableRows[].tableCells[]`, and tabbed Docs hide the body under `tabs[].documentTab.body`. The script handles all three; don't re-derive it by hand.

**Public edit access is a separate call:**

```bash
$GAPI drive share DOC_ID --type anyone --role writer    # anyone with the link can EDIT
```

It returns `permissionId: "anyoneWithLink"`. `--role writer` is what makes it editable; `--role reader` is view-only. Widening access on a real document normally needs a confirmation (rule 1) — but when the user has already asked for it, do it in the same turn and report the resulting link.

## Output Format

All commands return JSON. Parse with `jq` or read directly. Key fields:

- **Gmail search**: `[{id, threadId, from, to, subject, date, snippet, labels}]`
- **Gmail get**: `{id, threadId, from, to, subject, date, labels, body}`
- **Gmail send/reply**: `{status: "sent", id, threadId}`
- **Calendar list**: `[{id, summary, start, end, location, description, htmlLink}]`
- **Calendar create**: `{status: "created", id, summary, htmlLink}`
- **Drive search**: `[{id, name, mimeType, modifiedTime, webViewLink}]`
- **Drive get**: `{id, name, mimeType, modifiedTime, size, webViewLink, parents, owners}`
- **Drive upload**: `{status: "uploaded", id, name, mimeType, webViewLink}`
- **Drive download**: `{status: "downloaded", id, name, path, mimeType}`
- **Drive create-folder**: `{status: "created", id, name, webViewLink}`
- **Drive share**: `{status: "shared", permissionId, fileId, role, type}`
- **Drive delete**: `{status: "trashed" | "deleted", fileId, permanent}`
- **Contacts list**: `[{name, emails: [...], phones: [...]}]`
- **Sheets get**: `[[cell, cell, ...], ...]`
- **Sheets create**: `{status: "created", spreadsheetId, title, spreadsheetUrl}`
- **Docs create**: `{status: "created", documentId, title, url}`
- **Docs append**: `{status: "appended", documentId, inserted_at, characters}`

## Rules

1. **Never send email, create/delete calendar events, delete Drive files, share files, or modify Docs/Sheets without confirming with the user first.** Show what will be done (recipients, file IDs, content, share role) and ask for approval. A direct, specific request to edit a named document authorizes that edit; don't ask for duplicate approval. For `drive delete`, prefer the default trash (reversible) over `--permanent`.
2. **For document layout or image/background requests, inspect rendered output before editing and verify it visually afterward.** Docs API text structure alone is not proof an image is absent: inspect inline/positioned objects and headers, then export to PDF or use a rendered view when available. Distinguish an image in the content flow from a true page background; do not claim a background layer was created or the file is ready until rendered output confirms the text overlays the image legibly. If the asset is not present or the API cannot implement the requested layering reliably, state that limitation and ask for the actual image or propose a verified alternative.
2. **Check auth before first use** — run `setup.py --check`. If it fails, guide the user through setup.
3. **Use the Gmail search syntax reference** for complex queries — load it with `skill_view("google-workspace", file_path="references/gmail-search-syntax.md")`.
4. **Calendar times must include timezone** — always use ISO 8601 with offset (e.g., `2026-03-01T10:00:00-06:00`) or UTC (`Z`).
5. **Respect rate limits** — avoid rapid-fire sequential API calls. Batch reads when possible.
6. **Drive bulk upload for NotebookLM** — to prepare materials for NotebookLM, upload the entire local folder to a Drive folder, then instruct the user to open NotebookLM → "New notebook" → "Add source" → "Google Drive" and select the uploaded folder. Use `drive create-folder` then loop `drive upload` for each file (script `tools/upload_kom2203_to_drive.py` is a working example; generalize when needed).
6b. **Mirror a local folder tree with the Python client, not a CLI subprocess loop.** `google_api.py` invoked via `subprocess` can exit 0 with empty stdout and never print a folder id — treat silence as failure, do not invent an id. Preferred path: `Credentials.from_authorized_user_file(token_path)` with **no** `scopes=` argument (rule 9), refresh if `creds.expired and creds.refresh_token`, then `build("drive", "v3", credentials=creds)`. Search the root folder first (`name = '...' and mimeType = 'application/vnd.google-apps.folder' and trashed = false`); create it only if the search is empty. Create one subfolder per local directory, then upload each file with `MediaFileUpload(..., resumable=True)` into that parent. Upload large PDFs a few at a time rather than one blocking loop of dozens — a 300s cell timeout leaves the tree half-written. After a timeout, list children and sizes before retrying; skip files already present with a matching name so you do not stack duplicates. Confirm with `about().get(fields="user(emailAddress)")` so the link is for the account that actually owns the folder. Do not call `drive share --type anyone` unless the user asked for a public link.
7. **`--raw-query` takes a complete Drive API query string, not a name.** Payload is `name = 'X' and mimeType = '...' and trashed = false`. Without the flag the argument is a plain full-text search, so a bare folder name will not reliably return the folder — and a folder lookup is only deterministic with the `mimeType = 'application/vnd.google-apps.folder'` clause. Always search-before-create so repeated runs reuse one folder instead of stacking duplicates.
8. **Pass `--name` whenever the uploaded file was generated.** `drive upload` defaults the Drive name to the LOCAL filename, so uploading straight out of a temp path stores `tmpab12cd.xlsx`. Generate into a temp *directory* and pass an explicit, dated name (`<Project>_<Scope>_<ISO date>.xlsx`) so successive exports do not collide and the Drive listing stays readable.
9. **Use the token's native scopes — do not artificially restrict them.** When calling `Credentials.from_authorized_user_file(token_path)`, omit the `scopes=` parameter. If the token already has a broader scope (e.g., full `drive` instead of `drive.file`), restricting it triggers `invalid_scope: Bad Request` on refresh. The token's stored scopes are the authoritative grant; only request additional scopes via re-auth if the token genuinely lacks what you need.
10. **Verify uploads by downloading back.** After `drive upload` (or direct `MediaFileUpload`), immediately download the file via `drive download FILE_ID` or `service.files().get_media(fileId=...)`, then check magic bytes / ZIP integrity (for DOCX) or PDF header. This catches truncated uploads, permission issues, and server-side corruption before telling the user the file is ready.
11. **`drive upload` never creates a Google Doc — convert on ingest.** Uploading a .docx yields a Word file (`webViewLink` contains `rtpof=true`) that the user cannot edit as a Doc. Set `body.mimeType = 'application/vnd.google-apps.document'` while sending the .docx media MIME so Drive converts it, trash the intermediate copy, then verify with `scripts/verify_gdoc.py` before sharing. See "Docs — uploading a local .docx as a real, editable Google Doc".

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `NOT_AUTHENTICATED` | Run setup Steps 2-5 above |
| `REFRESH_FAILED` | Token revoked or expired — redo Steps 3-5 |
| `AttributeError: 'int' object has no attribute 'rstrip'` | `google_token.json` has `expiry` as a NUMBER (e.g. `3599` — the OAuth `expires_in` seconds value written to the wrong key) instead of an ISO 8601 string, which is what `google.oauth2.Credentials.from_authorized_user_file` requires. **This kills every Google call** (Gmail, Drive, Calendar, Docs, Sheets) and the traceback never mentions `expiry` — it dies inside the library at `expiry.rstrip("Z")`. Fix: back up the token, then set `expiry` to any valid ISO string, e.g. `"2026-10-25T00:00:00.000000Z"` (a past timestamp forces an in-memory refresh from `refresh_token`). Re-check with `$GAPI drive search "" --max 1`. |
| `HttpError 403: Insufficient Permission` | Missing API scope — `$GSETUP --revoke` then redo Steps 3-5 |
| `AUTHENTICATED (partial)` or "Token missing scopes" | New write capabilities (Drive write/delete, Docs create/edit) require re-authorization. `$GSETUP --revoke` then redo Steps 3-5 to grant the upgraded scopes. |
| `HttpError 403: Access Not Configured` | API not enabled — user needs to enable it in Google Cloud Console |
| `ModuleNotFoundError` | Run `$GSETUP --install-deps` |
| Advanced Protection blocks auth | Workspace admin must allowlist the OAuth client ID |

## Revoking Access

```bash
$GSETUP --revoke
```
