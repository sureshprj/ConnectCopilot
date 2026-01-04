# ConnectCopilot

A comprehensive chat application with database integration and gateway management.

## What's Been Done So Far

✅ **Core Infrastructure**
- Database schema setup with PostgreSQL
- Docker Compose configuration for containerized development
- FastAPI application structure with uvicorn server

✅ **Modules & Components**
- **Graph Builder**: LLM-based conversation state management with checkpointing
- **Database Layer**: Session management and utility functions
- **Document Search**: Integration for document querying and retrieval
- **Intent Recognition**: Find and classify user intents
- **Data Management**: App data query and write operations
- **Tools**: Application-specific tools integration
- **Routes**: Chat API endpoints
- **Services**: Business logic utilities

✅ **Development Setup**
- UV package manager for dependency management
- Environment configuration with `.env` support
- LangSmith integration for LLM tracing and monitoring
- Groq API integration for language models

✅ **Documentation & Config**
- Comprehensive README with setup instructions
- `.env.example` file for configuration reference
- `.gitignore` for safe repository management

## Pending Tasks
- ✅ **error handling**: handle unexpected errors in during tools calls.
- ✅ **Add pending tools** Add pending tools for DB operations.
- ✅ **HIL on DB write** 
- ✅ **Text normalization** It's done along with Task planner node
- ✅ **intent confidence** or **multiple task splitting** 
- **handle large converations** summary/trim the message history if it goes big
- **Implement authentication**: Add JWT/OAuth to secure API endpoints.
- **Improve docs & examples**: Expand README with API examples and quickstart.
- **Add monitoring and tracing**: Finalize LangSmith tracing and add metrics/logs.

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
### version 2 (current)
- Multi intent/terms support
- graph flow => task planner will take incharge assign task to sub agent and final answer will be summarized using summarize agent.

### version 1
- Basic functionalities of the project
- postgres checkpointers
- graph flow: user msg => find intent => (data_search | data_query | data_write) => END
- single intent support




