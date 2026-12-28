"""verify-ledger CLI (Phase 5, 🟢). Re-walks a project's audit chain and
reports the first broken link, if any. Wire into nightly CI as an integrity
check; a compliance dashboard can surface its exit code as a badge.

A hash chain cannot show that its newest records were deleted: what is left is
still a valid, shorter chain. To catch that, keep the head hash printed by an
earlier run somewhere the database owner cannot edit, and pass it back with
`--expect-head`. `--min-records` is the weaker, simpler version.

Entrypoint declared in pyproject.toml: `verify-ledger --project <name>`.
"""
from __future__ import annotations

import argparse
import sys

import psycopg

from ..db.dao import AuditDAO
from ..db.env import get_app_database_url, get_database_url
from ..ledger import AuditRecord, verify_chain


def _resolve_database_url(explicit: str | None) -> str:
    url = explicit or get_app_database_url() or get_database_url()
    if not url:
        print("No database URL available (checked --database-url, OBSV_APP_DATABASE_URL, DATABASE_URL).", file=sys.stderr)
        sys.exit(2)
    return url


def missing_history(
    records: list[AuditRecord], *, min_records: int = 0, expect_head: str | None = None
) -> str | None:
    """Describe records known to have existed that are gone, or return None."""
    if len(records) < min_records:
        return f"expected at least {min_records} records, found {len(records)}"
    if expect_head and all(r.chain_hash != expect_head for r in records):
        return f"previously recorded head {expect_head} is no longer in the chain"
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="verify-ledger", description="Verify an audit ledger's hash chain")
    parser.add_argument("--project", required=True, help="project name (obsv_audit.project column)")
    parser.add_argument("--database-url", default=None, help="override the DB connection (else env/.env)")
    parser.add_argument("--min-records", type=int, default=0, help="fail if the ledger holds fewer records")
    parser.add_argument("--expect-head", default=None, help="head hash from an earlier run; fail if it is gone")
    args = parser.parse_args(argv)

    dsn = _resolve_database_url(args.database_url)

    with psycopg.connect(dsn) as conn:
        records = AuditDAO.fetch_ordered(conn, args.project)

    missing = missing_history(records, min_records=args.min_records, expect_head=args.expect_head)
    if missing:
        print(f"project {args.project!r}: MISSING RECORDS -- {missing}")
        return 1

    if not records:
        print(f"project {args.project!r}: no audit records found")
        return 0

    result = verify_chain(records)
    if result.ok:
        print(f"project {args.project!r}: OK -- {result.checked} records verified, chain intact")
        print(f"head: {records[-1].chain_hash}")
        return 0

    print(
        f"project {args.project!r}: BROKEN CHAIN -- first broken record: "
        f"{result.first_broken_id!r} ({result.reason}); {result.checked} records checked before failure"
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
