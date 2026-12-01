# Multi-tenant / multi-branch scoping in one migration

Decision table for turning a single-tenant schema into tenant-scoped without downtime.

## Columns to add

| Table | Column | Default | Notes |
|---|---|---|---|
| `branches` (new) | `branch_code` unique, `branch_name`, `city`, `address`, `phone`, `opened_at`, `is_active` | — | the tenant registry |
| `raw_transactions` | `branch_id bigint references branches(id) on delete restrict` | default branch id | staging facts |
| `journal_drafts` | `branch_id` | default branch id | derived rows inherit the tenant |
| `raw_bank_statements`, `daily_cash_counts` | `branch_id` | default branch id | optional tables, same treatment |

Add an index on `branch_id` for every table you filter by it, plus a composite `(branch_id, close_date, shift_type, cashier)`-style key wherever a natural key used to be globally unique.

## Unique keys

```sql
-- before: one invoice number could exist only once in the whole system
-- after:  once per branch
create unique index if not exists uq_raw_transactions_branch_external_id
  on raw_transactions (branch_id, external_id);
```

Match the app's `ON CONFLICT` clause to exactly this column list. If the app still says `ON CONFLICT (external_id)`, inserts fall back to the old behaviour or error with "no unique or exclusion constraint matching the ON CONFLICT specification".

## Backfill rule

Seed one default tenant (`PUSAT` / `Cabang Utama`) and point every pre-existing row at it. Never leave `branch_id` NULL once the app starts filtering by it — `WHERE branch_id = (SELECT ...)` silently drops NULL rows and the KPI numbers quietly under-report. Add `not null` after the backfill when the table is small enough.

## App plumbing checklist

- `list_<tenants>(active_only=False)` returns `[]` (not an exception) when the table is missing.
- `resolve_<tenant>_id(cur, code)` returns the default id when the table is missing, else `SELECT id ... WHERE code = %s`, fall back to default, and create the default row on demand.
- `ingest_*()` takes the tenant code from the payload (`branch.code`, `branch_code`, or legacy `branch` string) and writes it to the header row.
- List/detail/stats queries join the tenant table **only when it exists**; otherwise emit the literal default tenant name so the UI keeps rendering `PUSAT` instead of `None`.
- Export/report filenames and headers gain a tenant column at the same time, otherwise the Excel keeps mixing branches after the DB is split.
