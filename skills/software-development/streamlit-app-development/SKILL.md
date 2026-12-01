---
name: streamlit-app-development
description: "Use when building, debugging, or deploying Streamlit apps."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [streamlit, python, dashboard, deploy, community-cloud, secrets, auth, css]
    category: software-development
    related_skills: [design-taste-frontend, dogfood, github, systematic-debugging]
---

# Streamlit App Development

Build, restyle, gate, and ship Streamlit dashboards without losing turns to the
framework's two silent failure modes: one shared key namespace, and a deploy that
looks broken while it is actually healthy.

## When to Use

- Creating or restyling a Streamlit dashboard (layout, theming, CSS via containers)
- Adding or fixing auth gating, secrets handling, or session state
- Making a multi-user dashboard record WHO approved/rejected each record
- Rendering financial detail views (journal lines, invoice lines, any debit/credit table)
- Rebranding user-facing strings across the codebase before a deploy
- Debugging `StreamlitDuplicateElementKey`, blank pages, or phantom DOM elements
- Deploying to Streamlit Community Cloud and verifying it actually shipped

## 1. Keys are ONE flat registry

`st.container(key=)`, `st.form(key=)` and every widget `key=` register into the same
namespace. Two elements with the same string raise `StreamlitDuplicateElementKey`.

- **The traceback points at the widget, not the container.** When you see the error,
grep the whole file for the key string (`grep -n 'key="status_tab"' app.py`) before
reading the surrounding code — the other holder is usually a container or form
wrapping it.
- **Name containers as regions (plural), widgets as controls (singular):**
container `key="status_tabs"`, radio `key="status_tab"`. Wrapping existing widgets
in a new keyed container is the common way to introduce the collision.
- `st.container(key=...)` requires `streamlit>=1.38`; pin `streamlit>=1.38,<2` so a
Community Cloud install does not resolve below it.

## 2. Styling and grouping

Raw HTML cannot wrap widgets — Streamlit auto-closes the `<div>` at the markdown
boundary. Group with `st.container(key="name")`, which emits the class
`.st-key-name`, then target that class from ONE global `st.markdown("<style>...")`
block.

**Renaming a container key silently orphans its CSS.** Every `.st-key-<old>`
selector becomes dead, and the block renders unstyled with no error. After any
key rename, grep `.st-key-` for the old value and patch the selectors in the same
edit.

**Style Streamlit internals only after reading the live DOM.** The testids and
`data-baseweb` attributes of built-in widgets change between minor versions — a
selector copied from a blog, an LLM-written revision, or an older project of yours
silently matches nothing, and the widget keeps its default look with no error at all.
Before writing any selector that reaches inside a widget (`st.radio`, `st.selectbox`,
`st.number_input`), dump that widget's `outerHTML` from the running app and write the
selector against what is actually there. Concretely, in **1.66** neither
`label[data-baseweb="radio"]` nor `[data-testid="stRadio"] > label` exists: a radio
option is `label[data-testid="stRadioOption"]`, its circle is the
`> div > div:first-child` beneath it, and the option text sits in
`[data-testid="stMarkdownContainer"]`. Emission shape, hide rule and verification
snippet: `references/dom-selectors.md`.

**Prove an element is hidden from computed style, not from a screenshot.** A vision
pass over a dense sidebar misreads a cropped screenshot edge as a clipped layout and
sends you patching CSS that was never broken. Assert it instead:
`[...document.querySelectorAll(SEL)].filter(e => getComputedStyle(e).display !== 'none'
&& e.offsetHeight > 0).length === 0`.

## 3. Auth gate

Fail closed: render the password form, then `st.stop()`. Never fall through to the
data pages when the secret is unset.

- Blank page with a successful HTTP 200 usually means **the secret is missing**, not
that rendering broke — check `APP_PASSWORD` before touching the layout.
- Local dev: `.streamlit/secrets.toml` (gitignored). Production: Streamlit Cloud →
Settings → Secrets. Keep the dev password and the prod password separate.
- On success set a `st.session_state` flag and `st.rerun()`; the gate reads the flag
at the top of the script.
- **Capture the operator's identity at login — never hardcode a person's name.** In a
dashboard shared by a team, thread the name entered at login into every write that
records "who did this" (approve / reject / recompute) and into the sidebar footer.
Then fix the neutral defaults on the DB and CLI helpers too (`reviewer: str = "Tim X"`):
"semua aktivitas tercatat atas nama <one person>" is read as an attribution bug by the
other users, not as cosmetics.
- **Adding a field to the login form silently breaks its `AppTest` assertions.** Tests
index `at.text_input[0]` / `at.button[0]`; a new field shifts every index that follows
it. Re-read the gate test and update the indices in the same edit, and re-run the suite
before committing. Recipe: `references/apptest-auth-gating.md`.

## 4. Rebrand / user-facing string sweep

A user pointing at one visible label means the old name is everywhere. Before
editing, inventory it across every extension, because the visible login screen is
rarely the only surface:

- `set_page_config(page_title=..., page_icon=...)` — the browser tab
- sidebar brand block, login heading, captions
- export/report titles and sheet headers (Excel writer `ws.cell(row=1, ...)`)
- cloud folder constants (Drive/Dropbox folder names)
- `argparse` descriptions, README title, module docstrings

Grep the old brand case-insensitively without `--include` filters
(`grep -RniE 'OldBrand' --exclude-dir=.git .`) so `.md`, `.bat`, `.toml` and `.sql`
are not skipped. Then re-grep to prove zero hits before committing.

## 5. Local smoke run

```bash
python -m py_compile dashboard.py app/auth.py app/cli.py   # catches syntax before a slow boot
netstat -ano | grep 8501 | grep LISTENING | awk '{print $5}' | while read p; do taskkill /F /PID $p; done
python -m streamlit run dashboard.py --server.port 8501 --server.headless true
sleep 12 && curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8501/
```

Boot takes ~10–15 s; curling immediately returns a connection error, not a code bug.

**Verify the rendered page with a screenshot or `document.body.innerText`, not the
accessibility snapshot.** Streamlit keeps elements from earlier runs in the delta
DOM, so the a11y tree can still list a login form after a successful login while the
visible page is clean. Confirming with vision before "fixing" keeps you from chasing
a bug that does not exist — and when the snapshot and the pixels disagree, the pixels
are the app.

Walk every page and every tab state once (each radio/segment option re-runs a
different query path); a page that only renders on the default tab is not verified.

To check a phone viewport, resize the browser to 390x844 with the Playwright MCP tool
(`browser_resize`) *after* logging in — the built-in browser has no resize, and a
CSS-only `matchMedia` probe does not exercise the real layout. A file edit hot-reloads
the Streamlit script but drops the session, so re-submit the login form before
re-inspecting the DOM.

**Injected CSS is cached per-session — a hot-reload does NOT update it.** After any
CSS change, reload the full page (Playwright: `page.reload(); await page.waitForTimeout(3000)`)
before measuring DOM rects or asserting visibility. Without a full reload the browser
keeps the old stylesheet and you will chase a "fix" that was already applied.

## 5b. Diagnose click-swallowing overlays

A pill / radio that looks in place but ignores clicks is usually covered by a sibling
or ancestor rendered in the same `stVerticalBlock`. Find the culprit with
`document.elementFromPoint` at the control's center:

```js
const el = document.elementFromPoint(midX, midY);
const chain = [];
while (el && el !== document.body) {
  chain.push({tag: el.tagName, testid: el.getAttribute('data-testid'), cls: el.className?.slice(0,60)});
  el = el.parentElement;
}
```

The first element in the chain that is **not** the target label (or its descendants)
is the blocker. Raise the target with `position:relative; z-index:2` scoped under
its `.st-key-*` container, or hide the blocker on mobile with a scoped selector.

## 6. Deploy

Community Cloud apps linked to a branch rebuild automatically on push: **`git push`
is the deploy step**, there is no separate deploy command and no CLI required.

Before pushing: `git status --short` to see what a bare `git add -A` would include
(local tool dirs, scratch notes, screenshots), `git ls-files .env .streamlit/secrets.toml`
to prove secrets are untracked, and `git diff --check` for whitespace errors. Keep
browser screenshots and other QA artifacts out of the repository unless they are an
explicit deliverable; add a focused ignore rule or remove them before committing.

When the user explicitly asks to run and push, execute the fix, test the original
symptom in the live app, run the full test suite, and push in the same turn—do not
pause for another confirmation after the requested action is clear.

Then confirm the deploy by reading the deployed app, not the dashboard UI — the run
recipe and its failure table live in `references/community-cloud-deploy.md`.

## 7b. Mobile navigation

Streamlit's default header holds the sidebar-open/close toggle. Hiding the whole
header with `header[data-testid="stHeader"]{display:none}` makes the sidebar
impossible to reach on phones — there is no other control, and "tools/menu
inaccessible on mobile" is the symptom. Do it the other way:

- **Hide the header on desktop only, show it on mobile.** `@media (min-width:901px)
  { header[data-testid="stHeader"]{display:none} }`. On mobile, reserve explicit
  top padding below the fixed Streamlit header before placing the first app control;
  otherwise the header can intercept clicks even when the control's visual position
  looks correct.
- **Choose one mobile menu surface and remove the competing layer.** A horizontal pill
  `st.radio` rendered in the content area (styled `display:flex; overflow-x:auto` under
  900px, hidden on desktop) can mirror the sidebar menu. When this mirror is the primary
  mobile menu, hide the full `[data-testid="stSidebar"]` and its collapse button under
  the same breakpoint; an open ~300px sidebar remains a pointer-intercepting layer, so
  `z-index` on the pills alone does not reliably make them clickable. Keep sidebar and
  mobile radio routing on one `st.session_state["page"]` key when both surfaces exist.
  Verify every pill with a real click and assert the route/title/state changes; bounding
  boxes and screenshots alone do not prove that a control is usable.
- **Tables keep their desktop shape on phones — do not convert them to cards.** This
  user reads a mobile label+amount card list as "a different table" and asks why the
  phone view changed. Give the *same* `<table>` an `overflow-x:auto` wrapper, keep the
  header row sticky, and let the reader scroll sideways. Card variants are for
  KPI/metric strips only, never for a data table the user compares against desktop.
- **KPI / metric strips: use `display:grid`, not `display:flex` + `flex-wrap`.** Grid
  with `repeat(4,minmax(0,1fr))` on desktop and `repeat(2,minmax(0,1fr))` under 900px
  keeps cells equal-width and symmetric; flex-wrap gives ragged, asymmetric widths
  that read as "not clean". Add explicit `border-right`/`border-bottom` rules per
  `:nth-child` so the dividers stay 1px and aligned.
- **Topbar with a selectbox: use a controlled grid, not incidental flex wrapping.**
  Style the keyed horizontal block as `grid-template-columns:minmax(0,1fr)
  minmax(145px,280px)` with an explicit gap and `min-width:0` on both columns.
  At genuinely narrow widths, switch deliberately to a single-column stack:
  `display:flex; flex-direction:column; align-items:stretch`, set the selectbox and
  `[data-baseweb="select"]` to `width:100%`, and add explicit vertical spacing. This
  prevents the branch picker from colliding with the title or adjacent utility text;
  uncontrolled flex wrapping creates a stray offset and makes the picker appear
  detached from the title.

## 8. Detail views: totals the reader can actually see

"Total debit/kredit nggak kelihatan" is almost never a data bug — it is a total that
lives in a footer the reader never scrolls to. Put it where the eye already is.

- **Render a totals strip ABOVE the table**: one flex row of cells (`Total debit`,
  `Total kredit`, balance state + line count), then keep the `<tfoot>` row as well.
  Redundant on purpose: the strip survives narrow viewports and long tables.
- **Sum the line items in the renderer** (`sum(it["debit"] for it in items)`) instead of
  reading a `draft["total_debit"]` field — hydrated dicts often carry no such key, and a
  `KeyError`/`Decimal("None")` on the detail page reads to the user as the app being broken.
- **State the imbalance, don't just flag it**: badge `Selisih Rp 1.336` beats
  `Tidak seimbang`, and block approve with a warning when debit != credit.
- **Wide tables clip their last column.** Wrap in `<div style="overflow-x:auto">`, give
  the free-text column `white-space:normal` + `min-width`, and right-align numeric
  columns with `font-variant-numeric:tabular-nums`. Without this the description
  truncates mid-word and the reader cannot tell what a line is.
- **Injected CSS takes theme tokens only.** A bare keyword (`background:translucent`)
  is silently dropped by the browser and the block renders half-styled with no error —
  always `var(--surface)` / `var(--border)`.

## Pitfalls

| Symptom | Cause | Fix |
|---|---|---|
| `StreamlitDuplicateElementKey` on a widget line | container/form holds the same key | rename the container to a plural region key |
| Block renders unstyled after a key rename | `.st-key-<old>` selectors orphaned | grep `.st-key-` and update all selectors |
| Blank page, HTTP 200 | auth gate fail-closed, secret missing | set `APP_PASSWORD` locally and in Cloud Secrets |
| Login form "still visible" after login | stale delta DOM in the a11y snapshot | confirm with a screenshot / `innerText` |
| Widget keeps its default look, no error | selector uses an outdated testid / `data-baseweb` value | dump the widget's `outerHTML` from the running app, rewrite the selector |
| "Layout clipped / cut off" per vision, but rects are inside the viewport | screenshot framing, not the app | measure `getBoundingClientRect()` before editing CSS |
| `streamlit.app` spins forever | wrapper proxy still waiting, app already healthy | open the `~/+/` frame URL |
| Old brand on tab/exports/Drive | sweep done on `.py` only | grep every extension, then re-grep for zero |
| `TypeError: helper() takes 2 positional arguments but 1 was given` | caller passes the raw payload to a helper that rebuilds from a computed object (result + COA/mapping) | grep the callee signature, then reproduce the original inputs (`calculate(payload)` + active COA map from DB) before calling |
| Total row invisible / last column clipped | totals only in `<tfoot>` of a table wider than the container | totals strip above the table + `overflow-x:auto` wrapper + wrapping text column |
| Block renders half-styled, no error | bare color keyword or typo in injected CSS | use `var(--token)` for every themed value |
| Gate tests fail after a login-form change | `AppTest` indices shifted by the new field | update `text_input[i]` / `button[0]` indices in the same edit |
