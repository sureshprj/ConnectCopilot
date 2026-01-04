
import asyncio
from enum import Enum
from app.repository.utils import get_users
from langgraph.graph import StateGraph
from langgraph.checkpoint.memory import InMemorySaver
from typing import Annotated, Literal, Optional, TypedDict
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.graph import START,END, StateGraph
from langgraph.types import Command
from langchain.messages import AnyMessage,AIMessage
from langgraph.runtime import Runtime
import operator
import os 
from app.docs.project import project_docs
from pydantic import BaseModel

USER_INTENT = Literal["doc_search", "data_query", "data_write", "out_of_scope"]

class IntentEnum(str, Enum):
    doc_search = "doc_search"
    data_query = "data_query"
    data_write = "data_write"
    out_of_scope = "out_of_scope"

class Intent(BaseModel):
    intent: IntentEnum
    
# Graph state
class GraphFlowState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    intent: USER_INTENT
    current_task: str | None
    allowed_agents: list[USER_INTENT]
    done: list[str]
    results: dict[str, str]
    plan: dict | None

initial_state: GraphFlowState = {
    "messages": [],
    "intent": "unknown",
    "allowed_agents": [],
    "plan": None,
    "done": [],
    "results": {},
    "current_task": None,
}
