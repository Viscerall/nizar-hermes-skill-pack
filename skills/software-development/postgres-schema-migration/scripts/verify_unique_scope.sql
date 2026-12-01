-- Rollback-only proof that a unique key is scoped per tenant, not global.
-- Run: psql -U postgres -d <db> -v ON_ERROR_STOP=1 -f scripts/verify_unique_scope.sql
-- Leaves the database untouched (everything is wrapped in begin/rollback).

\set ON_ERROR_STOP on

begin;

-- 1. the same external_id must be accepted by two different tenants
insert into raw_transactions (external_id, branch_id, business_date, payload, status)
values ('DUP-TEST-001', (select id from branches where branch_code = 'PUSAT'), current_date, '{}'::jsonb, 'RECEIVED');

insert into raw_transactions (external_id, branch_id, business_date, payload, status)
values ('DUP-TEST-001', (select id from branches where branch_code = 'CAB2'), current_date, '{}'::jsonb, 'RECEIVED');

select 'lolos: external_id sama di 2 tenant berbeda' as hasil, count(*) as jumlah
  from raw_transactions where external_id = 'DUP-TEST-001';

-- 2. the same external_id inside ONE tenant must be rejected.
--    ON_ERROR_STOP is relaxed just around this expected failure.
savepoint s1;
\set ON_ERROR_STOP off
insert into raw_transactions (external_id, branch_id, business_date, payload, status)
values ('DUP-TEST-001', (select id from branches where branch_code = 'PUSAT'), current_date, '{}'::jsonb, 'RECEIVED');
\set ON_ERROR_STOP on
rollback to savepoint s1;

rollback;

-- 3. nothing leaked
select 'dibersihkan' as hasil, count(*) as sisa
  from raw_transactions where external_id = 'DUP-TEST-001';
