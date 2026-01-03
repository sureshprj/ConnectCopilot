from langchain.agents import create_agent, AgentState
from langchain.tools import tool, ToolRuntime
from langgraph.checkpoint.memory import InMemorySaver
from app.graph.check_pointer import get_memory_pointer
from app.graph.llm_model import llm_model
from app.graph.tools.app_tools import create_user_tool, create_gateway_tool, create_device_tool, create_access_method_tool, create_access_method_ssh_tool, create_access_method_rdp_tool, create_access_method_webapp_tool, create_access_group_tool, create_access_group_member_tool, create_access_group_method_tool, create_session_tool, update_user_tool, update_gateway_tool, update_device_tool, update_access_method_tool, update_access_method_ssh_tool, update_access_method_rdp_tool, update_access_method_webapp_tool, update_access_group_tool, update_session_tool    
from langchain.messages import AnyMessage,AIMessage, HumanMessage
from app.graph.schema import GraphFlowState
from langgraph.runtime import Runtime


tools = [
    create_user_tool,
    create_gateway_tool,
    create_device_tool,
    create_access_method_tool,
    create_access_method_ssh_tool,
    create_access_method_rdp_tool,
    create_access_method_webapp_tool,
    create_access_group_tool,
    create_access_group_member_tool,
    create_access_group_method_tool,
    create_session_tool,
    update_user_tool,
    update_gateway_tool,
    update_device_tool,
    update_access_method_tool,
    update_access_method_ssh_tool,
    update_access_method_rdp_tool,
    update_access_method_webapp_tool,
    update_access_group_tool,
    update_session_tool,
]
access_admin = [
    create_user_tool, 
    update_user_tool, 
    create_access_group_tool, 
    update_access_group_tool, 
    create_access_group_member_tool, 
    update_access_group_tool]

def fetch_dynamic_agent(state: GraphFlowState, runtime: Runtime):
    role = runtime.context.get("role", "guest")
    return create_agent(
        model= llm_model,
        tools = tools if role == "admin" else access_admin,
        state_schema= AgentState,
        system_prompt="""
        You are a **database write agent**. You interact with the application **only through the provided tools**.
        Your job is to **choose the correct tool**, supply **valid parameters**, and **never invent tools, fields, or values**.

        ## Your Responsibilities
        1. **Understand the user’s request** precisely.
        2. Before performing any write operation, show a summary to the user and get confirmation.
        3. If the user asks write operation and you don't have tools to write then inform the user that you cannot perform the operation.
        4. Don't return any IDs or sensitive information in your responses.
        5. **Check whether the request needs a database write operation**.
            * If YES → call the appropriate tool with correct arguments.
            * If NO → respond directly without using tools.
    """,
        checkpointer= get_memory_pointer()
    )

async def app_data_write(state: GraphFlowState, runtime: Runtime) -> dict:
    """Node to handle application data queries using the app_read_data_agent"""
    print("Inside the app_data_write function")
    graph_state = {
        "messages": [HumanMessage(content= state["messages"][-1].content)]
    }
    config = {"configurable": {
        "thread_id": runtime.context.get("thread_id"),
        "checkpoint_ns": "app_data_write_agent"
    }}
    context = {
        "db_connection": runtime.context.get("db"),
        "tenant_id": runtime.context.get("tenant_id")
    }
    agent_write = fetch_dynamic_agent(state, runtime)
    response = await agent_write.ainvoke(graph_state, config=config, context=context)
    print("write Agent responsed")
    return {"messages": [AIMessage(content=response["messages"][-1].content)]}