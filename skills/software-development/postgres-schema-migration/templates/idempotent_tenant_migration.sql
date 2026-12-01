-- Idempotent tenant/branch scoping migration. Safe to run repeatedly.
-- Replace `branches` / `branch_id` with your tenant names; keep the ORDER.

create table if not exists branches (
  id bigserial primary key,
  branch_code text unique not null check (char_length(branch_code) <= 20),
  branch_name text not null check (char_length(branch_name) <= 100),
  city text,
  address text,
  phone text,
  opened_at date,
  is_active boolean not null default true,
  created_at timestamptz not null default now()
);

alter table branches enable row level security;   -- Supabase: keeps the table off public PostgREST

insert into branches (branch_code, branch_name, city)
values ('PUSAT', 'Cabang Utama', 'Bogor'),
       ('CAB2',  'Cabang 2',      'Jakarta')
on conflict (branch_code) do nothing;

-- add columns with a literal default first (subqueries are illegal in DEFAULT)
-- then set the real default inside a DO block, then backfill, then constrain.
do $$
declare
  default_id bigint;
begin
  select id into default_id from branches where branch_code = 'PUSAT';

  -- 1. add column (no default yet)
  if not exists (select 1 from information_schema.columns
                 where table_name = 'raw_transactions' and column_name = 'branch_id') then
    alter table raw_transactions add column branch_id bigint references branches(id) on delete restrict;
  end if;

  -- 2. backfill every legacy row to the default tenant
  execute format('update raw_transactions set branch_id = %s where branch_id is null', default_id);

  -- 3. default for future inserts
  execute format('alter table raw_transactions alter column branch_id set default %s', default_id);

  -- 4. swap the unique key: global -> per tenant
  execute 'alter table raw_transactions drop constraint if exists raw_transactions_external_id_key';
end $$;

create unique index if not exists uq_raw_transactions_branch_external_id
  on raw_transactions (branch_id, external_id);

create index if not exists idx_raw_transactions_branch_id on raw_transactions (branch_id);

-- same treatment for every other table that carries rows per tenant:
-- journal_drafts, raw_bank_statements, daily_cash_counts

-- verification: every row must have a tenant, and no tenant may be missing
select branch_code, branch_name, is_active from branches order by branch_code;
select count(*) filter (where branch_id is null) as tanpa_cabang from raw_transactions;
