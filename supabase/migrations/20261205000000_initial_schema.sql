-- Detector: initial schema (Phase 0).
-- Rules enforced here:
--   * RLS is enabled on every table.
--   * Clients may read their own rows; entitlement and result rows are written only by
--     the server (service role bypasses RLS).
--   * Raw text lives only in public.submission_texts and expires 15 days after submission.
--   * Training data holds derived features and labels only: no raw text, no user id.
--   * product_layer allows later layers (educational, professional, commercial)
--     without changing the core tables.

create extension if not exists pgcrypto;

create type public.product_layer as enum ('personal', 'educational', 'professional', 'commercial');
create type public.submission_source as enum ('paste', 'pdf', 'docx', 'txt');
create type public.job_status as enum ('queued', 'running', 'done', 'failed');
create type public.result_label as enum ('likely_human', 'inconclusive', 'likely_ai');
create type public.subscription_status as enum ('none', 'trial', 'active', 'expired', 'cancelled');
create type public.store as enum ('app_store', 'google_play', 'microsoft_store', 'mac_app_store');

-- Profiles -----------------------------------------------------------------------------
create table public.profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  locale text not null default 'ar' check (locale in ('ar', 'en')),
  training_opt_out boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- Entitlements (server-written only) ----------------------------------------------------
create table public.entitlements (
  user_id uuid primary key references auth.users (id) on delete cascade,
  trials_used smallint not null default 0 check (trials_used between 0 and 2),
  trial_started_at timestamptz,
  trial_ends_at timestamptz,
  subscription_status public.subscription_status not null default 'none',
  subscription_store public.store,
  subscription_expires_at timestamptz,
  updated_at timestamptz not null default now(),
  check (trial_ends_at is null or trial_started_at is not null)
);

create table public.store_purchases (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users (id) on delete cascade,
  store public.store not null,
  product_id text not null,
  transaction_id text not null,
  verified_at timestamptz,
  expires_at timestamptz,
  created_at timestamptz not null default now(),
  unique (store, transaction_id)
);

-- Submissions and results -----------------------------------------------------------------
create table public.submissions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users (id) on delete cascade,
  layer public.product_layer not null default 'personal',
  source public.submission_source not null,
  language text check (language in ('ar', 'en', 'mixed')),
  word_count integer not null check (word_count between 1 and 25000),
  status public.job_status not null default 'queued',
  created_at timestamptz not null default now(),
  raw_text_deleted_at timestamptz
);
create index submissions_user_created_idx on public.submissions (user_id, created_at desc);

-- Raw text only. Separate table so deletion never touches scores or history.
create table public.submission_texts (
  submission_id uuid primary key references public.submissions (id) on delete cascade,
  user_id uuid not null references auth.users (id) on delete cascade,
  raw_text text not null,
  created_at timestamptz not null default now(),
  expires_at timestamptz not null default (now() + interval '15 days'),
  check (expires_at <= created_at + interval '15 days')
);
create index submission_texts_expires_idx on public.submission_texts (expires_at);

create table public.results (
  submission_id uuid primary key references public.submissions (id) on delete cascade,
  user_id uuid not null references auth.users (id) on delete cascade,
  score numeric(5, 4) not null check (score between 0 and 1),
  label public.result_label not null,
  classifier_score numeric(5, 4) check (classifier_score between 0 and 1),
  statistics_score numeric(5, 4) check (statistics_score between 0 and 1),
  structure_score numeric(5, 4) check (structure_score between 0 and 1),
  weights jsonb not null,
  explanation jsonb not null,
  engine_version text not null,
  created_at timestamptz not null default now()
);

create table public.paragraph_scores (
  submission_id uuid not null references public.submissions (id) on delete cascade,
  user_id uuid not null references auth.users (id) on delete cascade,
  paragraph_index integer not null check (paragraph_index >= 0),
  score numeric(5, 4) not null check (score between 0 and 1),
  label public.result_label not null,
  primary key (submission_id, paragraph_index)
);

-- Audit log for raw-text deletions. Never contains content.
create table public.deletion_log (
  id bigint generated always as identity primary key,
  submission_id uuid not null,
  reason text not null check (reason in ('retention', 'user_request', 'account_deleted')),
  deleted_at timestamptz not null default now()
);

-- Anonymized training data: features and labels only. No user id, no raw text.
create table public.training_features (
  id uuid primary key default gen_random_uuid(),
  language text not null check (language in ('ar', 'en', 'mixed')),
  dialect text,
  features jsonb not null,
  label text,
  engine_version text not null,
  created_at timestamptz not null default now()
);

-- Row Level Security ------------------------------------------------------------------------
alter table public.profiles enable row level security;
alter table public.entitlements enable row level security;
alter table public.store_purchases enable row level security;
alter table public.submissions enable row level security;
alter table public.submission_texts enable row level security;
alter table public.results enable row level security;
alter table public.paragraph_scores enable row level security;
alter table public.deletion_log enable row level security;
alter table public.training_features enable row level security;

-- Profiles: users read and update their own row (locale, opt-out).
create policy profiles_select_own on public.profiles
  for select to authenticated using ((select auth.uid()) = id);
create policy profiles_update_own on public.profiles
  for update to authenticated using ((select auth.uid()) = id) with check ((select auth.uid()) = id);

-- Read-only for the owner. Writes happen only through the server (service role).
create policy entitlements_select_own on public.entitlements
  for select to authenticated using ((select auth.uid()) = user_id);
create policy store_purchases_select_own on public.store_purchases
  for select to authenticated using ((select auth.uid()) = user_id);
create policy submissions_select_own on public.submissions
  for select to authenticated using ((select auth.uid()) = user_id);
create policy submission_texts_select_own on public.submission_texts
  for select to authenticated using ((select auth.uid()) = user_id);
create policy results_select_own on public.results
  for select to authenticated using ((select auth.uid()) = user_id);
create policy paragraph_scores_select_own on public.paragraph_scores
  for select to authenticated using ((select auth.uid()) = user_id);
-- deletion_log and training_features: no client policies (server only).

-- Column-level guard: only these profile columns are client-editable.
revoke update on public.profiles from authenticated;
grant update (locale, training_opt_out) on public.profiles to authenticated;

-- New user bootstrap: profile + empty entitlement row.
create function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.profiles (id) values (new.id);
  insert into public.entitlements (user_id) values (new.id);
  return new;
end;
$$;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- Retention purge. Called by the scheduled job (Phase 2). Logs ids only, never content.
create function public.purge_expired_texts() returns integer
language plpgsql security definer set search_path = '' as $$
declare
  purged integer;
begin
  with gone as (
    delete from public.submission_texts where expires_at <= now() returning submission_id
  ), logged as (
    insert into public.deletion_log (submission_id, reason)
    select submission_id, 'retention' from gone returning submission_id
  )
  update public.submissions s set raw_text_deleted_at = now()
  from logged where s.id = logged.submission_id;
  get diagnostics purged = row_count;
  return purged;
end;
$$;
revoke all on function public.purge_expired_texts() from public, anon, authenticated;
