import asyncio
import time
from dotenv import load_dotenv
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool, AsyncConnectionPool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
import os

from app.graph.builder import build_graph
from app.graph.check_pointer import check_pointer_setup
load_dotenv()

from app.db.utils import read_query
from app.db.session import get_conn,get_db
from fastapi import Depends, FastAPI
from app.routes.chat import chat_router
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

async def test_db():
    conn = await get_conn()
    rows = await read_query(conn, "SELECT * FROM users")
    print("Users:", rows)
    await conn.close()
    return rows

        
#asyncio.run(test_db())


DB_URI = os.getenv("DATABASE_URL")
pool: AsyncConnectionPool

@asynccontextmanager
async def lifespan(app: FastAPI):
    global pool
    global DB_URI
    
    pool = AsyncConnectionPool(
        DB_URI,
        max_size=10,
        max_idle=300.0,
        kwargs={"autocommit": True, "row_factory": dict_row},
    )
    await pool.open()

    check_pointer = await check_pointer_setup(pool=pool)
    app.state.chat_graph = build_graph(check_pointer)
    print("App graph done")
    yield

    await pool.close()

app = FastAPI(lifespan=lifespan)

app.add_middleware( 
    CORSMiddleware,
    allow_origins=["*"],  # tighten later (recommended)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router, prefix="/v1")

@app.get("/")
async def root():
    return {"message": "Welcome to the Chat API"}

@app.get("/test-db")
async def test_db_connection(conn=Depends(get_db)):
    rows = await read_query(conn, "SELECT * FROM users")
    await test_db()
    return {"users": rows}

@app.get("/v1/models")
def list_models():
    return {
        "object": "list",
        "data": [
            {
                "id": "connectcopilot",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "your-org",
            }
        ],
    }