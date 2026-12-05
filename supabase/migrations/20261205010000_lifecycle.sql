-- Phase 2: data lifecycle helpers and scheduled purge.

-- Deletes one submission's raw text (or all of a user's texts) and logs it without content.
create function public.delete_submission_texts(p_user uuid, p_submission uuid, p_reason text)
returns integer
language plpgsql security definer set search_path = '' as $$
declare
  n integer;
begin
  with gone as (
    delete from public.submission_texts
    where user_id = p_user and (p_submission is null or submission_id = p_submission)
    returning submission_id
  ), logged as (
    insert into public.deletion_log (submission_id, reason)
    select submission_id, p_reason from gone returning submission_id
  )
  update public.submissions s set raw_text_deleted_at = now()
  from logged where s.id = logged.submission_id;
  get diagnostics n = row_count;
  return n;
end;
$$;
revoke all on function public.delete_submission_texts(uuid, uuid, text) from public, anon, authenticated;

-- Schedule the 15-day purge hourly when pg_cron is available (it is on Supabase).
do $$
begin
  if exists (select 1 from pg_available_extensions where name = 'pg_cron') then
    create extension if not exists pg_cron;
    perform cron.schedule('purge-expired-texts', '17 * * * *', 'select public.purge_expired_texts()');
  end if;
end $$;
