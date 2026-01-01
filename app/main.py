import asyncio
import time
from dotenv import load_dotenv
load_dotenv()

from app.graph.builder import build_graph
from app.db.utils import read_query
from app.db.session import get_conn,get_db
from fastapi import Depends, FastAPI
from app.routes.chat import chat_router
from fastapi.middleware.cors import CORSMiddleware
async def test_db():
    conn = await get_conn()
    rows = await read_query(conn, "SELECT * FROM users")
    print("Users:", rows)
    await conn.close()
    return rows

        
#asyncio.run(test_db())

app = FastAPI()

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