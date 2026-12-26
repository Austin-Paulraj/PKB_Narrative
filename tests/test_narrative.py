"""v1 SQLite narrative tests are retired. See tests/test_v2.py."""

from narrative.store import Store


def test_sqlite_store_retired():
    try:
        Store("unused")
    except RuntimeError as exc:
        assert "retired" in str(exc)
    else:
        raise AssertionError("sqlite store should be retired")
