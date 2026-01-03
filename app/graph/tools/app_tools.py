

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

from app.repository.utils import (
    get_users,
    create_user,
    get_gateways,
    create_gateway,
    update_user,
    update_gateway,
    update_device,
    update_access_method,
    update_access_group,
    update_session,
    update_access_method_ssh,
    update_access_method_rdp,
    update_access_method_webapp,
    # create/get helpers
    create_device,
    get_devices,
    create_access_method,
    get_access_methods,
    create_access_method_ssh,
    get_access_method_ssh,
    create_access_method_rdp,
    get_access_method_rdp,
    create_access_method_webapp,
    get_access_method_webapp,
    create_access_group,
    get_access_groups,
    create_access_group_member,
    get_access_group_members,
    create_access_group_method,
    get_access_group_methods,
    create_session,
    get_sessions,
)


class ToolResult(BaseModel):
    success: bool
    result: Optional[Any] = None
    error: Optional[str] = None
    error_code: Optional[str] = None

class CreateAccessGroupMemberInput(BaseModel):
    tenant_id: Optional[int] = None
    access_group_id: int
    user_id: int
    added_by: int

async def create_access_group_member_wrapper(
    runtime_context: ToolRuntime,
    access_group_id: int,
    user_id: int,
    added_by: int,
    tenant_id: Optional[int] = None,
):
    try:
        print("Inside create_access_group_member tool wrapper")
        runtime_tenant = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if runtime_tenant is None and tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context and not provided as arg")
        tenant = tenant_id or runtime_tenant
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        await create_access_group_member(
            conn=db_conn,
            tenant_id=tenant,
            access_group_id=access_group_id,
            user_id=user_id,
            added_by=added_by,
        )
        return ToolResult(success=True, result={"access_group_id": access_group_id, "user_id": user_id})
    except Exception as e:
        print("Error in create_access_group_member_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="CREATE_ACCESS_GROUP_MEMBER_ERROR")

create_access_group_member_tool = tool(
    "create_access_group_member",
    runnable=create_access_group_member_wrapper,
    description="Add a user to an access group within the tenant",
    args_schema=CreateAccessGroupMemberInput,
)

class GetAccessGroupMembersInput(BaseModel):
    """Input schema for get_access_group_members tool."""
    filters: Optional[dict[str, Any]] = Field(
        default=None,
        description="Filter criteria for access group members. Use format: {'field__operator': value}. "
                    "Available fields: id, tenant_id, access_group_id, user_id, added_by, added_at. "
                    "Available operators: eq, ne, lt, lte, gt, gte, like, ilike, in, not_in, between, is, is_not. "
                    "Example: {'access_group_id__eq': 1, 'user_id__in': [1, 2, 3]}"
    )
    fields: Optional[list[str]] = Field(
        default=None,
        description="Specific fields to retrieve. Available fields: id, tenant_id, access_group_id, user_id, added_by, added_at. If not specified, all fields are returned."
    )
    order_by: Optional[list[tuple[str, str] | str]] = Field(
        default=None,
        description="Order results by specified fields. Format: [('field_name', 'ASC'), ('field_name', 'DESC')] or ['field_name', '-field_name']. "
                    "Example: [('added_at', 'DESC'), ('user_id', 'ASC')]"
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

async def get_access_group_members_wrapper(
    runtime_context: ToolRuntime,
    filters=None,
    fields=None,
    order_by=None,
    limit=None,
    offset=None,
):
    try:
        print("Inside get_access_group_members tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        rows = await get_access_group_members(
            conn=db_conn,
            filters=filters,
            fields=fields,
            order_by=order_by,
            limit=limit,
            offset=offset,
        )
        return ToolResult(success=True, result=rows)
    except Exception as e:
        print("Error in get_access_group_members_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="GET_ACCESS_GROUP_MEMBERS_ERROR")

get_access_group_members_tool = tool(
    "get_access_group_members",
    runnable=get_access_group_members_wrapper,
    description="Get members for an access group within the tenant",
    args_schema=GetAccessGroupMembersInput,
)


# -- Create / Get Access Group Method Tools -------------------------------


class CreateAccessGroupMethodInput(BaseModel):
    tenant_id: Optional[int] = None
    access_group_id: int
    access_method_id: int
    added_by: int


async def create_access_group_method_wrapper(
    runtime_context: ToolRuntime,
    access_group_id: int,
    access_method_id: int,
    added_by: int,
    tenant_id: Optional[int] = None,
):
    try:
        print("Inside create_access_group_method tool wrapper")
        runtime_tenant = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if runtime_tenant is None and tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context and not provided as arg")
        tenant = tenant_id or runtime_tenant
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        await create_access_group_method(
            conn=db_conn,
            tenant_id=tenant,
            access_group_id=access_group_id,
            access_method_id=access_method_id,
            added_by=added_by,
        )
        return ToolResult(success=True, result={"access_group_id": access_group_id, "access_method_id": access_method_id})
    except Exception as e:
        print("Error in create_access_group_method_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="CREATE_ACCESS_GROUP_METHOD_ERROR")


create_access_group_method_tool = tool(
    "create_access_group_method",
    runnable=create_access_group_method_wrapper,
    description="Associate an access method with an access group within the tenant",
    args_schema=CreateAccessGroupMethodInput,
)


class GetAccessGroupMethodsInput(BaseModel):
    """Input schema for get_access_group_methods tool."""
    filters: Optional[dict[str, Any]] = Field(
        default=None,
        description="Filter criteria for access group methods. Use format: {'field__operator': value}. "
                    "Available fields: id, tenant_id, access_group_id, access_method_id, added_by, added_at. "
                    "Available operators: eq, ne, lt, lte, gt, gte, like, ilike, in, not_in, between, is, is_not. "
                    "Example: {'access_group_id__eq': 1, 'access_method_id__in': [1, 2, 3]}"
    )
    fields: Optional[list[str]] = Field(
        default=None,
        description="Specific fields to retrieve. Available fields: id, tenant_id, access_group_id, access_method_id, added_by, added_at. If not specified, all fields are returned."
    )
    order_by: Optional[list[tuple[str, str] | str]] = Field(
        default=None,
        description="Order results by specified fields. Format: [('field_name', 'ASC'), ('field_name', 'DESC')] or ['field_name', '-field_name']. "
                    "Example: [('added_at', 'DESC'), ('access_method_id', 'ASC')]"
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


async def get_access_group_methods_wrapper(
    runtime_context: ToolRuntime,
    filters=None,
    fields=None,
    order_by=None,
    limit=None,
    offset=None,
):
    try:
        print("Inside get_access_group_methods tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        rows = await get_access_group_methods(
            conn=db_conn,
            filters=filters,
            fields=fields,
            order_by=order_by,
            limit=limit,
            offset=offset,
        )
        return ToolResult(success=True, result=rows)
    except Exception as e:
        print("Error in get_access_group_methods_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="GET_ACCESS_GROUP_METHODS_ERROR")


get_access_group_methods_tool = tool(
    "get_access_group_methods",
    runnable=get_access_group_methods_wrapper,
    description="Get access methods associated with access groups within the tenant",
    args_schema=GetAccessGroupMethodsInput,
)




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
    try:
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

        users = await get_users(
            conn = db_conn,
            filters=filters,
            fields=fields,
            order_by=order_by,
            limit=limit,
            offset=offset,
        )
        return ToolResult(success=True, result=users)
    except Exception as e:
        print("Error in get_users_wrapper:", str(e))
        return ToolResult(success=True, result=[], error=str(e), error_code="GET_USERS_ERROR")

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
    try:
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
        
        return ToolResult(success=True, result={"user_id": user_id, "email": email, "status": "created"})
    except Exception as e:
        print("Error in create_user_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="CREATE_USER_ERROR")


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
    try:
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
        
        gateways = await get_gateways(
            conn=db_conn,
            filters=filters,
            fields=fields,
            order_by=order_by,
            limit=limit,
            offset=offset,
        )
        return ToolResult(success=True, result=gateways)
    except Exception as e:
        print("Error in get_gateways_wrapper:", str(e))
        return ToolResult(success=False, result=[], error=str(e), error_code="GET_GATEWAYS_ERROR")


get_gateways_tool = tool(
    "get_gateways",
    runnable=get_gateways_wrapper,
    description="Retrieve gateways from the database with optional filtering, field selection, sorting, and pagination. Returns a list of gateway records.",
    args_schema=GetGatewaysInput
)

# -- Update User Tool ------------------------------------------------------


class UpdateUserInput(BaseModel):
    """Input schema for update_user tool."""
    data: dict[str, Any] = Field(
        description="Fields to update for the user. Use keys from users table."
    )
    filters: Optional[dict[str, Any]] = Field(
        default=None,
        description="Filter criteria to select users to update. Use format: {'field__operator': value}."
    )


async def update_user_wrapper(
    runtime_context: ToolRuntime,
    data: dict[str, Any],
    filters=None,
):
    try:
        print("Inside update_user tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        # Prepare filters and ensure tenant scope
        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        # Normalize enum-like values for role/status if present
        if "role" in data and isinstance(data["role"], Enum):
            data["role"] = data["role"].value
        if "status" in data and isinstance(data["status"], Enum):
            data["status"] = data["status"].value

        await update_user(conn=db_conn, data=data, filters=filters)
        return ToolResult(success=True, result={"updated": True})
    except Exception as e:
        print("Error in update_user_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="UPDATE_USER_ERROR")


update_user_tool = tool(
    "update_user",
    runnable=update_user_wrapper,
    description="Update user records within current tenant. Provide `data` and `filters`.",
    args_schema=UpdateUserInput,
)


# -- Update Gateway Tool ---------------------------------------------------


class UpdateGatewayInput(BaseModel):
    """Input schema for update_gateway tool."""
    data: dict[str, Any] = Field(
        description="Fields to update for the gateway. Use keys from gateways table."
    )
    filters: Optional[dict[str, Any]] = Field(
        default=None,
        description="Filter criteria to select gateways to update. Use format: {'field__operator': value}."
    )


async def update_gateway_wrapper(
    runtime_context: ToolRuntime,
    data: dict[str, Any],
    filters=None,
):
    try:
        print("Inside update_gateway tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        # Prepare filters and ensure tenant scope
        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        await update_gateway(conn=db_conn, data=data, filters=filters)
        return ToolResult(success=True, result={"updated": True})
    except Exception as e:
        print("Error in update_gateway_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="UPDATE_GATEWAY_ERROR")


update_gateway_tool = tool(
    "update_gateway",
    runnable=update_gateway_wrapper,
    description="Update gateway records within current tenant. Provide `data` and `filters`.",
    args_schema=UpdateGatewayInput,
)


# -- Update Device Tool ----------------------------------------------------


class UpdateDeviceInput(BaseModel):
    """Input schema for update_device tool."""
    data: dict[str, Any] = Field(
        description="Fields to update for the device. Use keys from devices table."
    )
    filters: Optional[dict[str, Any]] = Field(
        default=None,
        description="Filter criteria to select devices to update. Use format: {'field__operator': value}."
    )


async def update_device_wrapper(
    runtime_context: ToolRuntime,
    data: dict[str, Any],
    filters=None,
):
    try:
        print("Inside update_device tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        await update_device(conn=db_conn, data=data, filters=filters)
        return ToolResult(success=True, result={"updated": True})
    except Exception as e:
        print("Error in update_device_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="UPDATE_DEVICE_ERROR")


update_device_tool = tool(
    "update_device",
    runnable=update_device_wrapper,
    description="Update device records within current tenant. Provide `data` and `filters`.",
    args_schema=UpdateDeviceInput,
)


# -- Create Device Tool ----------------------------------------------------


class CreateDeviceInput(BaseModel):
    tenant_id: Optional[int] = None
    gateway_id: int
    name: str
    ip_address: Optional[str] = None
    status: Optional[str] = "unknown"


async def create_device_wrapper(
    runtime_context: ToolRuntime,
    gateway_id: int,
    name: str,
    ip_address: Optional[str] = None,
    status: Optional[str] = "unknown",
    tenant_id: Optional[int] = None,
):
    try:
        print("Inside create_device tool wrapper")
        runtime_tenant = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if runtime_tenant is None and tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context and not provided as arg")
        tenant = tenant_id or runtime_tenant
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        device_id = await create_device(
            conn=db_conn,
            tenant_id=tenant,
            gateway_id=gateway_id,
            name=name,
            ip_address=ip_address,
            status=status,
        )
        return ToolResult(success=True, result={"device_id": device_id})
    except Exception as e:
        print("Error in create_device_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="CREATE_DEVICE_ERROR")


create_device_tool = tool(
    "create_device",
    runnable=create_device_wrapper,
    description="Create a new device in the current tenant (or supply tenant_id).",
    args_schema=CreateDeviceInput,
)


# -- Get Devices Tool ------------------------------------------------------


class GetDevicesInput(BaseModel):
    """Input schema for get_devices tool."""
    filters: Optional[dict[str, Any]] = Field(
        default=None,
        description="Filter criteria for devices. Use format: {'field__operator': value}. "
                    "Available fields: id, tenant_id, gateway_id, name, ip_address, status, created_at, updated_at. "
                    "Available operators: eq, ne, lt, lte, gt, gte, like, ilike, in, not_in, between, is, is_not. "
                    "Example: {'gateway_id__eq': 1, 'status__eq': 'unknown', 'name__like': '%device%'}"
    )
    fields: Optional[list[str]] = Field(
        default=None,
        description="Specific fields to retrieve. Available fields: id, tenant_id, gateway_id, name, ip_address, status, created_at, updated_at. If not specified, all fields are returned."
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


async def get_devices_wrapper(
    runtime_context: ToolRuntime,
    filters=None,
    fields=None,
    order_by=None,
    limit=None,
    offset=None,
):
    try:
        print("Inside get_devices tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        if fields is not None:
            fields = [f for f in fields]

        rows = await get_devices(
            conn=db_conn,
            filters=filters,
            fields=fields,
            order_by=order_by,
            limit=limit,
            offset=offset,
        )
        return ToolResult(success=True, result=rows)
    except Exception as e:
        print("Error in get_devices_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="GET_DEVICES_ERROR")


get_devices_tool = tool(
    "get_devices",
    runnable=get_devices_wrapper,
    description="Retrieve devices for the current tenant with optional filters.",
    args_schema=GetDevicesInput,
)



# -- Update Access Method Tool ---------------------------------------------


class UpdateAccessMethodInput(BaseModel):
    """Input schema for update_access_method tool."""
    data: dict[str, Any] = Field(
        description="Fields to update for the access method. Use keys from access_methods table."
    )
    filters: Optional[dict[str, Any]] = Field(
        default=None,
        description="Filter criteria to select access methods to update. Use format: {'field__operator': value}."
    )


async def update_access_method_wrapper(
    runtime_context: ToolRuntime,
    data: dict[str, Any],
    filters=None,
):
    try:
        print("Inside update_access_method tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        await update_access_method(conn=db_conn, data=data, filters=filters)
        return ToolResult(success=True, result={"updated": True})
    except Exception as e:
        print("Error in update_access_method_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="UPDATE_ACCESS_METHOD_ERROR")


update_access_method_tool = tool(
    "update_access_method",
    runnable=update_access_method_wrapper,
    description="Update access method records within current tenant. Provide `data` and `filters`.",
    args_schema=UpdateAccessMethodInput,
)


# -- Create Access Method Tool --------------------------------------------


class CreateAccessMethodInput(BaseModel):
    tenant_id: Optional[int] = None
    device_id: int
    name: str
    method_type: str
    status: Optional[str] = "enabled"


async def create_access_method_wrapper(
    runtime_context: ToolRuntime,
    device_id: int,
    name: str,
    method_type: str,
    status: Optional[str] = "enabled",
    tenant_id: Optional[int] = None,
):
    try:
        print("Inside create_access_method tool wrapper")
        runtime_tenant = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if runtime_tenant is None and tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context and not provided as arg")
        tenant = tenant_id or runtime_tenant
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        method_id = await create_access_method(
            conn=db_conn,
            tenant_id=tenant,
            device_id=device_id,
            name=name,
            method_type=method_type,
            status=status,
        )
        return ToolResult(success=True, result={"access_method_id": method_id})
    except Exception as e:
        print("Error in create_access_method_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="CREATE_ACCESS_METHOD_ERROR")


create_access_method_tool = tool(
    "create_access_method",
    runnable=create_access_method_wrapper,
    description="Create an access method for a device within the tenant.",
    args_schema=CreateAccessMethodInput,
)


# -- Get Access Methods Tool ----------------------------------------------


class GetAccessMethodsInput(BaseModel):
    """Input schema for get_access_methods tool."""
    filters: Optional[dict[str, Any]] = Field(
        default=None,
        description="Filter criteria for access methods. Use format: {'field__operator': value}. "
                    "Available fields: id, tenant_id, device_id, name, method_type, status, created_at, updated_at. "
                    "Available operators: eq, ne, lt, lte, gt, gte, like, ilike, in, not_in, between, is, is_not. "
                    "Example: {'device_id__eq': 1, 'method_type__in': ['ssh', 'rdp'], 'status__eq': 'enabled'}"
    )
    fields: Optional[list[str]] = Field(
        default=None,
        description="Specific fields to retrieve. Available fields: id, tenant_id, device_id, name, method_type, status, created_at, updated_at. If not specified, all fields are returned."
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


async def get_access_methods_wrapper(
    runtime_context: ToolRuntime,
    filters=None,
    fields=None,
    order_by=None,
    limit=None,
    offset=None,
):
    try:
        print("Inside get_access_methods tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        rows = await get_access_methods(
            conn=db_conn,
            filters=filters,
            fields=fields,
            order_by=order_by,
            limit=limit,
            offset=offset,
        )
        return ToolResult(success=True, result=rows)
    except Exception as e:
        print("Error in get_access_methods_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="GET_ACCESS_METHODS_ERROR")


get_access_methods_tool = tool(
    "get_access_methods",
    runnable=get_access_methods_wrapper,
    description="Retrieve access methods for the current tenant with optional filters.",
    args_schema=GetAccessMethodsInput,
)



# -- Update Access Method Detail Tools (SSH / RDP / Webapp) -----------------


class UpdateAccessMethodSSHInput(BaseModel):
    data: dict[str, Any] = Field(description="Fields to update for access_method_ssh table")
    filters: Optional[dict[str, Any]] = Field(default=None, description="Filters to select rows to update")


async def update_access_method_ssh_wrapper(
    runtime_context: ToolRuntime,
    data: dict[str, Any],
    filters=None,
):
    try:
        print("Inside update_access_method_ssh tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        await update_access_method_ssh(conn=db_conn, data=data, filters=filters)
        return ToolResult(success=True, result={"updated": True})
    except Exception as e:
        print("Error in update_access_method_ssh_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="UPDATE_AM_SSH_ERROR")


update_access_method_ssh_tool = tool(
    "update_access_method_ssh",
    runnable=update_access_method_ssh_wrapper,
    description="Update records in access_method_ssh for current tenant",
    args_schema=UpdateAccessMethodSSHInput,
)


# -- Create / Get Access Method SSH ---------------------------------------


class CreateAccessMethodSSHInput(BaseModel):
    tenant_id: Optional[int] = None
    access_method_id: int
    username: str
    password: str


async def create_access_method_ssh_wrapper(
    runtime_context: ToolRuntime,
    access_method_id: int,
    username: str,
    password: str,
    tenant_id: Optional[int] = None,
):
    try:
        print("Inside create_access_method_ssh tool wrapper")
        runtime_tenant = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if runtime_tenant is None and tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context and not provided as arg")
        tenant = tenant_id or runtime_tenant
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        await create_access_method_ssh(
            conn=db_conn,
            tenant_id=tenant,
            access_method_id=access_method_id,
            username=username,
            password=password,
        )
        return ToolResult(success=True, result={"access_method_id": access_method_id})
    except Exception as e:
        print("Error in create_access_method_ssh_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="CREATE_AM_SSH_ERROR")


create_access_method_ssh_tool = tool(
    "create_access_method_ssh",
    runnable=create_access_method_ssh_wrapper,
    description="Create access_method_ssh record for the tenant",
    args_schema=CreateAccessMethodSSHInput,
)


class GetAccessMethodSSHInput(BaseModel):
    """Input schema for get_access_method_ssh tool."""
    filters: Optional[dict[str, Any]] = Field(
        default=None,
        description="Filter criteria for SSH access methods. Use format: {'field__operator': value}. "
                    "Available fields: id, tenant_id, access_method_id, username, password, created_at, updated_at. "
                    "Available operators: eq, ne, lt, lte, gt, gte, like, ilike, in, not_in, between, is, is_not. "
                    "Example: {'access_method_id__eq': 1, 'username__like': '%admin%'}"
    )
    fields: Optional[list[str]] = Field(
        default=None,
        description="Specific fields to retrieve. Available fields: id, tenant_id, access_method_id, username, password, created_at, updated_at. If not specified, all fields are returned."
    )
    order_by: Optional[list[tuple[str, str] | str]] = Field(
        default=None,
        description="Order results by specified fields. Format: [('field_name', 'ASC'), ('field_name', 'DESC')] or ['field_name', '-field_name']. "
                    "Example: [('created_at', 'DESC'), ('username', 'ASC')]"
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


async def get_access_method_ssh_wrapper(
    runtime_context: ToolRuntime,
    filters=None,
    fields=None,
    order_by=None,
    limit=None,
    offset=None,
):
    try:
        print("Inside get_access_method_ssh tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        rows = await get_access_method_ssh(
            conn=db_conn,
            filters=filters,
            fields=fields,
            order_by=order_by,
            limit=limit,
            offset=offset,
        )
        return ToolResult(success=True, result=rows)
    except Exception as e:
        print("Error in get_access_method_ssh_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="GET_AM_SSH_ERROR")


get_access_method_ssh_tool = tool(
    "get_access_method_ssh",
    runnable=get_access_method_ssh_wrapper,
    description="Get access_method_ssh records for the tenant",
    args_schema=GetAccessMethodSSHInput,
)



class UpdateAccessMethodRDPInput(BaseModel):
    data: dict[str, Any] = Field(description="Fields to update for access_method_rdp table")
    filters: Optional[dict[str, Any]] = Field(default=None, description="Filters to select rows to update")


async def update_access_method_rdp_wrapper(
    runtime_context: ToolRuntime,
    data: dict[str, Any],
    filters=None,
):
    try:
        print("Inside update_access_method_rdp tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        await update_access_method_rdp(conn=db_conn, data=data, filters=filters)
        return ToolResult(success=True, result={"updated": True})
    except Exception as e:
        print("Error in update_access_method_rdp_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="UPDATE_AM_RDP_ERROR")


update_access_method_rdp_tool = tool(
    "update_access_method_rdp",
    runnable=update_access_method_rdp_wrapper,
    description="Update records in access_method_rdp for current tenant",
    args_schema=UpdateAccessMethodRDPInput,
)


# -- Create / Get Access Method RDP ---------------------------------------


class CreateAccessMethodRDPInput(BaseModel):
    tenant_id: Optional[int] = None
    access_method_id: int
    port: int
    username: str
    password: str


async def create_access_method_rdp_wrapper(
    runtime_context: ToolRuntime,
    access_method_id: int,
    port: int,
    username: str,
    password: str,
    tenant_id: Optional[int] = None,
):
    try:
        print("Inside create_access_method_rdp tool wrapper")
        runtime_tenant = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if runtime_tenant is None and tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context and not provided as arg")
        tenant = tenant_id or runtime_tenant
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        await create_access_method_rdp(
            conn=db_conn,
            tenant_id=tenant,
            access_method_id=access_method_id,
            port=port,
            username=username,
            password=password,
        )
        return ToolResult(success=True, result={"access_method_id": access_method_id})
    except Exception as e:
        print("Error in create_access_method_rdp_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="CREATE_AM_RDP_ERROR")


create_access_method_rdp_tool = tool(
    "create_access_method_rdp",
    runnable=create_access_method_rdp_wrapper,
    description="Create access_method_rdp record for the tenant",
    args_schema=CreateAccessMethodRDPInput,
)


class GetAccessMethodRDPInput(BaseModel):
    """Input schema for get_access_method_rdp tool."""
    filters: Optional[dict[str, Any]] = Field(
        default=None,
        description="Filter criteria for RDP access methods. Use format: {'field__operator': value}. "
                    "Available fields: id, tenant_id, access_method_id, port, username, password, created_at, updated_at. "
                    "Available operators: eq, ne, lt, lte, gt, gte, like, ilike, in, not_in, between, is, is_not. "
                    "Example: {'access_method_id__eq': 1, 'port__eq': 3389, 'username__like': '%admin%'}"
    )
    fields: Optional[list[str]] = Field(
        default=None,
        description="Specific fields to retrieve. Available fields: id, tenant_id, access_method_id, port, username, password, created_at, updated_at. If not specified, all fields are returned."
    )
    order_by: Optional[list[tuple[str, str] | str]] = Field(
        default=None,
        description="Order results by specified fields. Format: [('field_name', 'ASC'), ('field_name', 'DESC')] or ['field_name', '-field_name']. "
                    "Example: [('created_at', 'DESC'), ('username', 'ASC')]"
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


async def get_access_method_rdp_wrapper(
    runtime_context: ToolRuntime,
    filters=None,
    fields=None,
    order_by=None,
    limit=None,
    offset=None,
):
    try:
        print("Inside get_access_method_rdp tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        rows = await get_access_method_rdp(
            conn=db_conn,
            filters=filters,
            fields=fields,
            order_by=order_by,
            limit=limit,
            offset=offset,
        )
        return ToolResult(success=True, result=rows)
    except Exception as e:
        print("Error in get_access_method_rdp_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="GET_AM_RDP_ERROR")


get_access_method_rdp_tool = tool(
    "get_access_method_rdp",
    runnable=get_access_method_rdp_wrapper,
    description="Get access_method_rdp records for the tenant",
    args_schema=GetAccessMethodRDPInput,
)



class UpdateAccessMethodWebappInput(BaseModel):
    data: dict[str, Any] = Field(description="Fields to update for access_method_webapp table")
    filters: Optional[dict[str, Any]] = Field(default=None, description="Filters to select rows to update")


async def update_access_method_webapp_wrapper(
    runtime_context: ToolRuntime,
    data: dict[str, Any],
    filters=None,
):
    try:
        print("Inside update_access_method_webapp tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        await update_access_method_webapp(conn=db_conn, data=data, filters=filters)
        return ToolResult(success=True, result={"updated": True})
    except Exception as e:
        print("Error in update_access_method_webapp_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="UPDATE_AM_WEBAPP_ERROR")


update_access_method_webapp_tool = tool(
    "update_access_method_webapp",
    runnable=update_access_method_webapp_wrapper,
    description="Update records in access_method_webapp for current tenant",
    args_schema=UpdateAccessMethodWebappInput,
)


# -- Create / Get Access Method Webapp ------------------------------------


class CreateAccessMethodWebappInput(BaseModel):
    tenant_id: Optional[int] = None
    access_method_id: int
    path: str


async def create_access_method_webapp_wrapper(
    runtime_context: ToolRuntime,
    access_method_id: int,
    path: str,
    tenant_id: Optional[int] = None,
):
    try:
        print("Inside create_access_method_webapp tool wrapper")
        runtime_tenant = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if runtime_tenant is None and tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context and not provided as arg")
        tenant = tenant_id or runtime_tenant
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        await create_access_method_webapp(
            conn=db_conn,
            tenant_id=tenant,
            access_method_id=access_method_id,
            path=path,
        )
        return ToolResult(success=True, result={"access_method_id": access_method_id})
    except Exception as e:
        print("Error in create_access_method_webapp_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="CREATE_AM_WEBAPP_ERROR")


create_access_method_webapp_tool = tool(
    "create_access_method_webapp",
    runnable=create_access_method_webapp_wrapper,
    description="Create access_method_webapp record for the tenant",
    args_schema=CreateAccessMethodWebappInput,
)


class GetAccessMethodWebappInput(BaseModel):
    """Input schema for get_access_method_webapp tool."""
    filters: Optional[dict[str, Any]] = Field(
        default=None,
        description="Filter criteria for webapp access methods. Use format: {'field__operator': value}. "
                    "Available fields: id, tenant_id, access_method_id, path, created_at, updated_at. "
                    "Available operators: eq, ne, lt, lte, gt, gte, like, ilike, in, not_in, between, is, is_not. "
                    "Example: {'access_method_id__eq': 1, 'path__like': '%api%'}"
    )
    fields: Optional[list[str]] = Field(
        default=None,
        description="Specific fields to retrieve. Available fields: id, tenant_id, access_method_id, path, created_at, updated_at. If not specified, all fields are returned."
    )
    order_by: Optional[list[tuple[str, str] | str]] = Field(
        default=None,
        description="Order results by specified fields. Format: [('field_name', 'ASC'), ('field_name', 'DESC')] or ['field_name', '-field_name']. "
                    "Example: [('created_at', 'DESC'), ('path', 'ASC')]"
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


async def get_access_method_webapp_wrapper(
    runtime_context: ToolRuntime,
    filters=None,
    fields=None,
    order_by=None,
    limit=None,
    offset=None,
):
    try:
        print("Inside get_access_method_webapp tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        rows = await get_access_method_webapp(
            conn=db_conn,
            filters=filters,
            fields=fields,
            order_by=order_by,
            limit=limit,
            offset=offset,
        )
        return ToolResult(success=True, result=rows)
    except Exception as e:
        print("Error in get_access_method_webapp_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="GET_AM_WEBAPP_ERROR")


get_access_method_webapp_tool = tool(
    "get_access_method_webapp",
    runnable=get_access_method_webapp_wrapper,
    description="Get access_method_webapp records for the tenant",
    args_schema=GetAccessMethodWebappInput,
)



# -- Update Access Group Tool ----------------------------------------------


class UpdateAccessGroupInput(BaseModel):
    """Input schema for update_access_group tool."""
    data: dict[str, Any] = Field(
        description="Fields to update for the access group. Use keys from access_groups table."
    )
    filters: Optional[dict[str, Any]] = Field(
        default=None,
        description="Filter criteria to select access groups to update. Use format: {'field__operator': value}."
    )


async def update_access_group_wrapper(
    runtime_context: ToolRuntime,
    data: dict[str, Any],
    filters=None,
):
    try:
        print("Inside update_access_group tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        await update_access_group(conn=db_conn, data=data, filters=filters)
        return ToolResult(success=True, result={"updated": True})
    except Exception as e:
        print("Error in update_access_group_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="UPDATE_ACCESS_GROUP_ERROR")


update_access_group_tool = tool(
    "update_access_group",
    runnable=update_access_group_wrapper,
    description="Update access group records within current tenant. Provide `data` and `filters`.",
    args_schema=UpdateAccessGroupInput,
)


# -- Create / Get Access Group Tools --------------------------------------


class CreateAccessGroupInput(BaseModel):
    tenant_id: Optional[int] = None
    name: str
    description: Optional[str] = None
    created_by: int
    is_active: Optional[bool] = True


async def create_access_group_wrapper(
    runtime_context: ToolRuntime,
    name: str,
    created_by: int,
    description: Optional[str] = None,
    is_active: Optional[bool] = True,
    tenant_id: Optional[int] = None,
):
    try:
        print("Inside create_access_group tool wrapper")
        runtime_tenant = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if runtime_tenant is None and tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context and not provided as arg")
        tenant = tenant_id or runtime_tenant
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        group_id = await create_access_group(
            conn=db_conn,
            tenant_id=tenant,
            name=name,
            description=description,
            created_by=created_by,
            is_active=is_active,
        )
        return ToolResult(success=True, result={"access_group_id": group_id})
    except Exception as e:
        print("Error in create_access_group_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="CREATE_ACCESS_GROUP_ERROR")


create_access_group_tool = tool(
    "create_access_group",
    runnable=create_access_group_wrapper,
    description="Create an access group within the tenant",
    args_schema=CreateAccessGroupInput,
)


class GetAccessGroupsInput(BaseModel):
    """Input schema for get_access_groups tool."""
    filters: Optional[dict[str, Any]] = Field(
        default=None,
        description="Filter criteria for access groups. Use format: {'field__operator': value}. "
                    "Available fields: id, tenant_id, name, description, created_by, is_active, created_at, updated_at. "
                    "Available operators: eq, ne, lt, lte, gt, gte, like, ilike, in, not_in, between, is, is_not. "
                    "Example: {'is_active__eq': True, 'name__like': '%group%'}"
    )
    fields: Optional[list[str]] = Field(
        default=None,
        description="Specific fields to retrieve. Available fields: id, tenant_id, name, description, created_by, is_active, created_at, updated_at. If not specified, all fields are returned."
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


async def get_access_groups_wrapper(
    runtime_context: ToolRuntime,
    filters=None,
    fields=None,
    order_by=None,
    limit=None,
    offset=None,
):
    try:
        print("Inside get_access_groups tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        rows = await get_access_groups(
            conn=db_conn,
            filters=filters,
            fields=fields,
            order_by=order_by,
            limit=limit,
            offset=offset,
        )
        return ToolResult(success=True, result=rows)
    except Exception as e:
        print("Error in get_access_groups_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="GET_ACCESS_GROUPS_ERROR")


get_access_groups_tool = tool(
    "get_access_groups",
    runnable=get_access_groups_wrapper,
    description="Retrieve access groups for the current tenant",
    args_schema=GetAccessGroupsInput,
)



# -- Update Session Tool ---------------------------------------------------


class UpdateSessionInput(BaseModel):
    """Input schema for update_session tool."""
    data: dict[str, Any] = Field(
        description="Fields to update for the session. Use keys from sessions table."
    )
    filters: Optional[dict[str, Any]] = Field(
        default=None,
        description="Filter criteria to select sessions to update. Use format: {'field__operator': value}."
    )


async def update_session_wrapper(
    runtime_context: ToolRuntime,
    data: dict[str, Any],
    filters=None,
):
    try:
        print("Inside update_session tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        await update_session(conn=db_conn, data=data, filters=filters)
        return ToolResult(success=True, result={"updated": True})
    except Exception as e:
        print("Error in update_session_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="UPDATE_SESSION_ERROR")


update_session_tool = tool(
    "update_session",
    runnable=update_session_wrapper,
    description="Update session records within current tenant. Provide `data` and `filters`.",
    args_schema=UpdateSessionInput,
)


# -- Create / Get Session Tools -------------------------------------------


class CreateSessionInput(BaseModel):
    tenant_id: Optional[int] = None
    user_id: int
    access_group_id: int
    access_method_id: int
    status: Optional[str] = "active"
    started_at: Optional[str] = None
    ended_at: Optional[str] = None
    started_from_ip: Optional[str] = None
    user_agent: Optional[str] = None
    termination_reason: Optional[str] = None


async def create_session_wrapper(
    runtime_context: ToolRuntime,
    user_id: int,
    access_group_id: int,
    access_method_id: int,
    status: Optional[str] = "active",
    started_at: Optional[str] = None,
    ended_at: Optional[str] = None,
    started_from_ip: Optional[str] = None,
    user_agent: Optional[str] = None,
    termination_reason: Optional[str] = None,
    tenant_id: Optional[int] = None,
):
    try:
        print("Inside create_session tool wrapper")
        runtime_tenant = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if runtime_tenant is None and tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context and not provided as arg")
        tenant = tenant_id or runtime_tenant
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        session_id = await create_session(
            conn=db_conn,
            tenant_id=tenant,
            user_id=user_id,
            access_group_id=access_group_id,
            access_method_id=access_method_id,
            status=status,
            started_at=started_at,
            ended_at=ended_at,
            started_from_ip=started_from_ip,
            user_agent=user_agent,
            termination_reason=termination_reason,
        )
        return ToolResult(success=True, result={"session_id": session_id})
    except Exception as e:
        print("Error in create_session_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="CREATE_SESSION_ERROR")


create_session_tool = tool(
    "create_session",
    runnable=create_session_wrapper,
    description="Create a session record within the tenant",
    args_schema=CreateSessionInput,
)


class GetSessionsInput(BaseModel):
    """Input schema for get_sessions tool."""
    filters: Optional[dict[str, Any]] = Field(
        default=None,
        description="Filter criteria for sessions. Use format: {'field__operator': value}. "
                    "Available fields: id, tenant_id, user_id, access_method_id, status, session_duration, started_at, ended_at, created_at, updated_at. "
                    "Available operators: eq, ne, lt, lte, gt, gte, like, ilike, in, not_in, between, is, is_not. "
                    "Example: {'user_id__eq': 1, 'status__eq': 'active', 'started_at__gte': '2024-01-01'}"
    )
    fields: Optional[list[str]] = Field(
        default=None,
        description="Specific fields to retrieve. Available fields: id, tenant_id, user_id, access_method_id, status, session_duration, started_at, ended_at, created_at, updated_at. If not specified, all fields are returned."
    )
    order_by: Optional[list[tuple[str, str] | str]] = Field(
        default=None,
        description="Order results by specified fields. Format: [('field_name', 'ASC'), ('field_name', 'DESC')] or ['field_name', '-field_name']. "
                    "Example: [('started_at', 'DESC'), ('user_id', 'ASC')]"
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


async def get_sessions_wrapper(
    runtime_context: ToolRuntime,
    filters=None,
    fields=None,
    order_by=None,
    limit=None,
    offset=None,
):
    try:
        print("Inside get_sessions tool wrapper")
        tenant_id = runtime_context.context.get("tenant_id")
        db_conn: AsyncConnection = runtime_context.context.get("db_connection")
        if tenant_id is None:
            raise ValueError("tenant_id missing in runtime_context")
        if db_conn is None:
            raise ValueError("db_connection missing in runtime_context")

        if filters is None:
            filters = {}
        else:
            filters = dict(filters)
        filters["tenant_id__eq"] = tenant_id

        rows = await get_sessions(
            conn=db_conn,
            filters=filters,
            fields=fields,
            order_by=order_by,
            limit=limit,
            offset=offset,
        )
        return ToolResult(success=True, result=rows)
    except Exception as e:
        print("Error in get_sessions_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="GET_SESSIONS_ERROR")


get_sessions_tool = tool(
    "get_sessions",
    runnable=get_sessions_wrapper,
    description="Retrieve sessions",
    args_schema=GetSessionsInput,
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
    try:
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
        
        return ToolResult(success=True, result={"gateway_id": gateway_id, "name": name, "status": "created"})
    except Exception as e:
        print("Error in create_gateway_wrapper:", str(e))
        return ToolResult(success=False, error=str(e), error_code="CREATE_GATEWAY_ERROR")


create_gateway_tool = tool(
    "create_gateway",
    runnable=create_gateway_wrapper,
    description="Create a new gateway in the system. Gateway will be automatically associated with the current tenant.",
    args_schema=CreateGatewayInput
)