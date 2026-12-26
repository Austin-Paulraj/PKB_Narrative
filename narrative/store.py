"""v1 SQLite store is retired. Importing this module must not create a database."""

from __future__ import annotations


class Store:
    def __init__(self, *args, **kwargs):
        raise RuntimeError("sqlite_store_retired")
