# db_utils.py
from psycopg import AsyncConnection


async def insert_query(conn: AsyncConnection, sql: str):
    """
    Run INSERT and return the inserted ID.
    The SQL **must** include a `RETURNING id` clause.
    """
    try:
        async with conn.cursor() as cur:
            await cur.execute(sql)
        await conn.commit()
        return ""  # Placeholder for returning the inserted ID
    except Exception as e:
        await conn.rollback()
        raise RuntimeError(f"Insert query failed: {e}")


async def read_query(conn: AsyncConnection, sql: str):
    """Run SELECT queries and return rows."""
    try:
        async with conn.cursor() as cur:
            await cur.execute(sql)
            rows = await cur.fetchall()
        return rows
    except Exception as e:
        try:
            await conn.rollback()
        except Exception:
            pass  # connection may already be closed
        
        raise RuntimeError(f"Read query failed: {e}")


async def delete_query(conn: AsyncConnection, sql: str):
    """Run DELETE queries with proper commit/rollback."""
    try:
        async with conn.cursor() as cur:
            await cur.execute(sql)
        await conn.commit()
    except Exception as e:
        await conn.rollback()
        raise RuntimeError(f"Delete query failed: {e}")


async def update_query(conn: AsyncConnection, sql: str):
    """Run UPDATE queries with proper commit/rollback."""
    try:
        async with conn.cursor() as cur:
            await cur.execute(sql)
        await conn.commit()
        return ""  # Placeholder for returning updated rows count
    except Exception as e:
        await conn.rollback()
        raise RuntimeError(f"Update query failed: {e}")
