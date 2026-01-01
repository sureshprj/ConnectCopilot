

import os
from enum import Enum
from typing import Annotated, Optional, TypedDict, Any
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.graph import START,END, StateGraph
from langgraph.types import Command
from langchain.tools import tool, ToolRuntime
from psycopg import AsyncConnection
from pydantic import BaseModel, Field

from app.repository.utils import get_users, create_user, get_gateways, create_gateway


class UserField(str, Enum):
    """Available fields for users table."""
    ID = "id"
    TENANT_ID = "tenant_id"
    EMAIL = "email"
    DISPLAY_NAME = "display_name"
    ROLE = "role"
    STATUS = "status"
    PASSWORD = "password"
    BLOCKED_BY_USER_ID = "blocked_by_user_id"
    BLOCKED_AT = "blocked_at"
    BLOCK_REASON = "block_reason"
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"


class UserFilterOperator(str, Enum):
    """Available filter operators."""
    EQ = "eq"
    NE = "ne"
    LT = "lt"
    LTE = "lte"
    GT = "gt"
    GTE = "gte"
    LIKE = "like"
    ILIKE = "ilike"
    IN = "in"
    NOT_IN = "not_in"
    BETWEEN = "between"
    IS = "is"
    IS_NOT = "is_not"


class GetUsersInput(BaseModel):
    """Input schema for get_users tool."""
    filters: Optional[dict[str, Any]] = Field(
        default=None,
        description="Filter criteria for users. Use format: {'field__operator': value}. "
                    "Available fields: id, tenant_id, email, display_name, role, status, password, blocked_by_user_id, blocked_at, block_reason, created_at, updated_at. "
                    "Available operators: eq (equal), ne (not equal), lt (less than), lte (less or equal), gt (greater than), gte (greater or equal), "
                    "like (pattern match), ilike (case-insensitive pattern), in (within list), not_in (not in list), between (range), is (null check), is_not (not null). "
                    "Example: {'tenant_id__eq': 1, 'status__ne': 'blocked', 'email__like': '%@example.com', 'created_at__gte': '2024-01-01'}"
    )
    fields: Optional[list[UserField]] = Field(
        default=None,
        description="Specific fields to retrieve from users table. Available fields: id, tenant_id, email, display_name, role, status, password, blocked_by_user_id, blocked_at, block_reason, created_at, updated_at. If not specified, all fields are returned."
    )
    order_by: Optional[list[tuple[str, str] | str]] = Field(
        default=None,
        description="Order results by specified fields with direction. Format: [('field_name', 'ASC'), ('field_name', 'DESC')] or ['field_name', '-field_name']. "
                    "Available fields: id, tenant_id, email, display_name, role, status, created_at, updated_at. "
                    "Example: [('created_at', 'DESC'), ('email', 'ASC')]"
    )
    limit: Optional[int] = Field(
        default=None,
        ge=1,
        description="Maximum number of results to return (must be positive). Example: 10, 100"
    )
    offset: Optional[int] = Field(
        default=None,
        ge=0,
        description="Number of results to skip from the beginning for pagination (must be non-negative). Example: 0, 10, 20"
    )

async def get_users_wrapper(
    runtime_context: ToolRuntime,
    filters=None,
    fields=None,
    order_by=None,
    limit=None,
    offset=None,
):
    print("Inside get_users tool wrapper")
    # 1. get tenant_id from your system context, not the LLM
    tenant_id = runtime_context.context["tenant_id"]
    db_conn: AsyncConnection = runtime_context.context["db_connection"]
    if tenant_id is None:
        raise ValueError("tenant_id missing in runtime_context")
    if db_conn is None:
        raise ValueError("db_connection missing in runtime_context")
    
    # 2. inject tenant_id into filters
    if filters is None:
        filters = {}
    else:
        # Convert dict to ensure proper types
        filters = dict(filters)
    filters["tenant_id__eq"] = tenant_id
    print("Filters after injecting tenant_id:", filters)
    
    # 3. Convert UserField enums to strings
    if fields is not None:
        fields = [field.value if isinstance(field, UserField) else field for field in fields]
    print("Fields:", fields)
    print("Order by:", order_by)
    print("Limit:", limit)
    print("Offset:", offset)
    
    return await get_users(
        conn = db_conn,
        filters=filters,
        fields=fields,
        order_by=order_by,
        limit=limit,
        offset=offset,
    )

get_users_tool = tool(
    "get_users",
    runnable=get_users_wrapper,
    description="Retrieve users from the database with optional filtering, field selection, sorting, and pagination. Returns a list of user records as dictionaries.",
    args_schema=GetUsersInput
)


# -- Create User Tool -------------------------------------------------------

class UserRole(str, Enum):
    """Available roles for users."""
    ADMIN = "admin"
    REMOTE = "remote"
    GUEST = "guest"


class UserStatus(str, Enum):
    """Available statuses for users."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    BLOCKED = "blocked"
    PENDING = "pending"


class CreateUserInput(BaseModel):
    """Input schema for create_user tool."""
    email: str = Field(
        description="User email address (must be unique within tenant)"
    )
    password: str = Field(
        description="User password (will be hashed by the system)"
    )
    display_name: Optional[str] = Field(
        default=None,
        description="User display name"
    )
    role: UserRole = Field(
        default=UserRole.REMOTE,
        description="User role. Available roles: admin, remote, guest"
    )


async def create_user_wrapper(
    runtime_context: ToolRuntime,
    email: str,
    password: str,
    display_name: Optional[str] = None,
    role: Optional[UserRole] = None
):
    print("Inside create_user tool wrapper")
    # Get context
    tenant_id = runtime_context.context["tenant_id"]
    db_conn: AsyncConnection = runtime_context.context["db_connection"]
    if tenant_id is None:
        raise ValueError("tenant_id missing in runtime_context")
    if db_conn is None:
        raise ValueError("db_connection missing in runtime_context")
    
    # Convert enums to string values
    role_str = role.value if isinstance(role, UserRole) else (role or "remote")
    
    print(f"Creating user: email={email}, role={role_str}")
    
    # Call the repository function
    user_id = await create_user(
        conn=db_conn,
        tenant_id=tenant_id,
        email=email,
        password=password,
        display_name=display_name,
        role=role_str,
        status="active",
    )
    
    return {"user_id": user_id, "email": email, "status": "created"}


create_user_tool = tool(
    "create_user",
    runnable=create_user_wrapper,
    description="Create a new user in the system. User will be automatically associated with the current tenant.",
    args_schema=CreateUserInput
)


# -- Gateway Tools ----------------------------------------------------------

class GatewayField(str, Enum):
    """Available fields for gateways table."""
    ID = "id"
    TENANT_ID = "tenant_id"
    NAME = "name"
    IP_ADDRESS = "ip_address"
    CLIENT_ID = "client_id"
    STATUS = "status"
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"


class GatewayStatus(str, Enum):
    """Available statuses for gateways."""
    UNKNOWN = "unknown"
    ONLINE = "online"
    OFFLINE = "offline"
    ERROR = "error"


class GetGatewaysInput(BaseModel):
    """Input schema for get_gateways tool."""
    filters: Optional[dict[str, Any]] = Field(
        default=None,
        description="Filter criteria for gateways. Use format: {'field__operator': value}. "
                    "Available fields: id, tenant_id, name, ip_address, client_id, status, created_at, updated_at. "
                    "Available operators: eq, ne, lt, lte, gt, gte, like, ilike, in, not_in, between, is, is_not. "
                    "Example: {'status__eq': 'online', 'name__like': '%gateway%'}"
    )
    fields: Optional[list[GatewayField]] = Field(
        default=None,
        description="Specific fields to retrieve. Available fields: id, tenant_id, name, ip_address, client_id, status, created_at, updated_at. If not specified, all fields are returned."
    )
    order_by: Optional[list[tuple[str, str] | str]] = Field(
        default=None,
        description="Order results by specified fields. Format: [('field_name', 'ASC'), ('field_name', 'DESC')] or ['field_name', '-field_name']. "
                    "Example: [('created_at', 'DESC'), ('name', 'ASC')]"
    )
    limit: Optional[int] = Field(
        default=None,
        ge=1,
        description="Maximum number of results to return (must be positive)"
    )
    offset: Optional[int] = Field(
        default=None,
        ge=0,
        description="Number of results to skip from the beginning for pagination (must be non-negative)"
    )


async def get_gateways_wrapper(
    runtime_context: ToolRuntime,
    filters=None,
    fields=None,
    order_by=None,
    limit=None,
    offset=None,
):
    print("Inside get_gateways tool wrapper")
    # Get context
    tenant_id = runtime_context.context["tenant_id"]
    db_conn: AsyncConnection = runtime_context.context["db_connection"]
    if tenant_id is None:
        raise ValueError("tenant_id missing in runtime_context")
    if db_conn is None:
        raise ValueError("db_connection missing in runtime_context")
    
    # Convert MongoDB-style filters to PostgreSQL format
      # 2. inject tenant_id into filters
    if filters is None:
        filters = {}
    else:
        # Convert dict to ensure proper types
        filters = dict(filters)
    filters["tenant_id__eq"] = tenant_id
    print("Filters after conversion:", filters)
    
    # Convert GatewayField enums to strings
    if fields is not None:
        fields = [field.value if isinstance(field, GatewayField) else field for field in fields]
    print("Fields:", fields)
    
    return await get_gateways(
        conn=db_conn,
        filters=filters,
        fields=fields,
        order_by=order_by,
        limit=limit,
        offset=offset,
    )


get_gateways_tool = tool(
    "get_gateways",
    runnable=get_gateways_wrapper,
    description="Retrieve gateways from the database with optional filtering, field selection, sorting, and pagination. Returns a list of gateway records.",
    args_schema=GetGatewaysInput
)


# -- Create Gateway Tool -------------------------------------------------------

class CreateGatewayInput(BaseModel):
    """Input schema for create_gateway tool."""
    name: str = Field(
        description="Gateway name"
    )
    ip_address: str = Field(
        description="Gateway IP address"
    )
    client_id: str = Field(
        description="Gateway client ID (unique identifier)"
    )
    status: GatewayStatus = Field(
        default=GatewayStatus.UNKNOWN,
        description="Gateway status. Available statuses: unknown, online, offline, error"
    )


async def create_gateway_wrapper(
    runtime_context: ToolRuntime,
    name: str,
    ip_address: str,
    client_id: str,
    status: Optional[GatewayStatus] = None,
):
    print("Inside create_gateway tool wrapper")
    # Get context
    tenant_id = runtime_context.context["tenant_id"]
    db_conn: AsyncConnection = runtime_context.context["db_connection"]
    if tenant_id is None:
        raise ValueError("tenant_id missing in runtime_context")
    if db_conn is None:
        raise ValueError("db_connection missing in runtime_context")
    
    # Convert enum to string value
    status_str = status.value if isinstance(status, GatewayStatus) else (status or "unknown")
    
    print(f"Creating gateway: name={name}, ip_address={ip_address}, client_id={client_id}, status={status_str}")
    
    # Call the repository function
    gateway_id = await create_gateway(
        conn=db_conn,
        tenant_id=tenant_id,
        name=name,
        ip_address=ip_address,
        client_id=client_id,
        status=status_str,
    )
    
    return {"gateway_id": gateway_id, "name": name, "status": "created"}


create_gateway_tool = tool(
    "create_gateway",
    runnable=create_gateway_wrapper,
    description="Create a new gateway in the system. Gateway will be automatically associated with the current tenant.",
    args_schema=CreateGatewayInput
)