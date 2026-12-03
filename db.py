"""Database access layer: raw SQL through psycopg 3 (no ORM)."""
import os

import psycopg
from flask import g
from psycopg.rows import dict_row


def get_db():
    """Open one connection per request and reuse it inside that request."""
    if "db" not in g:
        g.db = psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)
    return g.db


def close_db(exc=None):
    """Close the connection at the end of the request (uncommitted work is rolled back)."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query(sql, params=None):
    """Run a SELECT (or any statement with RETURNING) and return a list of dict rows."""
    with get_db().cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall() if cur.description else []


def execute(sql, params=None):
    """Run INSERT / UPDATE / DELETE and commit. Rolls back and re-raises on error."""
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall() if cur.description else []
        conn.commit()
        return rows
    except Exception:
        conn.rollback()
        raise
