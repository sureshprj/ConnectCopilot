from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool, AsyncConnectionPool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
import os
from dotenv import load_dotenv

load_dotenv()

async def check_pointer_setup(pool: AsyncConnectionPool) -> AsyncPostgresSaver:
    """
    Initialize the Postgres-backed LangGraph checkpointer.
    Must be called AFTER the async connection pool is opened.
    """

    if pool is None:
        raise RuntimeError("Postgres pool is not initialized")
    
    # Create saver (does NOT open connections itself)
    checkpointer = AsyncPostgresSaver(pool)

    # Ensure required tables exist
    await checkpointer.setup()
    return checkpointer

