"""SQLite connection helpers."""

import sqlite3
from pathlib import Path
from .init_db import DATABASE_PATH


def get_read_only_connection(path: str | Path | None = None) -> sqlite3.Connection:
    db_path = Path(path or DATABASE_PATH).expanduser().resolve()
    uri = db_path.as_uri() + "?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    connection.row_factory = sqlite3.Row
    return connection
