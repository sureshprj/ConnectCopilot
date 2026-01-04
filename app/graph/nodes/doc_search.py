
from langgraph.graph import StateGraph, END
from langchain.messages import AIMessage
from app.docs.project import project_docs
from app.graph.schema import GraphFlowState
from app.graph.llm_model import llm_model
from langgraph.runtime import Runtime
from app.graph.nodes.task_planner import get_current_task

async def doc_search(state: GraphFlowState, runtime: Runtime) -> dict:
    """Node to perform document search based on user intent"""
    print("Inside the doc_search function")
    task = get_current_task(state=state)
    print(task)
    query = f"""
        based on the user question and available context answer
        user question: {state['messages'][-1].content}
        context: {project_docs}
        If the context does not contain the answer, respond with 'I don't know'."""
    response = await llm_model.ainvoke(query)
    print("Document AI response:")
    return {
        "done": state["done"]+ [task.id],
        "results": {
            **state["results"],
            task.id: response.content,
        }
    }