---
name: static-site-optimize-and-host
description: "Use when a static site needs speed and private hosting."
---

# Static site: optimize → preview → host privately

For hand-written HTML/CSS/JS sites (personal pages, photo galleries, portfolios, invitation sites) where the goal is "someone opens this on a phone, and only the intended people can."

## Standing rules

- **When the user says run it, run it.** Do not answer a "go" with a restated plan, a status report, or an explanation of what you are about to do. The next message must be measured output or the real error text. Restating the plan reads as stalling and the user will call it out.
- **Never end a turn on a promise.** "I'll do it now", "next I will…", "say go and I'll start" is the same failure one step later: the turn is spent and nothing on disk changed. If the inputs are already readable and the work is bounded, do it in that turn and answer with the result. A promise the user has to answer with "lanjut" / "kerjakan sekarang" has already cost a round-trip, and repeating it costs trust.
- **Answer in the length the result deserves, not the length of the work.** For this class of task the useful reply is the diff, the commit, the URL and any real defect — not a narrative of phases, not a restatement of what was asked, not a table of measurements unless a number is being corrected. Prose between tool calls reads as stalling even when the work underneath is done.
- **Never quote a number you did not read from disk.** Sizes, counts, and percentages come from `du`, `ls -l`, or a JSON file you just opened. If the artifact does not exist yet, say so — an estimate formatted like a result is indistinguishable from a fabricated one, and one fabricated figure makes every later report untrustworthy.
- Measure before and after in the same session with the same command.
- **Probe before declaring a limit.** A capability you cannot see in your tool list is not proof it is absent — run one command (`pwd`, `whoami`, `uname -a`) and read where it lands before telling the user you cannot reach their files. Refusing an edit you could have made costs a full round-trip and reads as unwillingness, and the user will call it out. The same applies to content: "the project does not contain X" is a limit claim, so grep the files before asserting it — a blocker invented from a file you did not open blocks work that was never blocked.

## Step 1 — Read the whole project before editing

A personal static site is usually under ~20 KB of text (`index.html`, `app.js`, `config.js`, `style.css`). Read all of it in one pass so the image, mobile, and lazy-load changes stay consistent instead of being patched piecemeal. Never write CSS or attribute changes against markup you have not read.

## Step 2 — Measure, and check the encoder before touching anything

```bash
du -sh assets/ && ls -lS assets/ | head
python -c "from PIL import features; print(features.check('webp'))"
```

If the WebP encoder is missing, stop here. Discovering it after converting half the files is the expensive version of the same failure.

## Step 3 — Convert, and rewrite every reference in the SAME pass

Run `scripts/optimize_images.py` — it backs up originals, converts to WebP, rewrites references, and verifies. Defaults: longest side 1600 px, quality 82 (sharp on retina phones, no visible difference from the original).

**The trap that breaks the site:** converting `foto.jpg` → `foto.webp` renames the file. Any reference still saying `foto.jpg` renders as a broken image, so the page looks *destroyed* rather than *misconfigured*. Rewrite `index.html`, `app.js`, `config.js`, and `style.css` in the same operation as the conversion — never as a follow-up pass.

Text replacement cannot catch references built at runtime (`"assets/" + name` from an array). That is what the existence check in Step 4 exists for.

### Filling image slots before the real photos exist

When the user says "placeholder for now, I'll add the picture later", create a real image at the exact path the final photo will occupy, with the same filename they will later overwrite. One `Image.new("RGB", (W, H), paper)` plus centred text is enough; match the aspect ratio the existing photos already use so the layout does not reflow when the real one lands. Pointing the config at a missing path yields a broken-image icon, and reusing an existing photo shows the wrong memory — both come back as defects. Say plainly that the swap is a filename overwrite with no config edit.

**Match the neighbours by measurement, not by the conversion default.** Before adding a photo to an existing set, list every sibling's dimensions and take the dominant aspect ratio:

```bash
python -c "
from PIL import Image; import glob, os
for p in sorted(glob.glob('assets/*.webp')):
    im = Image.open(p); print(os.path.basename(p), im.size, os.path.getsize(p))"
```

The ratio is what the layout sees; absolute pixels are not. The commonest error is reading one number — "the longest side is 1200" — when the majority are 1200×1600, meaning short side 1200 and long side 1600; following the wrong one ships a picture smaller than everything around it. Crop only when the source ratio genuinely differs. A 1.25× upscale to match dimensions adds no detail, so say that out loud instead of presenting it as an improvement.

**Bytes per pixel finds the placeholders.** A 1200 px-wide WebP at ~5 KB is a flat colour field, not a photograph — every entry pointing at one has no picture yet. Report those slots as still waiting rather than assuming they are filled.

## Step 4 — Verify with three checks, not a glance

1. `du -sh assets/` — real before vs after.
2. `grep -rn "\.jpg\|\.jpeg" *.html *.js *.css` — must be empty.
3. Collect every `assets/<file>` reference from the text files and assert `os.path.exists` for each. This is the local equivalent of a 404 sweep and is stronger than reading server logs.

Any missing entry means stop and fix. Do not tell the user it works.

## Step 5 — Mobile

1. `<meta name="viewport" content="width=device-width, initial-scale=1">` in `<head>`. Without it a phone renders the desktop layout shrunk to a thumbnail — the single most common cause of "it's broken on my phone."
2. Then breakpoints in the stylesheet, then the horizontal-overflow sources: fixed `width: 900px`, images without `max-width: 100%`, oversized horizontal padding.

Check at an actual phone width, not by narrowing a desktop window until it approximately looks small.

## Step 6 — Lazy loading

`loading="lazy"` and `decoding="async"` **only work on `<img>`**. If the photos are set as CSS `background-image`, those attributes do nothing at all — use IntersectionObserver or `content-visibility` instead. Determine which the project uses before adding attributes that silently no-op.

## Step 7 — Preview over HTTP, never `file://`

```bash
cd <site_root> && python -m http.server 8080 --bind 127.0.0.1
```

Opening `index.html` directly breaks ES modules and `fetch()` on CORS, producing a blank page that looks like a code bug. After every edit, tell the user to hard-refresh (Ctrl+Shift+R) — otherwise they review a cached build and report the change as missing.

## Step 8 — Deploy, gate it, then verify the gate

```bash
npx wrangler pages project create <name> --production-branch main
npx wrangler pages deploy <dir> --project-name <name>
```

Create the project explicitly first — `wrangler pages deploy` otherwise prompts for project name and production branch, which hangs in any non-interactive run.

**The deploy URL is public the moment it deploys.** If the site is meant to be private, do not send the link to anyone until the gate is verified. That window is the entire risk of the operation.

Verify gating anonymously, not by logging in:

```bash
curl -sI https://<name>.pages.dev | head -3
```

Expect `302` to `<team>.cloudflareaccess.com`. A `200` means it is **not** gated — say so plainly instead of assuming the policy applied.

### GitHub Pages instead of Cloudflare

When the site is public and lives on GitHub, the deploy is just a push: Pages rebuilds `main` in about a minute and there is no gate to build.

**The folder you edit is often not the folder git knows about.** A project directory and a `*-deploy` directory created for pushing can both contain `index.html`, and only one has `.git` wired to the remote. Confirm with `git remote -v` in the directory you are about to commit in — a commit in the other one succeeds locally, prints a reassuring log line, and never reaches the site.

**Compare SHAs rather than trusting the push output:**

```bash
git rev-parse --short HEAD && git rev-parse --short origin/main
```

Different values mean the push did not complete. On rejection, `git pull --rebase` then push again; never `--force`, which discards commits that are not in the local clone.

**Then verify what the site actually serves**, with a cache-buster so the CDN cannot answer from its copy:

```bash
curl -s "https://<user>.github.io/<repo>/config.js?t=$(date +%s)" | grep -n '<changed-key>'
```

Sweep every referenced asset the same way — one `200` per file is the live equivalent of the local existence check in Step 4, and it is the only check that proves the deploy landed. For binary assets, download the body and decode it (`PIL.Image.open`) rather than trusting the status line: a truncated or empty file also answers `200` with the right `Content-Type`.

## Pitfalls

- **`This site can't be reached` on a `localhost:<port>` callback after clicking Allow is not an auth failure.** The OAuth code may already have been exchanged and stored; only the browser's return trip failed. Check the credential file (`%APPDATA%/xdg.config/.wrangler/config/default.toml` on Windows, `~/.config/.wrangler/config/default.toml` on Linux/macOS) and run `npx wrangler whoami` before redoing the flow. Re-running "just in case" costs the user a full login for nothing, and telling them the approval was lost when it was saved is a factual error.
- **Wrangler's OAuth login carries `pages:write` but no Access scopes.** It can deploy; it cannot create Access applications or policies. Access apps and the first-time Zero Trust team domain are dashboard work — plan for that instead of promising an API-only setup.
- **Access must cover the preview wildcard.** `*.pages.dev` preview deployments are public by default, so gating only the production hostname leaves every photo reachable at a `<hash>.pages.dev` URL.
- **`.convert("RGB")` drops transparency.** Photos are fine; a transparent PNG logo or mask comes out on a black background. Check for alpha before converting a mixed directory — the script skips those and lists them instead.
- **Keep the originals.** Copy to `assets/_original/` before overwriting, so conversion is reversible even without git — and say so when reporting, because the user's first question about a bulk rewrite is whether it can be undone.
- **`raw.githubusercontent.com` serves cached content.** A raw read still showing the old value is not evidence the commit failed to land. Read the repo itself — `git log --oneline -3`, `git status -sb`, `git rev-parse --short origin/main` — before telling the user their push did not work; the wrong diagnosis sends them to redo work that already succeeded.
- **Edit by counted splice, and read the diff before committing.** Assert the old value occurs exactly once, replace it, write back with the file's existing newline style, then `git diff --stat`. A replace that matched zero or twice is silent — the commit succeeds and the bug survives. A `--stat` showing every line changed means line endings or a BOM were rewritten, which buries the real change and makes review impossible. Write UTF-8 **without** BOM: Windows PowerShell's `Set-Content -Encoding UTF8` adds one, `[System.IO.File]::WriteAllText` with `UTF8Encoding($false)` does not.
- **A stale config looks exactly like broken code.** `config.js` is fetched at runtime and cached by browser and CDN, so after a data change the user can still be served the old values. When they report the old behaviour, verify the served file with a cache-buster before debugging any logic.
- **Order dated entries by the event, not by array position — and never leave a relative label such as `"Now"` inside a dated list.** A personal timeline is edited long after it was written, so the entry that was "now" at build time has become a past event; leaving the label there makes the page present the past as the present, and inserting new dated entries around it silently asserts a chronology that is wrong. Convert the label to an absolute date when you insert near it, and take the real order from the user's own account of what happened — the array does not know when the pick-up was, and a plausible-looking insert point costs a correction round-trip.
- **`node --check <file>` chained after a heredoc in the same command fails with `stdin is not a tty`** — the heredoc owns stdin. Run the syntax check as its own command; otherwise the error reads like a syntax fault in the file you just wrote.
- **Replacing an image at the same path is invisible.** Browser and CDN keep the old bytes, so the new photo looks like it never landed and the user reports it as missing. Give the new file a new name and update the reference in the same commit — then the URL itself proves which bytes are being served, and the old file stays as a rollback.
- **Print the parsed order after inserting, not just the count.** Re-read the data file, parse it, and list the entries in sequence — a count proves the entries exist, and only the sequence proves they landed where the story needs them.

## Scripts

- `scripts/optimize_images.py` — backup, WebP conversion, reference rewrite, and the reference-existence check in one run.

## References

- `references/countdown-timer.md` — timer and date defects on personal pages: the static-zero first second, the `distance < 0` branch that locks the display forever, `isNaN` guards, and why an ISO datetime must not carry a `Z`.
