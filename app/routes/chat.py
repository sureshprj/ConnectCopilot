
from typing import Any, Dict, Optional, AsyncGenerator
import uuid
import hashlib, json
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status, Body
from langchain.messages import HumanMessage
from app.graph.builder import build_graph
from app.db.session import get_db
from langsmith import traceable
from dotenv import load_dotenv
import asyncio, json, time, uuid
from fastapi.responses import StreamingResponse

from app.graph.utils import invoke_chat_graph, derived_chat_id, astream_chat_graph_openai_sse
load_dotenv()

chat_router = APIRouter(tags=["chat"])

@chat_router.get("/chats/")
async def get_chats(user_id: Optional[int] = Query(None, description="ID of the user")):
    """
    Retrieve a list of chats for a given user.
    """
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="user_id query parameter is required",
        )
    
    return {"user_id": user_id, "chats": []}

@chat_router.post("/chats/")
async def create_chat(user_id: int):
    """
    Create a new chat for a given user.
    """
    # Placeholder for actual chat creation logic
    return {"user_id": user_id, "chat_id": 1}

@chat_router.delete("/chats/{chat_id}/")
async def delete_chat(chat_id: int):
    """
    Delete a chat by its ID.
    """
    # Placeholder for actual chat deletion logic
    return {"chat_id": chat_id, "status": "deleted"}

@chat_router.get("/chats/{chat_id}/messages/")
async def get_chat_messages(chat_id: int):
    """
    Retrieve messages for a specific chat.
    """
    # Placeholder for actual message retrieval logic
    
    return {"chat_id": chat_id, "messages": []}

@chat_router.post("/chats/{chat_id}/messages/")
async def send_chat_message(chat_id: int, message: str, conn=Depends(get_db)):
    """
    Send a message in a specific chat.
    """
    response = await invoke_chat_graph(message, chat_id, conn)
    return {"chat_id": chat_id, "response": response}


#### chat completions endpoint ####

@chat_router.post("/chat/completions")
async def chat_completions(
    request: Request,
    payload: Dict[str, Any] = Body(...),
    conn=Depends(get_db),
):
    chat_id = derived_chat_id(payload)
    user_text = payload.get("messages")[-1]["content"]
    print("recieved a message")
    if payload.get("stream") is True:
        return StreamingResponse(
            astream_chat_graph_openai_sse(user_text, chat_id, payload, conn, request),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
        )
    else:
        assistant_text = await invoke_chat_graph(user_text, chat_id, conn)
        return {
            "id": f"chatcmpl-{uuid.uuid4().hex}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": payload.get("model"),
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": assistant_text},
                    "finish_reason": "stop",
                }
            ],
            # usage is optional; Open WebUI can work without it
        }