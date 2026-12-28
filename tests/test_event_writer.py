"""db/writer.py offline tests: what happens to a batch whose write fails."""
from __future__ import annotations

import asyncio

import psycopg
import pytest

from obsvagent.db.writer import PostgresEventWriter


def _failing_writer(exc: Exception, **kwargs) -> PostgresEventWriter:
    writer = PostgresEventWriter("postgresql://unused", **kwargs)

    def fail(today: str, rows: list[tuple]) -> None:
        raise exc

    writer._write_sync = fail  # type: ignore[method-assign]
    return writer


def test_unreachable_database_keeps_the_batch_in_order():
    writer = _failing_writer(psycopg.OperationalError("down"))
    for i in range(3):
        writer.emit({"seq": i})
    with pytest.raises(psycopg.OperationalError):
        asyncio.run(writer.drain())
    assert [e["seq"] for e in writer._buffer] == [0, 1, 2]
    assert writer.dropped_count == 0


def test_rejected_batch_is_dropped_and_counted():
    writer = _failing_writer(psycopg.DataError("bad value"))
    writer.emit({"seq": 0})
    with pytest.raises(psycopg.DataError):
        asyncio.run(writer.drain())
    assert writer.depth == 0
    assert writer.dropped_count == 1


def test_requeue_drops_the_oldest_when_the_buffer_has_refilled():
    writer = PostgresEventWriter("postgresql://unused", maxlen=3)
    writer.emit({"seq": 3})
    writer._requeue([{"seq": 0}, {"seq": 1}, {"seq": 2}])
    assert [e["seq"] for e in writer._buffer] == [1, 2, 3]
    assert writer.dropped_count == 1
