# Sherlock OpenAI

Sherlock OpenAI is a lightweight open-source platform for building and testing
OpenAI Agents workflows. It combines a FastAPI backend, OpenAI Agents SDK
runtime orchestration, LiteLLM model routing, and a React + Ant Design frontend.

## Features

- Configuration-driven Agent catalog in `backend/agents`
- Prompt templates in `backend/templates`
- SDK-native sessions, run config profiles, handoffs, hosted tools, MCP servers,
  and optional sandbox execution
- File upload/download workflow with size and extension validation
- React UI for catalog browsing, form input, chat, and generated file downloads

## Project Layout

```text
openai-agents/
├── backend/
│   ├── api/              # FastAPI app, routes, schemas, dependencies
│   ├── agents/           # Agent JSON definitions
│   ├── config/           # Model and runtime profile configuration
│   ├── core/             # Runtime, session, config, tool loading
│   ├── templates/        # Prompt templates
│   └── .agents/skills/   # Optional local skills for sandboxed agents
├── frontend/             # React + Vite frontend
├── tests/                # Integration and unit tests
├── docs/                 # Documentation and reports
├── .env.example
├── pyproject.toml
└── README.md
```

## Quick Start

```bash
python -m venv backend/.venv
backend/.venv/Scripts/activate
pip install -r backend/requirements.txt
copy .env.example .env
```

Set at least one model provider key in `.env`, for example `OPENAI_API_KEY` or
`QWEN_API_KEY`.

Start the backend:

```bash
python backend/run.py
```

Start the frontend:

```bash
cd frontend
npm install
npm run dev
```

The backend runs at `http://localhost:8000`, and the frontend runs at
`http://localhost:3000`.

## Configuration

Environment variables are documented in `.env.example`. Common settings include:

- `CORS_ORIGINS`: comma-separated frontend origins allowed by FastAPI
- `SESSION_TIMEOUT` and `SESSION_HISTORY_LIMIT`: session lifecycle controls
- `UPLOAD_MAX_SIZE` and `UPLOAD_ALLOWED_EXTENSIONS`: upload guardrails
- `OPENAI_API_KEY` and `QWEN_API_KEY`: model provider credentials

Model providers live in `backend/config/models.json`. Runtime profiles live in
`backend/config/runtime_profiles.json` and map to OpenAI Agents `RunConfig`
options such as tracing metadata, session settings, and model settings.

## Creating an Agent

Add a JSON file under `backend/agents`:

```json
{
  "id": "my_agent",
  "name": "My Agent",
  "description": "A short description",
  "runtime_profile": "default",
  "catalog": true,
  "agent": {
    "provider": "openai",
    "model": "gpt-4o-mini",
    "instructions": "{{template:my_agent}}",
    "tools": [],
    "agent_tools": [],
    "handoffs": [],
    "mcp_servers": []
  },
  "ui": {
    "mode": "hybrid",
    "form": {
      "fields": []
    },
    "chat": {}
  }
}
```

Create the matching prompt template at `backend/templates/my_agent.md`, then
restart or reload the agent through `POST /api/agents/{agent_id}/reload`.

## API Documentation

After starting the backend:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- Health check: `http://localhost:8000/health`

## Development Notes

The backend exposes a FastAPI application factory in `backend/api/main.py`.
Routes receive core services through dependencies from `backend/api/dependencies.py`,
which keeps HTTP concerns separate from runtime orchestration.

Use `pyproject.toml` for shared tooling defaults. The FastAPI CLI can discover
the app from the configured entrypoint:

```bash
fastapi dev
```

## License

MIT
