from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union

from psycopg import AsyncConnection, sql

from app.db.utils import delete_query, insert_query, read_query 
from app.db.utils import delete_query, insert_query, read_query, update_query

TableName = str
ColumnName = str

TABLE_COLUMNS: Mapping[TableName, Sequence[ColumnName]] = {
    "tenants": ("name", "slug", "is_active", "created_at", "updated_at"),
    "users": (
        "tenant_id",
        "email",
        "display_name",
        "role",
        "status",
        "password",
        "blocked_by_user_id",
        "blocked_at",
        "block_reason",
        "created_at",
        "updated_at",
    ),
    "gateways": (
        "tenant_id",
        "name",
        "ip_address",
        "client_id",
        "status",
        "created_at",
        "updated_at",
    ),
    "devices": (
        "tenant_id",
        "gateway_id",
        "name",
        "ip_address",
        "status",
        "created_at",
        "updated_at",
    ),
    "access_methods": (
        "tenant_id",
        "device_id",
        "name",
        "type",
        "status",
        "created_at",
        "updated_at",
    ),
    "access_method_ssh": ("tenant_id", "access_method_id", "username", "password"),
    "access_method_rdp": (
        "tenant_id",
        "access_method_id",
        "port",
        "username",
        "password",
    ),
    "access_method_webapp": ("tenant_id", "access_method_id", "path"),
    "access_groups": (
        "tenant_id",
        "name",
        "description",
        "is_active",
        "created_by",
        "created_at",
        "updated_at",
    ),
    "access_group_members": (
        "tenant_id",
        "access_group_id",
        "user_id",
        "added_by",
        "added_at",
    ),
    "access_group_methods": (
        "tenant_id",
        "access_group_id",
        "access_method_id",
        "added_by",
        "added_at",
    ),
    "sessions": (
        "tenant_id",
        "user_id",
        "access_group_id",
        "access_method_id",
        "status",
        "started_at",
        "ended_at",
        "started_from_ip",
        "user_agent",
        "termination_reason",
    ),
}

TABLE_SEQUENCES: Mapping[TableName, str] = {
    "tenants": "tenants_id_seq",
    "users": "users_id_seq",
    "gateways": "gateways_id_seq",
    "devices": "devices_id_seq",
    "access_methods": "access_methods_id_seq",
    "access_groups": "access_groups_id_seq",
    "sessions": "sessions_id_seq",
}

RETURNING_COLUMNS: Mapping[TableName, Sequence[str]] = {
    table: ("id",) for table in TABLE_SEQUENCES
}

FilterValue = Any
FilterMapping = Mapping[str, FilterValue]
OrderByItem = Union[str, Tuple[str, str]]
RowDict = Dict[str, Any]

FILTER_OPERATORS: Mapping[str, str] = {
    "eq": "=",
    "ne": "!=",
    "lt": "<",
    "lte": "<=",
    "gt": ">",
    "gte": ">=",
    "like": "LIKE",
    "ilike": "ILIKE",
    "in": "IN",
    "not_in": "NOT IN",
    "between": "BETWEEN",
    "is": "IS",
    "is_not": "IS NOT",
}


# -- Helper utilities -------------------------------------------------------

def _format_identifier(conn: AsyncConnection, identifier: str) -> str:
    parts = identifier.split(".")
    if not all(part for part in parts):
        raise ValueError(f"Invalid identifier '{identifier}'")
    return ".".join(sql.Identifier(part).as_string(conn) for part in parts)


def _literal(conn: AsyncConnection, value: Any) -> str:
    return sql.Literal(value).as_string(conn)


def _parse_filter_key(raw_key: str) -> Tuple[str, str]:
    if "__" in raw_key:
        column, op_key = raw_key.split("__", 1)
    else:
        column, op_key = raw_key, "eq"
    if op_key not in FILTER_OPERATORS:
        raise ValueError(f"Unsupported filter operator '{op_key}'")
    return column, op_key


def _build_where_clause(conn: AsyncConnection, filters: Optional[FilterMapping]) -> str:
    if not filters:
        return ""
    clauses: List[str] = []
    for raw_key, value in filters.items():
        column, op_key = _parse_filter_key(raw_key)
        column_sql = _format_identifier(conn, column)
        op = FILTER_OPERATORS[op_key]
        if op_key in {"is", "is_not"}:
            if value is not None:
                raise ValueError("IS/IS NOT filters only accept None")
            clauses.append(f"{column_sql} {op} NULL")
        elif op_key in {"in", "not_in"}:
            if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
                raise ValueError("IN filters expect a sequence of values")
            literals = ", ".join(_literal(conn, item) for item in value)
            if not literals:
                clauses.append("FALSE")
            else:
                clauses.append(f"{column_sql} {op} ({literals})")
        elif op_key == "between":
            if not isinstance(value, Sequence) or len(value) != 2:
                raise ValueError("BETWEEN filters expect a 2-item sequence")
            lower, upper = value
            clauses.append(
                f"{column_sql} BETWEEN {_literal(conn, lower)} AND {_literal(conn, upper)}"
            )
        else:
            clauses.append(f"{column_sql} {op} {_literal(conn, value)}")
    return " AND ".join(clauses)


def _build_order_by_clause(conn: AsyncConnection, order_by: Optional[Sequence[OrderByItem]]) -> str:
    if not order_by:
        return ""
    items: List[str] = []
    for item in order_by:
        column: str
        direction: str
        if isinstance(item, tuple):
            if len(item) != 2:
                raise ValueError("Order-by tuple must be (column, direction)")
            column, direction = item
        else:
            column = item
            direction = "DESC" if column.startswith("-") else "ASC"
            if column.startswith("-"):
                column = column[1:]
        direction_upper = direction.upper()
        if direction_upper not in {"ASC", "DESC"}:
            raise ValueError("Direction must be 'ASC' or 'DESC'")
        items.append(f"{_format_identifier(conn, column)} {direction_upper}")
    return ", ".join(items)


def _validate_columns(table: TableName, data: Mapping[str, Any]) -> None:
    allowed = set(TABLE_COLUMNS[table])
    invalid = [column for column in data if column not in allowed]
    if invalid:
        raise ValueError(f"Unsupported columns for {table}: {', '.join(invalid)}")


def _build_insert_query(
    conn: AsyncConnection,
    table: TableName,
    data: Mapping[str, Any],
    returning_columns: Optional[Sequence[str]] = None,
) -> str:
    if not data:
        raise ValueError("Insert payload cannot be empty")
    _validate_columns(table, data)
    table_sql = _format_identifier(conn, table)
    column_sql = ", ".join(_format_identifier(conn, column) for column in data.keys())
    value_sql = ", ".join(_literal(conn, value) for value in data.values())
    returning = ""
    if returning_columns:
        returning_list = ", ".join(_format_identifier(conn, col) for col in returning_columns)
        returning = f" RETURNING {returning_list}"
    return f"INSERT INTO {table_sql} ({column_sql}) VALUES ({value_sql}){returning};"


def _build_select_query(
    conn: AsyncConnection,
    table: TableName,
    fields: Optional[Sequence[str]] = None,
    filters: Optional[FilterMapping] = None,
    order_by: Optional[Sequence[OrderByItem]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> str:
    table_sql = _format_identifier(conn, table)
    select_sql = ", ".join(_format_identifier(conn, field) for field in fields) if fields else "*"
    where_clause = _build_where_clause(conn, filters)
    order_clause = _build_order_by_clause(conn, order_by)
    query = f"SELECT {select_sql} FROM {table_sql}"
    if where_clause:
        query += f" WHERE {where_clause}"
    if order_clause:
        query += f" ORDER BY {order_clause}"
    if limit is not None:
        if limit <= 0:
            raise ValueError("LIMIT must be positive")
        query += f" LIMIT {int(limit)}"
    if offset is not None:
        if offset < 0:
            raise ValueError("OFFSET cannot be negative")
        query += f" OFFSET {int(offset)}"
    return f"{query};"


def _build_delete_query(
    conn: AsyncConnection,
    table: TableName,
    filters: FilterMapping,
) -> str:
    if not filters:
        raise ValueError("Delete operations require at least one filter")
    table_sql = _format_identifier(conn, table)
    where_clause = _build_where_clause(conn, filters)
    if not where_clause:
        raise ValueError("Delete operations require at least one filter")
    return f"DELETE FROM {table_sql} WHERE {where_clause};"


def _build_update_query(
    conn: AsyncConnection,
    table: TableName,
    data: Mapping[str, Any],
    filters: FilterMapping,
) -> str:
    if not data:
        raise ValueError("Update payload cannot be empty")
    if not filters:
        raise ValueError("Update operations require at least one filter")
    _validate_columns(table, data)
    table_sql = _format_identifier(conn, table)
    set_clauses = ", ".join(
        f"{_format_identifier(conn, column)} = {_literal(conn, value)}"
        for column, value in data.items()
    )
    where_clause = _build_where_clause(conn, filters)
    if not where_clause:
        raise ValueError("Update operations require at least one filter")
    return f"UPDATE {table_sql} SET {set_clauses} WHERE {where_clause};"


def _validate_sequence(sequence_name: Optional[str]) -> None:
    if sequence_name is None:
        return
    if sequence_name not in TABLE_SEQUENCES.values():
        raise ValueError(f"Unknown sequence '{sequence_name}'")


async def _fetch_sequence_value(conn: AsyncConnection, sequence_name: str) -> int:
    _validate_sequence(sequence_name)
    query = f"SELECT currval({_literal(conn, sequence_name)}) AS id;"
    rows = await read_query(conn, query)
    if not rows:
        raise RuntimeError(f"Failed to fetch value for sequence '{sequence_name}'")
    return rows[0][0]


async def _insert_record(
    conn: AsyncConnection,
    table: TableName,
    data: Mapping[str, Any],
    *,
    returning_columns: Optional[Sequence[str]] = None,
    sequence_name: Optional[str] = None,
) -> Optional[int]:
    try:
        query = _build_insert_query(conn, table, data, returning_columns)
        await insert_query(conn, query)
        if sequence_name:
            return await _fetch_sequence_value(conn, sequence_name)
        if returning_columns:
            values = tuple(data.get(column) for column in returning_columns)
            if len(values) == 1:
                return values[0]
        return 101
    except Exception as e:
        raise RuntimeError(f"Failed to insert record into {table}: {e}")


async def _select_records(
    conn: AsyncConnection,
    table: TableName,
    *,
    fields: Optional[Sequence[str]] = None,
    filters: Optional[FilterMapping] = None,
    order_by: Optional[Sequence[OrderByItem]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> List[RowDict]:
    try:
        if fields:
            effective_fields: Sequence[str] = list(fields)
        else:
            base_fields = list(TABLE_COLUMNS[table])
            if table in TABLE_SEQUENCES:
                effective_fields = ["id", *base_fields]
            else:
                effective_fields = base_fields
        query = _build_select_query(
            conn,
            table,
            effective_fields,
            filters,
            order_by,
            limit,
            offset,
        )
        rows = await read_query(conn, query)
        return [dict(zip(effective_fields, row)) for row in rows]
    except Exception as e:
        raise RuntimeError(f"Failed to select records from {table}: {e}")


async def _delete_records(
    conn: AsyncConnection,
    table: TableName,
    *,
    filters: FilterMapping,
) -> None:
    try:
        query = _build_delete_query(conn, table, filters)
        await delete_query(conn, query)
    except Exception as e:
        raise RuntimeError(f"Failed to delete records from {table}: {e}")


async def _update_records(
    conn: AsyncConnection,
    table: TableName,
    data: Mapping[str, Any],
    *,
    filters: FilterMapping,
) -> None:
    try:
        query = _build_update_query(conn, table, data, filters)
        await update_query(conn, query)
    except Exception as e:
        raise RuntimeError(f"Failed to update records in {table}: {e}")


# -- Tenants ----------------------------------------------------------------

async def create_tenant(
    conn: AsyncConnection,
    *,
    name: str,
    slug: str,
    is_active: bool = True,
) -> int:
    data = {"name": name, "slug": slug, "is_active": is_active}
    tenant_id = await _insert_record(
        conn,
        "tenants",
        data,
        returning_columns=RETURNING_COLUMNS["tenants"],
        sequence_name=TABLE_SEQUENCES["tenants"],
    )
    if tenant_id is None:
        raise RuntimeError("Failed to obtain tenant id")
    return tenant_id


async def get_tenants(
    conn: AsyncConnection,
    *,
    filters: Optional[FilterMapping] = None,
    fields: Optional[Sequence[str]] = None,
    order_by: Optional[Sequence[OrderByItem]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> List[RowDict]:
    return await _select_records(conn, "tenants", fields=fields, filters=filters, order_by=order_by, limit=limit, offset=offset)


async def delete_tenants(conn: AsyncConnection, *, filters: FilterMapping) -> None:
    await _delete_records(conn, "tenants", filters=filters)


async def update_tenant(
    conn: AsyncConnection,
    *,
    data: Mapping[str, Any],
    filters: FilterMapping,
) -> None:
    await _update_records(conn, "tenants", data, filters=filters)


# -- Users ------------------------------------------------------------------

async def create_user(
    conn: AsyncConnection,
    *,
    tenant_id: int,
    email: str,
    password: str,
    role: str = "remote",
    status: str = "active",
    display_name: Optional[str] = None,
    blocked_by_user_id: Optional[int] = None,
    blocked_at: Optional[str] = None,
    block_reason: Optional[str] = None,
) -> int:
    data: Dict[str, Any] = {
        "tenant_id": tenant_id,
        "email": email,
        "password": password,
        "role": role,
        "status": status,
    }
    if display_name is not None:
        data["display_name"] = display_name
    if blocked_by_user_id is not None:
        data["blocked_by_user_id"] = blocked_by_user_id
    if blocked_at is not None:
        data["blocked_at"] = blocked_at
    if block_reason is not None:
        data["block_reason"] = block_reason
    user_id = await _insert_record(
        conn,
        "users",
        data,
        returning_columns=RETURNING_COLUMNS["users"],
        sequence_name=TABLE_SEQUENCES["users"],
    )
    if user_id is None:
        raise RuntimeError("Failed to obtain user id")
    return user_id


async def get_users(
    conn: AsyncConnection,
    *,
    filters: Optional[FilterMapping] = None,
    fields: Optional[Sequence[str]] = None,
    order_by: Optional[Sequence[OrderByItem]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> List[RowDict]:
    return await _select_records(conn, "users", fields=fields, filters=filters, order_by=order_by, limit=limit, offset=offset)


async def delete_users(conn: AsyncConnection, *, filters: FilterMapping) -> None:
    await _delete_records(conn, "users", filters=filters)


async def update_user(
    conn: AsyncConnection,
    *,
    data: Mapping[str, Any],
    filters: FilterMapping,
) -> None:
    await _update_records(conn, "users", data, filters=filters)


# -- Gateways ----------------------------------------------------------------

async def create_gateway(
    conn: AsyncConnection,
    *,
    tenant_id: int,
    name: str,
    ip_address: str,
    client_id: str,
    status: str = "unknown",
) -> int:
    data = {
        "tenant_id": tenant_id,
        "name": name,
        "ip_address": ip_address,
        "client_id": client_id,
        "status": status,
    }
    gateway_id = await _insert_record(
        conn,
        "gateways",
        data,
        returning_columns=RETURNING_COLUMNS["gateways"],
        sequence_name=TABLE_SEQUENCES["gateways"],
    )
    if gateway_id is None:
        raise RuntimeError("Failed to obtain gateway id")
    return gateway_id


async def get_gateways(
    conn: AsyncConnection,
    *,
    filters: Optional[FilterMapping] = None,
    fields: Optional[Sequence[str]] = None,
    order_by: Optional[Sequence[OrderByItem]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> List[RowDict]:
    return await _select_records(conn, "gateways", fields=fields, filters=filters, order_by=order_by, limit=limit, offset=offset)


async def delete_gateways(conn: AsyncConnection, *, filters: FilterMapping) -> None:
    await _delete_records(conn, "gateways", filters=filters)


async def update_gateway(
    conn: AsyncConnection,
    *,
    data: Mapping[str, Any],
    filters: FilterMapping,
) -> None:
    await _update_records(conn, "gateways", data, filters=filters)


# -- Devices -----------------------------------------------------------------

async def create_device(
    conn: AsyncConnection,
    *,
    tenant_id: int,
    gateway_id: int,
    name: str,
    ip_address: Optional[str] = None,
    status: str = "unknown",
) -> int:
    data: Dict[str, Any] = {
        "tenant_id": tenant_id,
        "gateway_id": gateway_id,
        "name": name,
        "status": status,
    }
    if ip_address is not None:
        data["ip_address"] = ip_address
    device_id = await _insert_record(
        conn,
        "devices",
        data,
        returning_columns=RETURNING_COLUMNS["devices"],
        sequence_name=TABLE_SEQUENCES["devices"],
    )
    if device_id is None:
        raise RuntimeError("Failed to obtain device id")
    return device_id


async def get_devices(
    conn: AsyncConnection,
    *,
    filters: Optional[FilterMapping] = None,
    fields: Optional[Sequence[str]] = None,
    order_by: Optional[Sequence[OrderByItem]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> List[RowDict]:
    return await _select_records(conn, "devices", fields=fields, filters=filters, order_by=order_by, limit=limit, offset=offset)


async def delete_devices(conn: AsyncConnection, *, filters: FilterMapping) -> None:
    await _delete_records(conn, "devices", filters=filters)


async def update_device(
    conn: AsyncConnection,
    *,
    data: Mapping[str, Any],
    filters: FilterMapping,
) -> None:
    await _update_records(conn, "devices", data, filters=filters)


# -- Access Methods ---------------------------------------------------------

async def create_access_method(
    conn: AsyncConnection,
    *,
    tenant_id: int,
    device_id: int,
    name: str,
    method_type: str,
    status: str = "enabled",
) -> int:
    data = {
        "tenant_id": tenant_id,
        "device_id": device_id,
        "name": name,
        "type": method_type,
        "status": status,
    }
    method_id = await _insert_record(
        conn,
        "access_methods",
        data,
        returning_columns=RETURNING_COLUMNS["access_methods"],
        sequence_name=TABLE_SEQUENCES["access_methods"],
    )
    if method_id is None:
        raise RuntimeError("Failed to obtain access method id")
    return method_id


async def get_access_methods(
    conn: AsyncConnection,
    *,
    filters: Optional[FilterMapping] = None,
    fields: Optional[Sequence[str]] = None,
    order_by: Optional[Sequence[OrderByItem]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> List[RowDict]:
    return await _select_records(conn, "access_methods", fields=fields, filters=filters, order_by=order_by, limit=limit, offset=offset)


async def delete_access_methods(conn: AsyncConnection, *, filters: FilterMapping) -> None:
    await _delete_records(conn, "access_methods", filters=filters)


async def update_access_method(
    conn: AsyncConnection,
    *,
    data: Mapping[str, Any],
    filters: FilterMapping,
) -> None:
    await _update_records(conn, "access_methods", data, filters=filters)


# -- Access Method Details --------------------------------------------------

async def create_access_method_ssh(
    conn: AsyncConnection,
    *,
    tenant_id: int,
    access_method_id: int,
    username: str,
    password: str,
) -> Tuple[int, int]:
    data = {
        "tenant_id": tenant_id,
        "access_method_id": access_method_id,
        "username": username,
        "password": password,
    }
    await _insert_record(conn, "access_method_ssh", data, returning_columns=("tenant_id", "access_method_id"))
    return tenant_id, access_method_id


async def get_access_method_ssh(
    conn: AsyncConnection,
    *,
    filters: Optional[FilterMapping] = None,
    fields: Optional[Sequence[str]] = None,
    order_by: Optional[Sequence[OrderByItem]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> List[RowDict]:
    return await _select_records(conn, "access_method_ssh", fields=fields, filters=filters, order_by=order_by, limit=limit, offset=offset)


async def delete_access_method_ssh(conn: AsyncConnection, *, filters: FilterMapping) -> None:
    await _delete_records(conn, "access_method_ssh", filters=filters)


async def update_access_method_ssh(
    conn: AsyncConnection,
    *,
    data: Mapping[str, Any],
    filters: FilterMapping,
) -> None:
    await _update_records(conn, "access_method_ssh", data, filters=filters)


async def create_access_method_rdp(
    conn: AsyncConnection,
    *,
    tenant_id: int,
    access_method_id: int,
    port: int,
    username: str,
    password: str,
) -> Tuple[int, int]:
    data = {
        "tenant_id": tenant_id,
        "access_method_id": access_method_id,
        "port": port,
        "username": username,
        "password": password,
    }
    await _insert_record(conn, "access_method_rdp", data, returning_columns=("tenant_id", "access_method_id"))
    return tenant_id, access_method_id


async def get_access_method_rdp(
    conn: AsyncConnection,
    *,
    filters: Optional[FilterMapping] = None,
    fields: Optional[Sequence[str]] = None,
    order_by: Optional[Sequence[OrderByItem]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> List[RowDict]:
    return await _select_records(conn, "access_method_rdp", fields=fields, filters=filters, order_by=order_by, limit=limit, offset=offset)


async def delete_access_method_rdp(conn: AsyncConnection, *, filters: FilterMapping) -> None:
    await _delete_records(conn, "access_method_rdp", filters=filters)


async def update_access_method_rdp(
    conn: AsyncConnection,
    *,
    data: Mapping[str, Any],
    filters: FilterMapping,
) -> None:
    await _update_records(conn, "access_method_rdp", data, filters=filters)


async def create_access_method_webapp(
    conn: AsyncConnection,
    *,
    tenant_id: int,
    access_method_id: int,
    path: str,
) -> Tuple[int, int]:
    data = {
        "tenant_id": tenant_id,
        "access_method_id": access_method_id,
        "path": path,
    }
    await _insert_record(conn, "access_method_webapp", data, returning_columns=("tenant_id", "access_method_id"))
    return tenant_id, access_method_id


async def get_access_method_webapp(
    conn: AsyncConnection,
    *,
    filters: Optional[FilterMapping] = None,
    fields: Optional[Sequence[str]] = None,
    order_by: Optional[Sequence[OrderByItem]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> List[RowDict]:
    return await _select_records(conn, "access_method_webapp", fields=fields, filters=filters, order_by=order_by, limit=limit, offset=offset)


async def delete_access_method_webapp(conn: AsyncConnection, *, filters: FilterMapping) -> None:
    await _delete_records(conn, "access_method_webapp", filters=filters)


async def update_access_method_webapp(
    conn: AsyncConnection,
    *,
    data: Mapping[str, Any],
    filters: FilterMapping,
) -> None:
    await _update_records(conn, "access_method_webapp", data, filters=filters)


# -- Access Groups ----------------------------------------------------------

async def create_access_group(
    conn: AsyncConnection,
    *,
    tenant_id: int,
    name: str,
    description: Optional[str],
    created_by: int,
    is_active: bool = True,
) -> int:
    data: Dict[str, Any] = {
        "tenant_id": tenant_id,
        "name": name,
        "created_by": created_by,
        "is_active": is_active,
    }
    if description is not None:
        data["description"] = description
    group_id = await _insert_record(
        conn,
        "access_groups",
        data,
        returning_columns=RETURNING_COLUMNS["access_groups"],
        sequence_name=TABLE_SEQUENCES["access_groups"],
    )
    if group_id is None:
        raise RuntimeError("Failed to obtain access group id")
    return group_id


async def get_access_groups(
    conn: AsyncConnection,
    *,
    filters: Optional[FilterMapping] = None,
    fields: Optional[Sequence[str]] = None,
    order_by: Optional[Sequence[OrderByItem]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> List[RowDict]:
    return await _select_records(conn, "access_groups", fields=fields, filters=filters, order_by=order_by, limit=limit, offset=offset)


async def delete_access_groups(conn: AsyncConnection, *, filters: FilterMapping) -> None:
    await _delete_records(conn, "access_groups", filters=filters)


async def update_access_group(
    conn: AsyncConnection,
    *,
    data: Mapping[str, Any],
    filters: FilterMapping,
) -> None:
    await _update_records(conn, "access_groups", data, filters=filters)


# -- Access Group Members ---------------------------------------------------

async def create_access_group_member(
    conn: AsyncConnection,
    *,
    tenant_id: int,
    access_group_id: int,
    user_id: int,
    added_by: int,
) -> Tuple[int, int, int]:
    data = {
        "tenant_id": tenant_id,
        "access_group_id": access_group_id,
        "user_id": user_id,
        "added_by": added_by,
    }
    await _insert_record(
        conn,
        "access_group_members",
        data,
        returning_columns=("tenant_id", "access_group_id", "user_id"),
    )
    return tenant_id, access_group_id, user_id


async def get_access_group_members(
    conn: AsyncConnection,
    *,
    filters: Optional[FilterMapping] = None,
    fields: Optional[Sequence[str]] = None,
    order_by: Optional[Sequence[OrderByItem]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> List[RowDict]:
    return await _select_records(conn, "access_group_members", fields=fields, filters=filters, order_by=order_by, limit=limit, offset=offset)


async def delete_access_group_members(conn: AsyncConnection, *, filters: FilterMapping) -> None:
    await _delete_records(conn, "access_group_members", filters=filters)


async def update_access_group_member(
    conn: AsyncConnection,
    *,
    data: Mapping[str, Any],
    filters: FilterMapping,
) -> None:
    await _update_records(conn, "access_group_members", data, filters=filters)


# -- Access Group Methods ---------------------------------------------------

async def create_access_group_method(
    conn: AsyncConnection,
    *,
    tenant_id: int,
    access_group_id: int,
    access_method_id: int,
    added_by: int,
) -> Tuple[int, int, int]:
    data = {
        "tenant_id": tenant_id,
        "access_group_id": access_group_id,
        "access_method_id": access_method_id,
        "added_by": added_by,
    }
    await _insert_record(
        conn,
        "access_group_methods",
        data,
        returning_columns=("tenant_id", "access_group_id", "access_method_id"),
    )
    return tenant_id, access_group_id, access_method_id


async def get_access_group_methods(
    conn: AsyncConnection,
    *,
    filters: Optional[FilterMapping] = None,
    fields: Optional[Sequence[str]] = None,
    order_by: Optional[Sequence[OrderByItem]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> List[RowDict]:
    return await _select_records(conn, "access_group_methods", fields=fields, filters=filters, order_by=order_by, limit=limit, offset=offset)


async def delete_access_group_methods(conn: AsyncConnection, *, filters: FilterMapping) -> None:
    await _delete_records(conn, "access_group_methods", filters=filters)


async def update_access_group_method(
    conn: AsyncConnection,
    *,
    data: Mapping[str, Any],
    filters: FilterMapping,
) -> None:
    await _update_records(conn, "access_group_methods", data, filters=filters)


# -- Sessions ---------------------------------------------------------------

async def create_session(
    conn: AsyncConnection,
    *,
    tenant_id: int,
    user_id: int,
    access_group_id: int,
    access_method_id: int,
    status: str = "active",
    started_at: Optional[str] = None,
    ended_at: Optional[str] = None,
    started_from_ip: Optional[str] = None,
    user_agent: Optional[str] = None,
    termination_reason: Optional[str] = None,
) -> int:
    data: Dict[str, Any] = {
        "tenant_id": tenant_id,
        "user_id": user_id,
        "access_group_id": access_group_id,
        "access_method_id": access_method_id,
        "status": status,
    }
    if started_at is not None:
        data["started_at"] = started_at
    if ended_at is not None:
        data["ended_at"] = ended_at
    if started_from_ip is not None:
        data["started_from_ip"] = started_from_ip
    if user_agent is not None:
        data["user_agent"] = user_agent
    if termination_reason is not None:
        data["termination_reason"] = termination_reason
    session_id = await _insert_record(
        conn,
        "sessions",
        data,
        returning_columns=RETURNING_COLUMNS["sessions"],
        sequence_name=TABLE_SEQUENCES["sessions"],
    )
    if session_id is None:
        raise RuntimeError("Failed to obtain session id")
    return session_id


async def get_sessions(
    conn: AsyncConnection,
    *,
    filters: Optional[FilterMapping] = None,
    fields: Optional[Sequence[str]] = None,
    order_by: Optional[Sequence[OrderByItem]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> List[RowDict]:
    return await _select_records(conn, "sessions", fields=fields, filters=filters, order_by=order_by, limit=limit, offset=offset)


async def delete_sessions(conn: AsyncConnection, *, filters: FilterMapping) -> None:
    await _delete_records(conn, "sessions", filters=filters)


async def update_session(
    conn: AsyncConnection,
    *,
    data: Mapping[str, Any],
    filters: FilterMapping,
) -> None:
    await _update_records(conn, "sessions", data, filters=filters)


# -- Specialized helpers ----------------------------------------------------

async def get_active_sessions(
    conn: AsyncConnection,
    *,
    tenant_id: Optional[int] = None,
    order_by: Optional[Sequence[OrderByItem]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
    fields: Optional[Sequence[str]] = None,
) -> List[RowDict]:
    filters: Dict[str, Any] = {"status": "active"}
    if tenant_id is not None:
        filters["tenant_id"] = tenant_id
    return await get_sessions(
        conn,
        filters=filters,
        fields=fields,
        order_by=order_by,
        limit=limit,
        offset=offset,
    )


async def get_access_users_for_access_method(
    conn: AsyncConnection,
    *,
    tenant_id: int,
    access_method_id: int,
    include_inactive: bool = False,
    include_blocked: bool = False,
    order_by: Optional[Sequence[OrderByItem]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> List[RowDict]:
    base_query = """
        SELECT DISTINCT
            u.id,
            u.tenant_id,
            u.email,
            u.display_name,
            u.role,
            u.status
        FROM access_group_methods agm
        INNER JOIN access_group_members agmem
            ON agm.tenant_id = agmem.tenant_id
            AND agm.access_group_id = agmem.access_group_id
        INNER JOIN users u
            ON agmem.tenant_id = u.tenant_id
            AND agmem.user_id = u.id
        WHERE agm.tenant_id = {tenant}
          AND agm.access_method_id = {method}
    """
    status_filters: List[str] = []
    if not include_inactive:
        status_filters.append("u.status != 'inactive'")
    if not include_blocked:
        status_filters.append("u.status != 'blocked'")
    where_extra = ""
    if status_filters:
        where_extra = " AND " + " AND ".join(status_filters)
    order_clause = _build_order_by_clause(conn, order_by)
    order_sql = f" ORDER BY {order_clause}" if order_clause else " ORDER BY u.id"
    limit_sql = f" LIMIT {int(limit)}" if limit is not None else ""
    offset_sql = f" OFFSET {int(offset)}" if offset is not None else ""
    query = base_query.format(
        tenant=_literal(conn, tenant_id),
        method=_literal(conn, access_method_id),
    )
    query = f"{query}{where_extra}{order_sql}{limit_sql}{offset_sql};"
    rows = await read_query(conn, query)
    field_names = ["id", "tenant_id", "email", "display_name", "role", "status"]
    return [dict(zip(field_names, row)) for row in rows]


async def get_sessions_for_user(
    conn: AsyncConnection,
    *,
    tenant_id: int,
    user_id: int,
    statuses: Optional[Sequence[str]] = None,
    order_by: Optional[Sequence[OrderByItem]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> List[RowDict]:
    filters: Dict[str, Any] = {"tenant_id": tenant_id, "user_id": user_id}
    if statuses:
        filters["status__in"] = tuple(statuses)
    return await get_sessions(
        conn,
        filters=filters,
        order_by=order_by,
        limit=limit,
        offset=offset,
    )


async def delete_session_by_id(conn: AsyncConnection, *, session_id: int) -> None:
    await delete_sessions(conn, filters={"id": session_id})