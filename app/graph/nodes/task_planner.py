

from pydantic import BaseModel, Field
from app.graph.schema import GraphFlowState, USER_INTENT, Intent, IntentEnum
from app.graph.llm_model import llm_model_for_structured
from langgraph.runtime import Runtime
from langchain.messages import AnyMessage,AIMessage,SystemMessage
from langgraph.types import Command
class Task(BaseModel):
    id: str = Field(..., description="Unique identifier like t1, t2")
    kind: USER_INTENT = Field(description="Kind of task")
    confidence: float = Field(..., description="kind confidence score between 0 and 1, higher means more confident of the task kind")
    instruction: str = Field(..., description="Instruction for the task")
    depends_on: list[str] = Field(default=[], description="List of task IDs that this task depends on")

class Plan(BaseModel):
    tasks: list[Task]

async def task_planner(state: GraphFlowState, runtime: Runtime) -> dict:
    """Production-grade intent classifier node."""

    # Build context
    system_msg = SystemMessage(
        content="""
        You are a task planning model. Given a user request, decompose it into a series of tasks.
        Each task should have:
        - id: Unique identifier like t1, t2
        - kind: One of the following USER_INTENT types: doc_search, data_query, data_write, out_of_scope
        - confidence: kind confidence score between 0 and 1, higher means more confident of the task kind
        - instruction: Instruction for the task
        - depends_on: List of task IDs that this task depends on
        
        **USER INTENT TYPES***
        - doc_search: searching project guidelines, project FAQ documents for answers
        - data_query: querying application data (users, sessions, gateways, access groups).
        - data_write: writing or modifying application data.
        - out_of_scope: requests that cannot be handled.
        
        Return the plan as a JSON object matching the Plan schema.
        """
    )
    full_messages = [system_msg] + state["messages"][-5:]
    plan = await llm_model_for_structured.with_structured_output(Plan).ainvoke(
        full_messages
    )
    print("Generated plan:", plan)
    return {"plan": plan, "done": [], "results": {}, "current_task": None} 

def pick_next_task(state: GraphFlowState) -> Command:
    plan: Plan = state["plan"]
    done = set(state.get("done", []))
    allowed = set(state.get("allowed_agents", []))

    # 1. Detect policy violations on REQUIRED tasks (fail fast)
    for task in plan.tasks:
        if task.kind == "out_of_scope":
            return Command(
                update={"current_task": task.id},
                goto="out_of_scope"
            )

        if allowed and task.kind not in allowed:
            return Command(
                update={"current_task": task.id},
                goto="denied"
            )

    # 2. Find runnable tasks
    for task in plan.tasks:
        if task.id in done:
            continue

        if set(task.depends_on).issubset(done):
            return Command(
                update={"current_task": task.id},
                goto=task.kind
            )

    # 3. No runnable tasks → summarize
    return Command(
        update={"current_task": None},
        goto="summarize"
    )

def get_current_task(state: GraphFlowState) -> Task | None:
    """Get the current task from the plan."""
    plan: Plan = state["plan"]
    current_task_id = state.get("current_task")
    if not current_task_id:
        return None
    for task in plan.tasks:
        if task.id == current_task_id:
            return task
    return None


from langchain_core.messages import HumanMessage, AIMessage

def build_task_response(
    state: GraphFlowState,
    task: Task,
) -> list[AnyMessage]:
    """
    Build message context for a task based on its dependencies.
    """
    results = state["results"]
    plan = state["plan"]

    if not task.depends_on:
        return []

    messages: list[AnyMessage] = []

    # Map task_id -> Task for lookup
    task_map = {t.id: t for t in plan.tasks}

    for dep_id in task.depends_on:
        if dep_id not in task_map:
            raise ValueError(f"Dependency task {dep_id} not found in plan")

        if dep_id not in results:
            raise ValueError(f"Result for dependency task {dep_id} not found")

        dep_task = task_map[dep_id]
        dep_result = results[dep_id]

        # Question that was asked
        messages.append(
            HumanMessage(
                content=f"Task instruction: {dep_task.instruction}"
            )
        )

        # Answer produced
        messages.append(
            AIMessage(
                content=f"Task result: {dep_result}"
            )
        )

    return messages
