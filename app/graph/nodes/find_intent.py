
from app.graph.schema import GraphFlowState, USER_INTENT, Intent
from app.graph.llm_model import llm_model_for_structured
from langgraph.runtime import Runtime
from langchain.messages import AnyMessage,AIMessage,SystemMessage


async def find_intent(state: GraphFlowState, runtime: Runtime) -> dict:
    """Production-grade intent classifier node."""

    # Build context
    system_msg = SystemMessage(
        content="""
        You are an intent classification model. Given a series of messages between a user and an assistant,
        classify the user's intent into one of the following categories: doc_search, data_query, data_write, out_of_scope.
        - doc_search: searching project guidelines, project FAQ documents for answers
        - data_query: querying application data (users, sessions, gateways, access groups).
        - data_write: writing or modifying application data.
        - out_of_scope: requests that cannot be handled.
        Return only one of the intents.
        """
    )
    full_messages = [system_msg] + state["messages"][-5:]
    intent = await llm_model_for_structured.with_structured_output(Intent).ainvoke(
        full_messages
    )
    print("Classified intent:", intent.intent)
    return {"intent": intent.intent}
