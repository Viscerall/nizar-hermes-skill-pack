# Supabase / Postgres connection strings

## Forms

| Form | Shape | When |
|---|---|---|
| Session pooler | `postgresql://postgres.<ref>:<pw>@aws-1-<region>.pooler.supabase.com:5432/postgres` | IPv4-only networks, Render/Railway, anything long-lived. **Default choice.** |
| Transaction pooler | same host, port `6543` | serverless, many short-lived connections; no prepared statements / session state |
| Direct | `postgresql://postgres:<pw>@db.<ref>.supabase.co:5432/postgres` | IPv6-reachable networks only; fails silently elsewhere |

Append `?sslmode=require` — without it the pooler connection is refused or hangs. The dashboard's `[YOUR-PASSWORD]` placeholder is replaced **including** the brackets; percent-encode `@ : / ? # %` inside the password (or reset to an alphanumeric password, which is faster than debugging encoding).

The ref is the subdomain of the project URL (`https://<ref>.supabase.co`): 20 lowercase chars. Anything else is a typo.

## Error → cause

| Error | Cause | Fix |
|---|---|---|
| `(ENOTFOUND) tenant/user postgres.<ref> not found` | ref does not exist, or the pooler region is wrong | `nslookup <ref>.supabase.co`; NXDOMAIN means typo (screenshots swap `q`/`g`, `o`/`0`, `l`/`1`). Then probe `aws-0-<region>` and `aws-1-<region>`. |
| `(ENOIDENTIFIER) no tenant identifier provided` | username given as bare `postgres` | use `postgres.<ref>` |
| `password authentication failed for user "postgres.<ref>"` | ref is right, password is wrong | reset in Settings → Database |
| `no password supplied` (local psql) | DSN host is `127.0.0.1` while `pgpass.conf` only matches literal `localhost` | keep `localhost` in local DSNs |

## Probe order

1. `nslookup <ref>.supabase.co` — proves the project exists before blaming credentials.
2. `psql "<uri>?sslmode=require" -Atc "select current_user, current_database()"`.
3. `select count(*) from information_schema.tables where table_schema='public' and table_type='BASE TABLE'` — zero rows means the import has not run, not that the connection failed.
