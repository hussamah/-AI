-- RLS and retention checks. Run after migrations; any failed assertion aborts with an error.
\set ON_ERROR_STOP on
grant select, insert, update, delete on all tables in schema public to authenticated, service_role;
revoke update on public.profiles from authenticated;
grant update (locale, training_opt_out) on public.profiles to authenticated;

insert into auth.users (id) values
  ('11111111-1111-1111-1111-111111111111'), ('22222222-2222-2222-2222-222222222222');

do $$
declare n int;
begin
  -- Every public table has RLS enabled.
  select count(*) into n from pg_tables where schemaname = 'public' and not rowsecurity;
  if n > 0 then raise exception 'tables without RLS: %', n; end if;
  -- Trigger created profile and entitlement rows.
  select count(*) into n from public.entitlements;
  if n <> 2 then raise exception 'expected 2 entitlement rows, got %', n; end if;
end $$;

-- Seed one submission per user plus an expired text for user 1.
insert into public.submissions (id, user_id, source, word_count) values
  ('aaaaaaaa-0000-0000-0000-000000000001', '11111111-1111-1111-1111-111111111111', 'paste', 10),
  ('aaaaaaaa-0000-0000-0000-000000000002', '22222222-2222-2222-2222-222222222222', 'paste', 10);
insert into public.submission_texts (submission_id, user_id, raw_text, created_at, expires_at) values
  ('aaaaaaaa-0000-0000-0000-000000000001', '11111111-1111-1111-1111-111111111111', 'old text',
   now() - interval '16 days', now() - interval '1 day'),
  ('aaaaaaaa-0000-0000-0000-000000000002', '22222222-2222-2222-2222-222222222222', 'new text',
   now(), now() + interval '15 days');

-- Retention longer than 15 days is rejected.
do $$ begin
  insert into public.submission_texts (submission_id, user_id, raw_text, expires_at)
  values ('aaaaaaaa-0000-0000-0000-000000000002', '22222222-2222-2222-2222-222222222222', 'x',
          now() + interval '30 days');
  raise exception 'retention check did not fire';
exception when check_violation or unique_violation then null;
end $$;

-- As user 1: sees only own rows, cannot change entitlements.
set role authenticated;
select set_config('request.jwt.claim.sub', '11111111-1111-1111-1111-111111111111', false);
do $$
declare n int;
begin
  select count(*) into n from public.submissions;
  if n <> 1 then raise exception 'user sees % submissions, expected 1', n; end if;
  select count(*) into n from public.entitlements;
  if n <> 1 then raise exception 'user sees % entitlements, expected 1', n; end if;
  update public.entitlements set trials_used = 0, subscription_status = 'active';
  get diagnostics n = row_count;
  if n <> 0 then raise exception 'client updated entitlements'; end if;
  select count(*) into n from public.training_features;
  if n <> 0 then raise exception 'client can read training data'; end if;
end $$;
do $$ begin
  update public.profiles set id = id;  -- id is not a client-editable column
  raise exception 'client updated a protected profile column';
exception when insufficient_privilege then null;
end $$;
update public.profiles set training_opt_out = true;  -- allowed
reset role;

-- Purge removes only expired text and logs it without content.
do $$
declare n int;
begin
  n := public.purge_expired_texts();
  if n <> 1 then raise exception 'purged %, expected 1', n; end if;
  select count(*) into n from public.submission_texts;
  if n <> 1 then raise exception 'remaining texts %, expected 1', n; end if;
  select count(*) into n from public.deletion_log where reason = 'retention';
  if n <> 1 then raise exception 'deletion log rows %, expected 1', n; end if;
  select count(*) into n from information_schema.columns
    where table_schema = 'public' and table_name = 'deletion_log' and column_name ilike '%text%';
  if n <> 0 then raise exception 'deletion_log has a text column'; end if;
end $$;
\echo 'RLS and retention tests passed'
