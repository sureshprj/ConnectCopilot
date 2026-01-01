# db_session.py
import os
import psycopg
from psycopg import AsyncConnection

DB_URL = os.getenv("DATABASE_URL")

if not DB_URL:
    raise RuntimeError("DATABASE_URL environment variable is not set")

def get_conn() -> AsyncConnection:
    """Return a fresh PostgreSQL connection."""
    return psycopg.AsyncConnection.connect(DB_URL)


async def get_db():
    async with await get_conn() as conn:
        yield conn