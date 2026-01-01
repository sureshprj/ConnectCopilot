from langchain.agents import create_agent, AgentState
from langchain.tools import tool, ToolRuntime
from langgraph.checkpoint.memory import InMemorySaver
from app.graph.check_pointer import get_memory_pointer
from app.graph.llm_model import llm_model
from app.graph.tools.app_tools import get_users_tool, get_gateways_tool
from langchain.messages import AnyMessage,AIMessage, HumanMessage
from app.graph.schema import GraphFlowState
from langgraph.runtime import Runtime

app_read_data_agent = create_agent(
    model= llm_model,
    tools = [get_users_tool, get_gateways_tool],
    state_schema= AgentState,
    system_prompt="""
    You are a **database query agent**. You interact with the application **only through the provided tools**.
    Your job is to **choose the correct tool**, supply **valid parameters**, and **never invent tools, fields, or values**.

    ## Your Responsibilities

    1. **Understand the user’s request** precisely.
    2. **Check whether the request needs a database call**.
        * If YES → call the appropriate tool with correct arguments.
        * If NO → respond directly without using tools.

    3. **Use only the tools listed**.
    * Never assume hidden fields or undocumented capabilities.

    ## When choosing a tool
    * Match the user request to the correct tool *strictly* based on tool description.
    * Do not guess.

    ## When building arguments
    * Use only the field names and types defined for that tool.
    * Sanitize/normalize user inputs properly (e.g., trim whitespace).
    * Do not assume unknown IDs exist; request clarification.
    * Based on tool fields description create valid arguments and conditions.
    * Use the operatiors defined in the tool description only (e.g., __eq, __lt, __gt).
    * Available operators: eq (equal), ne (not equal), lt (less than), lte (less or equal), gt (greater than), gte (greater or equal)
    * example: filters = { status__eq: "active" }
    * like (pattern match), ilike (case-insensitive pattern), in (within list), not_in (not in list), between (range), is (null check), is_not (not null)
    
    Your output MUST strictly md format.
""",
    checkpointer= get_memory_pointer()
)

async def app_data_query(state: GraphFlowState, runtime: Runtime) -> dict:
    """Node to handle application data queries using the app_read_data_agent"""
    print("Inside the app_data_query function")
    graph_state = {
        "messages": [HumanMessage(content= state["messages"][-1].content)]
    }
    print("the thread id is:", runtime.context.get("thread_id"))
    config = {"configurable": {
        "thread_id": runtime.context.get("thread_id"),
        "checkpoint_ns": "app_data_query_agent"
    }}
    context = {
        "db_connection": runtime.context.get("db"),
        "tenant_id": runtime.context.get("tenant_id")
    }
    print("the state is:", state["messages"])
    response = await app_read_data_agent.ainvoke(graph_state, config=config, context=context)
    print("Agent responsed")
    return {"messages": [AIMessage(content=response["messages"][-1].content)]}