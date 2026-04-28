# Backend API

FastAPI service for the Sherlock OpenAI agent platform.

## Run

```bash
pip install -r backend/requirements.txt
python backend/run.py
```

The service defaults to `http://localhost:8000`.

## Endpoints

### Agent Catalog

```http
GET /api/agents/
```

```http
GET /api/agents/{agent_id}
```

```http
POST /api/agents/{agent_id}/reload
```

```http
GET /api/agents/models/available
```

### Chat

```http
POST /api/chat/send
```

```json
{
  "agent_id": "file_assistant",
  "session_id": "optional-session-id",
  "message": "Summarize the uploaded document.",
  "context": {},
  "files": []
}
```

```http
GET /api/chat/session/{session_id}/history
```

```http
DELETE /api/chat/session/{session_id}
```

### Files

```http
POST /api/files/upload?agent_id=xxx&session_id=xxx
```

Multipart field:

- `file`: uploaded file content

```http
GET /api/files/download/{file_name}
```

### Health

```http
GET /health
```

## Structure

```text
backend/
├── api/          # FastAPI app, routes, schemas, dependencies
├── agents/       # Agent JSON definitions
├── config/       # Models and runtime profiles
├── core/         # Runtime, session, config, and tool services
├── templates/    # Prompt templates
├── uploads/      # Runtime uploads, ignored by git
└── outputs/      # Runtime generated files, ignored by git
```
