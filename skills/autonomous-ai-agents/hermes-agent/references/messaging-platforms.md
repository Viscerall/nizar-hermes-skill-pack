# Messaging Platform Gateway Management

Quick-reference for configuring and managing Hermes messaging gateway across platforms.

## Telegram Multi-User Setup

### Add Users via Allowlist

Edit `$HERMES_HOME/.env`:
```bash
TELEGRAM_ALLOWED_USERS=123456789,987654321,555555555
```
- Comma-separated numeric Telegram user IDs
- Find user ID: message `@userinfobot` on Telegram
- **Requires gateway restart** to take effect

### DM Pairing (No Restart Needed)

1. User DMs bot → receives pairing code (e.g., `XKGH5N7P`)
2. User sends code to admin
3. Admin approves:
   ```bash
   hermes pairing approve telegram XKGH5N7P
   ```
4. User immediately gains access

Manage paired users:
```bash
hermes pairing list          # see pending/approved
hermes pairing revoke telegram 987654321
hermes pairing clear-pending
```

### Gateway Restart Rules

- **Config changes in `.env` require gateway restart** — no hot-reload
- **Cannot restart from inside a gateway session** — SIGTERM propagates to child processes
- Run restart from separate shell:
  ```bash
  hermes gateway restart
  # or
  hermes gateway stop && hermes gateway start
  ```

### Key Paths

| Platform | Config Location |
|---|---|
| All | `$HERMES_HOME/.env` |
| Profile-specific | `$HERMES_HOME/profiles/<name>/.env` |

On Windows, `$HERMES_HOME` = `C:\Users\<user>\AppData\Local\hermes` (not `~/.hermes`)

## Common Platform Variables

| Variable | Purpose |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Bot token from @BotFather |
| `TELEGRAM_ALLOWED_USERS` | Comma-separated user IDs |
| `TELEGRAM_HOME_CHANNEL` | Default chat for cron delivery |
| `TELEGRAM_HOME_CHANNEL_NAME` | Display name for home channel |
| `DISCORD_BOT_TOKEN` | Discord bot token |
| `DISCORD_ALLOWED_USERS` | Comma-separated Discord user IDs |
| `SLACK_BOT_TOKEN` | Slack bot token (xoxb-) |
| `SLACK_APP_TOKEN` | Slack app token (xapp-) for Socket Mode |
| `WHATSAPP_ENABLED` | Enable WhatsApp (Baileys bridge) |
| `GATEWAY_ALLOW_ALL_USERS` | Set `true` to disable allowlist (DANGEROUS with terminal access) |

## Security

- **Never set `GATEWAY_ALLOW_ALL_USERS=true`** on a bot with terminal access
- Pairing codes expire after 1 hour, use cryptographic randomness
- Rate limiting: 1 request/user/10min, max 3 pending codes/platform
- After 5 failed approvals → 1-hour lockout
- Pairing data stored with `chmod 0600`

## Verification

```bash
hermes gateway status    # check if running
hermes pairing list      # list paired users
```
