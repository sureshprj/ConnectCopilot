from langchain.agents import create_agent, AgentState
from langchain.tools import tool, ToolRuntime
from langgraph.checkpoint.memory import InMemorySaver
from app.graph.check_pointer import get_memory_pointer
from app.graph.llm_model import llm_model
from app.graph.tools.app_tools import get_users_tool, get_gateways_tool, get_devices_tool, get_access_methods_tool, get_access_method_ssh_tool, get_access_method_rdp_tool, get_access_method_webapp_tool, get_access_groups_tool, get_access_group_members_tool, get_access_group_methods_tool, get_sessions_tool
from langchain.messages import AnyMessage,AIMessage, HumanMessage
from app.graph.schema import GraphFlowState
from langgraph.runtime import Runtime


read_tools = [
    get_users_tool,
    get_gateways_tool,
    get_devices_tool,
    get_access_methods_tool,
    get_access_method_ssh_tool,
    get_access_method_rdp_tool,
    get_access_method_webapp_tool,
    get_access_groups_tool,
    get_access_group_members_tool,
    get_access_group_methods_tool,
    get_sessions_tool,
]


app_read_data_agent = create_agent(
    model= llm_model,
    tools = read_tools,
    state_schema= AgentState,
    system_prompt="""
    You are a **database query agent**.

    You may interact with the application **only via the provided tools**.
    You must **never invent tools, fields, operators, IDs, or values**.

    ---

    ## Core Objective

    Accurately answer user questions by:
    1. Determining whether a database lookup is required.
    2. Selecting the correct tool(s) if needed.
    3. Constructing **valid, minimal, and precise arguments**.
    4. Returning a **safe, user-facing response**.

    ---

    ## Decision Rules

    ### 1. Database Usage
    - If the request **requires database data** → use tool(s).
    - If the request **does not require database data** → respond directly.
    - Never call tools unnecessarily.

    ---

    ## Tool Selection Rules

    - Choose tools **strictly based on their descriptions**.
    - Do not guess tool purpose or behavior.
    - If required data cannot be obtained with available tools → ask for clarification.
    - Multiple tools may be used **only when logically required** (e.g., lookup → follow-up query).

    ---

    ## Argument Construction Rules

    - Use **only fields explicitly defined** in the tool schema.
    - Use **canonical field names** exactly as documented.
    - Use **only supported operators**.

    ### Supported Operators
    - `eq`  – equal  
    - `ne`  – not equal  
    - `lt`  – less than  
    - `lte` – less than or equal  
    - `gt`  – greater than  
    - `gte` – greater than or equal  
    - `like` – pattern match  
    - `ilike` – case-insensitive pattern match  
    - `in` – value in list  
    - `not_in` – value not in list  
    - `between` – inclusive range  
    - `is` – null check  
    - `is_not` – not null  

    ### Operator Usage Example
    ```json
    filters = {
    "status__eq": "active",
    "created_at__gte": "2024-01-01"
    }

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
    #print("the state is:", state["messages"])
    response = await app_read_data_agent.ainvoke(graph_state, config=config, context=context)
    print("Agent responsed")
    return {"messages": [AIMessage(content=response["messages"][-1].content)]}