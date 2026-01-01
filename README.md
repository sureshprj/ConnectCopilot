# ConnectCopilot

A comprehensive chat application with database integration and gateway management.

## Project Setup

### Prerequisites
- UV package manager
- Docker and Docker Compose
- PostgreSQL (runs in container)

### Installation & Running

1. **Setup database first**
   ```bash
   docker compose up
   ```

2. **Install dependencies**
   ```bash
   uv sync  # Install packages to .venv
   ```

3. **Run the application**
   ```bash
   uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

## Database Management

### Docker Compose Commands

**Normal operation** (preserves data):
```bash
docker compose up
docker compose down
```

**Fresh start** (removes all data):
```bash
docker compose up -d
docker compose down -v  # Remove volumes
```

### Connect to Database via CLI

```bash
docker exec -it connect-copilot-db psql -U user -d connectcopilotdb
```

## Database Credentials

| Field | Value |
|-------|-------|
| Host | db |
| Port | 5432 |
| Database | connectcopilotdb |
| Username | user |
| Password | user |

## PGAdmin UI Setup

1. Register in PGAdmin
2. Create new server with credentials above
3. Connect and manage your database

## OpenUI Integration

Setup the admin panel connection:
- Navigate to: **admin panel → connections → add**
- Add URL: `http://host.docker.internal:8000/v1`

## Features

### Gateway Management
- View gateway status (up, down, unknown)
- Create new gateways

### User Management
- Manage user status (active, inactive, blocked)
- Create and manage users

