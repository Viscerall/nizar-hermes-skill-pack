---
name: third-party-package-audit
description: "Audit just-installed packages for safety."
version: 0.1.0
author: "Nizar Adi Saputra (visceralll), Hermes Agent"
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [security, audit, npm, supply-chain]
    related_skills: [requesting-code-review]
---

# Third-Party Package Audit Skill

Audit a freshly-installed third-party package/tool (npm, pip, cargo, etc.) for safety signals without mutating the live install or app state. Focus: read-only fact collection, dependency red-flag mapping, and a concise risk summary.

## When to Use

- User says "audit aman ga", "cek package ini", "review install" after an `npm i -g`, `pip install`, `cargo install`, etc.
- User wants a safety check before running/connecting a new remote-access tool.
- Suspicious warnings appeared during install (native build scripts, postinstall, obfuscated bundles).

**Don't use for:**
- Vulnerability scanning of your own codebase (use `requesting-code-review`).
- Automated CI/CD audit pipelines.
- Fixing/upgrading vulnerable deps — this is read-only assessment only.

## ALWAYS-ON RULE (hard gate)

**Every audit request is READ-ONLY by default.** Never run `npm install`, `npm i --package-lock-only`, `npm audit fix`, `pip install`, or any command that writes to the live install directory or app state files (`~/.config/...`, `~/.9remote/...`, keys.json, approvedDevices.json, etc.).

- If `npm audit` needs a lockfile, create it in a **scratch copy** of `package.json` (see Procedure).
- If you must inspect a state file, **copy it first**; never delete-then-restore.
- Ask before any write. Snapshot > mutate.

## Prerequisites

- Terminal access (bash on Windows via git-bash/MSYS).
- `npm`, `pip`, `cargo` etc. on PATH for the target ecosystem.
- `jq` helpful for JSON parsing (not required).

## Procedure (npm-focused, adaptable)

1. **Locate the installed package**
   ```bash
   npm list -g --depth=0 | grep <name>
   # or
   which <binary>
   ```
   Completion: found the install prefix and version.

2. **Fetch registry metadata (read-only)**
   ```bash
   npm view <name> --json
   ```
   Check: `license`, `maintainers`, `dist.integrity` (signature), `dist.signatures`, `dependencies`, `optionalDependencies`, `scripts.postinstall` / `scripts.install`, `repository.url`.
   Completion: JSON captured; note native/FFI deps, postinstall, network deps.

3. **Inspect the installed tree (read-only)**
   ```bash
   ls -la <install-prefix>/node_modules/<name>/
   cat <install-prefix>/node_modules/<name>/package.json
   # Check for:
   # - dist/ with large obfuscated bundles (.cjs > 1MB)
   # - postinstall / install scripts in package.json
   # - native deps: node-pty, koffi, robotjs, node-screenshots, sharp, etc.
   # - networking: ws, socket.io, web-push, http-proxy, https-proxy-agent
   ```
   Completion: file list + package.json saved to scratch.

4. **Read-only npm audit via scratch lockfile**
   ```bash
   # Copy package.json to scratch dir
   mkdir -p /tmp/audit-<name> && cp <install-prefix>/node_modules/<name>/package.json /tmp/audit-<name>/
   cd /tmp/audit-<name>
   npm i --package-lock-only 2>/dev/null
   npm audit --json 2>/dev/null
   ```
   Completion: vulnerability list captured; no write to live install.

5. **Check app state files (if remote-access tool)**
   ```bash
   ls -la ~/.config/<tool>/ ~/.local/share/<tool>/ ~/.<tool>/
   # Copy before reading if sensitive
   ```
   Completion: config/keys/approved-devices listed; no modifications.

6. **Summarize risk factors**
   - Registry integrity: signed? maintained?
   - Native/FFI deps present? (koffi, node-pty, robotjs, node-datachannel, sharp, node-screenshots)
   - Postinstall/install scripts? What do they do?
   - Network capabilities: ws, socket.io, web-push, tunneling (cloudflared), mDNS.
   - Obfuscated/large minified bundles in dist/.
   - Vulnerabilities: only dev-dep chain? prod chain? severity?
   - App state: approved devices, keys, tunnels — are they expected?
   Completion: concise bullet risk summary delivered to user.

## Pitfalls

- **Running audit commands in the live global install dir** creates `package-lock.json` there (283 KB in this session) and pollutes the artifact.
- **Deleting a state file to "reset" it** — the app may regenerate with different defaults; always copy first.
- **Parens in `echo` inside `||` chain** breaks bash: `echo exists || echo absent (no file)` → syntax error. Quote the label: `echo 'absent (no file)'`.
- **Assuming `npm audit` exit code = safe**. It exits 0 even with vulns; parse the JSON.
- **OptionalDependencies that failed** (robotjs, node-pty on some platforms) — they may silently disable features; note which loaded.
- **Tunnel/binaries** (cloudflared, frp, ngrok) bundled or auto-downloaded at runtime — not in `package.json` deps.

## Verification

- No new files in the live install prefix (`node_modules/<name>/package-lock.json` absent).
- No app state files modified (mtime unchanged on `~/.config/...`, `keys.json`, `approvedDevices.json`).
- Scratch dir contains only the copied package.json + generated lockfile + audit output.
- Summary delivered with: registry integrity ✓/✗, native deps list, postinstall behavior, network surface, vuln count by severity, config state snapshot.

---
References: `references/npm-audit-readonly.md` (exact scratch recipe + dependency red-flag table)