# Streamlit Community Cloud — deploy and verify

Deployment is `git push` to the branch the app is linked to. Everything below is
about proving it actually shipped, and telling "still building" from "broken".

## Checks, in order

```bash
# 1. The push landed on the remote
cd <repo> && git log -1 --oneline && git ls-remote origin refs/heads/main

# 2. Reachability (follow redirects; record the final URL too)
curl -sL -o /dev/null -w "%{http_code} %{url_effective}\\n" https://<app>.streamlit.app/

# 3. The app's own frame — this is the app, not the wrapper
open https://<app>.streamlit.app/~/+/
```

Then, in the browser: screenshot the `~/+/` frame. The login screen (or the first
page for a public app) rendering there **is** the deploy verification. Log in and
walk the pages once if the change touched anything behind auth.

## Reading the responses

| Response | Meaning |
|---|---|
| `200` + spinner only | wrapper proxy waiting; check the `~/+/` frame before concluding anything |
| `303` to `/-/login?payload=...` | private app, viewer auth required — not a failure |
| `~/+/` frame renders login/dashboard | deployed and healthy, regardless of the outer page |
| `~/+/` frame shows a traceback panel | real crash — read it, fix, push again |
| frame shows "app is sleeping" / wake control | idle app, needs a click or a request to wake |
| connection refused / DNS error | build never started; confirm the app is linked to this repo and branch |

## Timing

Expect **2–5 minutes** from push to a responsive app: dependency install dominates,
and the spinner persists for the whole rebuild. Do not start debugging before that
window has passed; a bare spinner everywhere is "building", a traceback in the frame
is "crashed".

## Secrets the app needs

Set in the Cloud UI under Settings → Secrets, in TOML form:

```toml
APP_PASSWORD = "…"
DATABASE_URL = "…"
```

A missing value surfaces as a blank page or an auth-gate error, not as a build
failure — the build stays green while the app is unusable. Verify the secret names
match what the code reads (`grep -rn 'st.secrets\\|_secret(' app/ dashboard.py`).

## Rollback

```bash
git revert --no-edit <bad-commit> && git push origin main
```

The push triggers a rebuild; no dashboard interaction needed. Re-verify through the
`~/+/` frame after the rebuild window.
