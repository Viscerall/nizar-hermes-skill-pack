# DBeaver / Eclipse SWT recipes (Windows)

Applies to DBeaver, Eclipse, Spring Tool Suite: SWT/Eclipse RCP apps where
synthetic input is unreliable but the file system is fully controllable.

## Layout on Windows

| Thing | Path |
|---|---|
| Executable | `%LOCALAPPDATA%\DBeaver\dbeaver.exe` |
| Workspace | `%APPDATA%\DBeaverData\workspace6` |
| SQL scripts (shown in Files view) | `<workspace>\General\Scripts` |
| Connections | `<workspace>\General\.dbeaver\data-sources.json` |
| Global prefs | `<workspace>\.metadata\.plugins\org.eclipse.core.runtime\.settings\org.jkiss.dbeaver.core.prefs` |

## Restart cycle (kill → clean locks → relaunch with files)

```bash
powershell -NoProfile -Command "Get-Process dbeaver -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Sleep -Seconds 4"

cd "$APPDATA/DBeaverData/workspace6/.metadata" && rm -f .lock dbeaver-instance.properties.lock

cmd /c start "" "C:\Users\<user>\AppData\Local\DBeaver\dbeaver.exe" \
  "C:\Users\<user>\AppData\Roaming\DBeaverData\workspace6\General\Scripts\A.sql" \
  "C:\Users\<user>\AppData\Roaming\DBeaverData\workspace6\General\Scripts\B.sql"
```

Verify it actually opened the files — the window title carries the active
editor: `DBeaver 26.2.1 - <IPB Basis Data (postgres)> A.sql`. A title with
`<none>` means the tab is open but unbound; assign the connection with the
editor toolbar dropdown (`SplitButton 'Active datasource (Ctrl+9)'`) or drag
the datasource from the **Database Navigator** view onto the editor.

Passing native paths to `start` needs forward-slash or doubled-backslash
native paths (`C:/Users/...`), not MSYS `/c/Users/...`.

## Connection + autocommit config (edit while the app is closed)

`data-sources.json` → `connections.<id>`: set
`configuration.user`, `configuration.auth-model: "native"`, and `name`.
The connection id key is generated; do not invent one, edit the existing entry.

For a transaction lab, autocommit must be OFF globally:

```ini
# org.jkiss.dbeaver.core.prefs
resource.datasource.auto.commit=false
```

Confirm in the UI from the toolbar label rather than assuming the prefs
landed — the split button reads `Switch to manual commit` when commit is
currently automatic, and the commit/rollback buttons plus transaction log
appear once manual mode is active.

## Two-session transaction lab

Assignments that ask for "Sesi A / Sesi B" need two *independent* editor
tabs, because a transaction must stay open in one while the other reads it.

1. Write two script files into `General/Scripts` — one per session — with
   the statements and `-- >>> [SS #n]` markers where evidence is captured.
2. Set `search_path` as the first statement of each file so the lab schema is
   active regardless of the connection default.
3. Relaunch DBeaver with both files as CLI args (above).
4. Verify each tab resolves `SELECT * FROM <seeded_table>;` and returns the
   seed rows before beginning the experiment — this is the only proof the
   tab points at the intended database and schema.
5. Run one statement at a time (`Ctrl+Enter` per statement) so a `BEGIN` can
   stay open while the other session is used.

Never let a script auto-commit mid-experiment: statements between `BEGIN` and
`COMMIT` must be executed individually, in the order the assignment describes,
with the other session's read in between.

## Things that do not work

- `Ctrl+O` — does nothing useful; behaviour depends on the focused view.
- `Ctrl+Shift+N` — opens the *New Connection* wizard, not an editor. A wizard
  left open swallows every later keystroke.
- Clicking a tree row's text or disclosure triangle to expand `Scripts` —
  reports `effect:"unverifiable"` and leaves the tree unchanged even with
  `delivery_mode="foreground"`.
- Trusting a vision-model description of tab labels — see the SKILL.md rule.
