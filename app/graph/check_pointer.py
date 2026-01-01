from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool, AsyncConnectionPool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
import os
from dotenv import load_dotenv

load_dotenv()
DB_URI = os.getenv("DATABASE_URL")

_pool = AsyncConnectionPool(
    DB_URI,
    max_size=10,
    max_idle=300.0,
    kwargs={"autocommit": True, "row_factory": dict_row},
)
_checkpointer = AsyncPostgresSaver(_pool)

async def check_pointer_setup():
    await _checkpointer.setup()

def get_memory_pointer():
    return _checkpointer