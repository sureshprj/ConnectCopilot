
import asyncio
from app.graph.nodes.summarizer import summarize
from app.graph.nodes.task_planner import pick_next_task, task_planner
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

def policy_check(state: GraphFlowState, runtime: Runtime)-> bool:
    print("Inside the policy_check function")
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


def build_graph(check_pointer) -> StateGraph[GraphFlowState]:
    # Build workflow
    graph = StateGraph(GraphFlowState)
    # Add nodes
    graph.add_node("task_planner", task_planner)
    graph.add_node("policy_check", policy_check)
    graph.add_node("pick_next_task", pick_next_task)

    graph.add_node("doc_search", doc_search)
    graph.add_node("data_query", app_data_query)
    graph.add_node("data_write", app_data_write)

    graph.add_node("denied", denied_route)
    graph.add_node("out_of_scope", out_of_scope_route)
    graph.add_node("summarize", summarize)

    # Add edges
    graph.add_edge(START, "policy_check")
    graph.add_edge("policy_check", "task_planner")
    graph.add_edge("task_planner", "pick_next_task")

    # Task nodes loop back
    graph.add_edge("doc_search", "pick_next_task")
    graph.add_edge("data_query", "pick_next_task")
    graph.add_edge("data_write", "pick_next_task")

    graph.add_edge("denied", "summarize")
    graph.add_edge("out_of_scope", "summarize")

    graph.add_edge("summarize", END)

    graph_workflow = graph.compile(checkpointer=check_pointer)
    return graph_workflow
