
import asyncio
from app.graph.check_pointer import check_pointer_setup, get_memory_pointer
from app.graph.nodes.app_data_query import app_data_query
from app.graph.nodes.app_data_write import app_data_write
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
from app.graph.nodes.doc_search import doc_search
from app.graph.schema import GraphFlowState, USER_INTENT, Intent
from app.graph.llm_model import llm_model_for_structured
from app.graph.nodes.find_intent import find_intent
from langgraph.checkpoint.postgres import PostgresSaver

DB_URI = "postgresql://user:user@127.0.0.1:5434/connectcopilotdb"

def policy_check(state: GraphFlowState, runtime: Runtime)-> bool:
    print("Inside the policy_check function")
    print("State:", state)
    print("Runtime context:", runtime.context)
    role = runtime.context.get("role", "guest")
    allowed_agents = []
    if role == "admin" or role == "access":
        return {"allowed_agents": ["doc_search", "data_query", "data_write"]}
    return {"allowed_agents": ["doc_search", "data_query"]}

def denied_route(state: GraphFlowState)-> str | None:
    print("Inside the denied_route function")
    return { "messages": [AIMessage(content="Sorry, you do not have permission to perform this action.")]}

def out_of_scope_route(state: GraphFlowState)-> str | None:
    print("Inside the out_of_scope_route function")
    return { "messages": [AIMessage(content="Sorry, I cannot assist with that request as it is out of scope.")]}

# conditional edges
def intent_route(state: GraphFlowState) -> str | None:
    print("Inside the intent_route function")
    
    intent = state.get("intent")

    if intent == "out_of_scope":
        return "out_of_scope"

    if intent not in state.get("allowed_agents", [intent]):
        print(f"Intent {intent} not allowed. Routing to END.")
        return "denied"

    return {
        "doc_search": "doc_search",
        "data_query": "data_query",
        "data_write": "app_data_write",
    }.get(intent, END)


def build_graph() -> StateGraph[GraphFlowState]:
    check_pointer_setup()
    # Build workflow
    graph_builder = StateGraph(GraphFlowState)

    # Add nodes
    graph_builder.add_node("find_intent", find_intent)
    graph_builder.add_node("policy_check", policy_check)
    graph_builder.add_node("doc_search", doc_search)
    graph_builder.add_node("data_query", app_data_query)
    graph_builder.add_node("app_data_write", app_data_write)
    graph_builder.add_node("denied", denied_route)
    graph_builder.add_node("out_of_scope", out_of_scope_route)
    
    # Add edges to connect nodes
    graph_builder.add_edge(START, "find_intent")
    graph_builder.add_edge("find_intent", "policy_check")
    graph_builder.add_conditional_edges("policy_check", intent_route)
    #graph_builder.add_conditional_edges("find_intent", intent_route)
    graph_builder.add_edge("doc_search", END)
    graph_builder.add_edge("data_query", END)
    graph_builder.add_edge("app_data_write", END)
    graph_builder.add_edge("denied", END)
    graph_builder.add_edge("out_of_scope", END)
    
    graph_workflow = graph_builder.compile(checkpointer=get_memory_pointer())
    return graph_workflow
