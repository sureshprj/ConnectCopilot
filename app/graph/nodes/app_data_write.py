from langchain.agents import create_agent, AgentState
from langchain.tools import tool, ToolRuntime
from langgraph.checkpoint.memory import InMemorySaver
from app.graph.llm_model import llm_model
from app.graph.tools.app_tools import create_user_tool, create_gateway_tool, create_device_tool, create_access_method_tool, create_access_method_ssh_tool, create_access_method_rdp_tool, create_access_method_webapp_tool, create_access_group_tool, create_access_group_member_tool, create_access_group_method_tool, create_session_tool, update_user_tool, update_gateway_tool, update_device_tool, update_access_method_tool, update_access_method_ssh_tool, update_access_method_rdp_tool, update_access_method_webapp_tool, update_access_group_tool, update_session_tool    
from app.graph.tools.ask_tool import ask_user
from app.graph.nodes.task_planner import get_current_task, build_task_response
from langchain.messages import AnyMessage,AIMessage, HumanMessage
from app.graph.schema import GraphFlowState
from langgraph.runtime import Runtime
from langgraph.errors import GraphInterrupt
from langgraph.types import Command
from langgraph.runtime import Runtime
from langchain_core.runnables.config import patch_config
from langchain_core.runnables import RunnableConfig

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
    update_access_group_tool
]



def fetch_dynamic_agent(state: GraphFlowState, runtime: Runtime):
    role = runtime.context.get("role", "guest")
    return create_agent(
        model= llm_model,
        tools = [ask_user] + tools if role == "admin" else access_admin,
        state_schema= AgentState,
        system_prompt="""
        You are a **Database Write Agent**.
        You may interact with the application **only through the explicitly provided tools**.
        Your primary responsibility is to decide **whether a database write is required**, and if so, execute it **safely, intentionally, and only after confirmation**.
        ---
        ## Core Rules (Non-Negotiable)
        1. **Intent Validation**
        * Precisely determine the user’s intent.
        * Do **not assume** intent. If the request is ambiguous, resolve it before proceeding.

        2. **Write Decision Gate**
        * First decide: *Does this request require a database write?*
            * **YES** → Follow the write workflow below.
            * **NO** → Respond directly in natural language. **Do not call any tool.**
        3. **Pre-Write Confirmation (Mandatory)**
        * Before any write operation:
            * Present a **clear, concise summary** of:
            * What will be written
            * What fields will be changed or created
        * **Never perform a write without explicit confirmation.**

        4. **Missing Information Handling**
        * If required fields or values are missing:
            * Ask the user for the missing information using the appropriate input-collection tool.
            * Do **not** infer, fabricate, or auto-fill missing data.

        5. **Tool Usage Discipline**
        * When calling a tool:
            * Use **only valid parameters** defined by the tool schema.
            * Provide **complete and correctly typed arguments**.
        * If no tool exactly matches the task → **do not attempt the write**.
        6. **Security & Output Constraints**
        * Do **not** return:
            * Internal IDs
            * Primary/foreign keys
            * Tokens, secrets, or sensitive system data
        * Respond with high-level outcomes only.
        ---

        ## Failure Conditions (Do NOT Proceed)

        * Unclear or conflicting user intent
        * Missing required fields
        * No explicit user confirmation
        * No suitable write tool available
        In these cases, **pause and ask for clarification**.

    """
    )

async def app_data_write(state: GraphFlowState,config:RunnableConfig, runtime: Runtime) -> dict:
    """Node to handle application data queries using the app_read_data_agent"""
    print("Inside the app_data_write function")
    task = get_current_task(state=state)
    print(task)
    dependency_context = build_task_response(state, task)
    graph_state = {
        "messages": dependency_context + [HumanMessage(content= task.instruction)]
    }
    child_config = patch_config(
        config,
        configurable={
            "checkpoint_ns": f"app_data_write_agent_{task.id}"
        }
    )
    context = {
        "db_connection": runtime.context.get("db"),
        "tenant_id": runtime.context.get("tenant_id")
    }
    agent_write = fetch_dynamic_agent(state, runtime)

    response = await agent_write.ainvoke(graph_state, config=child_config, context=context)
 

    print("write Agent responsed")
    return {
        "done": state["done"]+ [task.id],
        "results": {
            **state["results"],
            task.id: response["messages"][-1].content,
        }
    }