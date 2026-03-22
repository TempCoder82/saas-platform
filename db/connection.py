import sqlite3
import threading
from contextlib import contextmanager
from typing import Generator

from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)

_local = threading.local()


def get_connection() -> sqlite3.Connection:
    if not hasattr(_local, "conn") or _local.conn is None:
        _local.conn = _open_connection()
    return _local.conn


def _open_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(
        settings.database_url,
        check_same_thread=False,
        isolation_level=None,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    logger.debug("Opened new database connection to %s", settings.database_url)
    return conn


@contextmanager
def db_transaction() -> Generator[sqlite3.Connection, None, None]:
    conn = get_connection()
    conn.execute("BEGIN")
    try:
        yield conn
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise


def close_connection() -> None:
    if hasattr(_local, "conn") and _local.conn is not None:
        _local.conn.close()
        _local.conn = None
        logger.debug("Closed database connection")
