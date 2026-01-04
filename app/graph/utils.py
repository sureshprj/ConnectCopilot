

from importlib import metadata
import asyncio, json, time, uuid
from langsmith import traceable
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status, Body
from typing import Any, Dict, Optional, AsyncGenerator
from fastapi.responses import StreamingResponse
from langchain.messages import HumanMessage
from app.graph.builder import build_graph
import hashlib, json
from app.graph.schema import initial_state
from langgraph.types import Command
from langchain_core.messages import AIMessage, AIMessageChunk

## As of now, context is hardcoded. In future, we can derive it from user info.
def get_context(con, chat_id) -> dict:
    return {
        "tenant_id": 10001,
        "role": "admin", # possible values: admin, access, remote, guest
        "db": con,
        "thread_id": chat_id
    }
    
## as of now, chat_id is derived from hash of first message.
def derived_chat_id(payload: dict) -> str:
    messages = payload.get("messages", [])
    if not messages:
        raise ValueError("payload.messages is empty")

    key = json.dumps(messages[0], sort_keys=True).encode("utf-8")
    return hashlib.sha256(key).hexdigest()[:16]

def _sse(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

def create_stream_msg(model, stream_obj, finish=None):
    created = int(time.time())
    cmpl_id = f"chatcmpl-{uuid.uuid4().hex}"
    
    return {
        "id": cmpl_id,
        "object": "chat.completion.chunk",
        "created": created,
        "model": model,
        "choices": [
            {
                "index": 0, 
                "delta": stream_obj, 
                "finish_reason": finish
            }
        ],
    }

def get_interrupt_msg(interrupt_msg):
    # interrupt_msg can be (Interrupt(...),) or [Interrupt(...)] or a single Interrupt
    if isinstance(interrupt_msg, (tuple, list)):
        intr = interrupt_msg[0]
    else:
        intr = interrupt_msg

    payload = intr.value if isinstance(intr.value, dict) else {"value": intr.value}
    question = payload.get("question") or str(payload)
    return question

@traceable
async def inovke_chat_streamer(chat_graph, graph_state, config, context, model):
    FINAL_NODES = {"summarize"}

    async for mode, chunk in chat_graph.astream(
        graph_state,
        config=config,
        context=context,
        stream_mode=["updates", "messages"],
    ):
        if mode == "updates":
            # Handle interrupts cleanly
            if "__interrupt__" in chunk:
                print("inside if of interrupt")
                print(chunk["__interrupt__"])
                inter_msg = get_interrupt_msg(chunk["__interrupt__"])
                yield _sse(create_stream_msg(model, {"content": inter_msg}))
                
        elif mode == "messages":
            msg_chunk, meta = chunk
            node_name = meta.get("langgraph_node")
        
            # Ignore everything except final answer node
            if node_name not in FINAL_NODES:
                continue
            
            if isinstance(msg_chunk, AIMessageChunk):
                # streaming token
                token = getattr(msg_chunk, "content", None)
                if not token:
                    continue
                stream_obj = create_stream_msg(model, {"content": token})
                yield _sse(stream_obj)



async def astream_chat_graph_openai_sse(
    user_text: str,
    chat_id: int,
    payload: Dict[str, Any],
    conn,
    request: Request
) -> AsyncGenerator[str, None]:
    print("Starting SSE stream for chat_id:", chat_id)
    chat_graph = request.app.state.chat_graph
    model = payload.get("model")
    graph_state = {
        **initial_state,
        "messages": [HumanMessage(content=user_text)]
    }
    
    config = {"configurable": {"thread_id": chat_id}}
    context = get_context(conn, chat_id)

    # Optional: first chunk with role, closer to OpenAI streaming format
    yield _sse(create_stream_msg(model, {"role": "assistant"}))
    try:
        print("Yielded initial SSE chunk for chat_id:", chat_id)
        snapshot =  await chat_graph.aget_state(config)
        is_interrupted = getattr(snapshot, "interrupts", {}) or {}
        if is_interrupted:
            print("interrupt detected and resume with user input:: ", user_text)
            async for chunk in inovke_chat_streamer(chat_graph, Command(resume=user_text), config, context, model):
                yield chunk
        else:
            print("no interrupt normal msg ", user_text)
            async for chunk in inovke_chat_streamer(chat_graph, graph_state, config, context, model):
                yield chunk
    except asyncio.CancelledError:
        # Client disconnected
        return
    print("SSE stream completed for chat_id:", chat_id)
    lst_stream = create_stream_msg(model, {}, finish="stop")
    yield _sse(lst_stream)
    yield "data: [DONE]\n\n"
    

@traceable
async def invoke_chat_graph(message: str, chat_id: int, conn, request) -> str:
    """
    Invoke the chat graph with the user's message and database connection.
    """
    graph_state = {
        "messages": [HumanMessage(content=message)]
    }
    config = {
        "configurable": {"thread_id": chat_id}
    }
    context = get_context(conn)
    chat_graph = request.app.state.chat_graph
    print("Invoking chat graph with state:", graph_state)
    response = await chat_graph.ainvoke(graph_state, config=config, context=context)
    return response["messages"][-1].content

