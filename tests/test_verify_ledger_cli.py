"""Phase 5 — verify_ledger.py CLI offline tests (arg parsing, URL
resolution). Live chain-verification behavior is proven against real Neon
in tests/integration/test_neon_ledger.py."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from obsvagent.cli.verify_ledger import _resolve_database_url, missing_history


def test_explicit_url_wins():
    assert _resolve_database_url("postgresql://explicit/db") == "postgresql://explicit/db"


def test_no_url_anywhere_exits_with_code_2(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("OBSV_APP_DATABASE_URL", raising=False)
    monkeypatch.setattr("obsvagent.cli.verify_ledger.get_app_database_url", lambda: None)
    monkeypatch.setattr("obsvagent.cli.verify_ledger.get_database_url", lambda: None)
    with pytest.raises(SystemExit) as exc_info:
        _resolve_database_url(None)
    assert exc_info.value.code == 2


def test_missing_history_catches_records_deleted_from_the_end():
    """The remaining chain is still valid, so verify_chain cannot see this."""
    chain = [SimpleNamespace(chain_hash=h) for h in ("a", "b", "c")]
    assert missing_history(chain, min_records=3, expect_head="c") is None
    assert missing_history([*chain, SimpleNamespace(chain_hash="d")], expect_head="c") is None  # grew since
    assert "no longer in the chain" in missing_history(chain[:2], expect_head="c")
    assert "at least 3" in missing_history(chain[:2], min_records=3)
    assert missing_history([]) is None
