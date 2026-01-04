
# summarize node to be added to the graph
from langgraph.graph import StateGraph, END
from langchain.messages import AIMessage, SystemMessage, HumanMessage
from app.graph.nodes.task_planner import Plan
from app.graph.schema import GraphFlowState
from app.graph.llm_model import llm_model


async def summarize(state: GraphFlowState) -> dict:
    """Summarize execution outcome for the user."""

    messages = state.get("messages", [])
    results = state.get("results", {})
    plan = state.get("plan")
    done = set(state.get("done", []))


    system_msg = SystemMessage(
        content="You are a helpful assistant that summarizes task execution results for the user."
    )

    human_msg = HumanMessage(
        content=f"""

        User's recent context:
        {messages[-5:]}
        Planned tasks:
        {plan}
        results:
        {results}

        Write a concise, user-friendly summary.
        Do NOT mention internal task IDs or system mechanics.
        """
    )
    print("Generating summary for the user.")
    print("Human message:", human_msg.content)
    response = await llm_model.ainvoke([system_msg, human_msg])

    return {
        "messages": messages + [AIMessage(content=response.content)]
    }
