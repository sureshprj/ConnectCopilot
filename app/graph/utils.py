

import asyncio, json, time, uuid
from langsmith import traceable
from typing import Any, Dict, Optional, AsyncGenerator
from fastapi.responses import StreamingResponse
from langchain.messages import HumanMessage
from app.graph.builder import build_graph
import hashlib, json

chat_graph = build_graph()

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


@traceable
async def invoke_chat_graph(message: str, chat_id: int, conn) -> str:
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
    print("Invoking chat graph with state:", graph_state)
    response = await chat_graph.ainvoke(graph_state, config=config, context=context)
    return response["messages"][-1].content


@traceable
async def astream_chat_graph_openai_sse(
    user_text: str,
    chat_id: int,
    payload: Dict[str, Any],
    conn,
) -> AsyncGenerator[str, None]:
    print("Starting SSE stream for chat_id:", chat_id)
    graph_state = {"messages": [HumanMessage(content=user_text)]}
    config = {"configurable": {"thread_id": chat_id}}
    context = get_context(conn, chat_id)

    created = int(time.time())
    cmpl_id = f"chatcmpl-{uuid.uuid4().hex}"

    # Optional: first chunk with role, closer to OpenAI streaming format
    yield _sse({
        "id": cmpl_id,
        "object": "chat.completion.chunk",
        "created": created,
        "model": payload.get("model"),
        "choices": [{"index": 0, "delta": {"role": "assistant"}, "finish_reason": None}],
    })
    print("Yielded initial SSE chunk for chat_id:", chat_id)
    try:
        async for msg_chunk, meta in chat_graph.astream(
            graph_state,
            config=config,
            context=context,
            stream_mode="messages",
        ):
            # Only stream from final answer nodes to avoid duplicates
            node_name = meta.get("langgraph_node", "")
            if node_name not in ["tools", "doc_search", "data_query", "app_data_write"]:
                token = getattr(msg_chunk, "content", None)
                #print("################################################")
                #print("Streaming token from node", node_name, ":", token)
                #print("################################################")
                if not token:
                    continue

                yield _sse({
                    "id": cmpl_id,
                    "object": "chat.completion.chunk",
                    "created": created,
                    "model": payload.get("model"),
                    "choices": [{"index": 0, "delta": {"content": token}, "finish_reason": None}],
                })

    except asyncio.CancelledError:
        # Client disconnected
        return
    print("SSE stream completed for chat_id:", chat_id)
    yield _sse({
        "id": cmpl_id,
        "object": "chat.completion.chunk",
        "created": created,
        "model": payload.get("model"),
        "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
    })
    yield "data: [DONE]\n\n"
    
