"""Delete raw text older than 15 days. Run hourly (pg_cron on Supabase, or any scheduler).

Logs only the number of deletions; deletion_log holds ids and reasons, never content.
"""

import logging

from app.db.repo import get_repo

log = logging.getLogger("detector.purge")


def main() -> int:
    n = get_repo().purge_expired()
    log.info("purged expired texts", extra={"count": n})
    print(f"purged {n}")
    return n


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
