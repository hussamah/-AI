-- Security/perf hardening from Supabase advisors (applied to the live project).
-- handle_new_user is a trigger function only; it must not be callable via /rest/v1/rpc.
revoke execute on function public.handle_new_user() from public, anon, authenticated;

-- Cover user_id foreign keys (RLS filters on user_id).
create index if not exists paragraph_scores_user_idx on public.paragraph_scores (user_id);
create index if not exists results_user_idx on public.results (user_id);
create index if not exists store_purchases_user_idx on public.store_purchases (user_id);
create index if not exists submission_texts_user_idx on public.submission_texts (user_id);
