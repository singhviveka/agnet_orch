````markdown
# AI Agent Orchestration Platform

A FastAPI-based backend platform where users can create AI agents, configure their behavior, persist conversations, run multi-agent workflows asynchronously, and connect an agent to an external messaging channel such as Telegram.

This project is built for the Yuno AI Engineer Hiring Challenge, which requires agent CRUD, configurable agent behavior, async agent-to-agent communication, message persistence, external channel integration, workflow execution, live monitoring, and documentation. 

## Features

- Agent CRUD
- Agent configuration:
  - name
  - role
  - system prompt
  - model
  - tools
  - channels
  - memory
  - guardrails
- Async workflow execution
- Agent-to-agent message persistence
- Workflow run history
- Real-time logs using WebSocket
- Telegram webhook integration base
- SQLite persistence
- Swagger API documentation
- Local-first setup

## Tech Stack

- Backend: FastAPI
- Database: SQLite
- ORM: SQLAlchemy
- Runtime: Custom lightweight async runtime
- API Docs: Swagger/OpenAPI
- Messaging Channel: Telegram webhook-ready endpoint

## Why FastAPI?

FastAPI was chosen because it is lightweight, fast to develop with, async-friendly, and provides automatic Swagger documentation. It is a good fit for an agent orchestration backend where APIs, async workflows, WebSockets, and integrations are important.

## Why Custom Runtime?

For this prototype, a custom async runtime is used to demonstrate actual agent execution flow without depending on a heavy framework. The runtime can later be replaced with LangGraph, CrewAI, AutoGen, or OpenAI Assistants.

Current runtime flow:

1. User creates agents.
2. User starts a workflow with selected agent IDs.
3. Workflow executes agents sequentially.
4. Each agent receives the previous output.
5. Messages are persisted.
6. Logs are streamed in real time.
7. Workflow result is saved.

## Architecture

```text
Client / UI / Swagger
        |
        v
FastAPI API Layer
        |
        |-- Agent CRUD
        |-- Message APIs
        |-- Workflow APIs
        |-- Telegram Webhook
        |-- WebSocket Logs
        |
        v
Agent Runtime Layer
        |
        |-- execute_agent()
        |-- run_workflow_async()
        |
        v
Persistence Layer
        |
        |-- SQLite
        |-- SQLAlchemy Models
````

## Folder Structure

```text
.
├── main.py
├── requirements.txt
├── README.md
└── agents.db
```

## Setup Instructions

### 1. Create virtual environment

```bash
python3 -m venv venv
```

### 2. Activate virtual environment

Mac/Linux:

```bash
source venv/bin/activate
```

Windows:

```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

If you do not have `requirements.txt`, install manually:

```bash
pip install fastapi uvicorn sqlalchemy pydantic python-dotenv
```

### 4. Run server

```bash
uvicorn main:app --reload
```

Server will start at:

```text
http://127.0.0.1:8000
```

Swagger docs:

```text
http://127.0.0.1:8000/docs
```

## API Usage

### Create Agent

```bash
curl -X POST http://127.0.0.1:8000/agents \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Research Agent",
    "role": "Researcher",
    "system_prompt": "You research information and summarize findings.",
    "model": "gpt-4o-mini",
    "tools": ["web_search", "calculator"],
    "channels": ["internal"],
    "memory": "Remember previous workflow context",
    "guardrails": "Do not generate unsafe or unsupported claims"
  }'
```

### List Agents

```bash
curl http://127.0.0.1:8000/agents
```

### Get Agent by ID

```bash
curl http://127.0.0.1:8000/agents/{agent_id}
```

### Delete Agent

```bash
curl -X DELETE http://127.0.0.1:8000/agents/{agent_id}
```

### Create Message

```bash
curl -X POST http://127.0.0.1:8000/messages \
  -H "Content-Type: application/json" \
  -d '{
    "sender_agent_id": null,
    "receiver_agent_id": null,
    "channel": "internal",
    "content": "Hello agent"
  }'
```

### List Messages

```bash
curl http://127.0.0.1:8000/messages
```

### Run Workflow

Replace the agent IDs with real IDs created from `/agents`.

```bash
curl -X POST http://127.0.0.1:8000/workflows/run \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_name": "Research and Summary Workflow",
    "task": "Research AI agent orchestration and produce a short summary.",
    "agent_ids": ["AGENT_ID_1", "AGENT_ID_2"]
  }'
```

### List Workflow Runs

```bash
curl http://127.0.0.1:8000/workflows/runs
```

## WebSocket Logs

Connect to:

```text
ws://127.0.0.1:8000/ws/logs
```

This streams workflow logs, message events, and execution status.

## Telegram Integration

The backend includes a Telegram webhook endpoint:

```text
POST /channels/telegram/webhook
```

Example local test:

```bash
curl -X POST http://127.0.0.1:8000/channels/telegram/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "text": "Hello from Telegram",
      "chat": {
        "id": 123456
      }
    }
  }'
```

For real Telegram integration:

1. Create a bot using BotFather.
2. Get the bot token.
3. Expose local server using ngrok.
4. Register webhook URL with Telegram.
5. Forward incoming Telegram messages to the agent runtime.

## Pre-Built Workflow Templates

### 1. Research + Summary Workflow

Agents:

* Research Agent
* Summary Agent

Flow:

```text
User Task -> Research Agent -> Summary Agent -> Final Output
```

### 2. Support Triage Workflow

Agents:

* Intake Agent
* Classification Agent
* Resolution Agent

Flow:

```text
User Message -> Intake Agent -> Classification Agent -> Resolution Agent
```

## Adding a New Agent Tool

1. Add the tool name in the agent configuration.
2. Implement tool logic in the runtime layer.
3. Call the tool from `execute_agent()`.
4. Persist output in the `messages` table.

Example tools:

* calculator
* web_search
* database_lookup
* ticket_creator
* notification_sender

## Adding a New Messaging Channel

1. Create a new endpoint under `/channels/{channel_name}/webhook`.
2. Parse incoming message format.
3. Save message in the `messages` table.
4. Pass message to the agent runtime.
5. Return response to the external channel.

Possible channels:

* Telegram
* Slack
* WhatsApp
* Discord

## Testing

Critical paths to test:

* Agent creation
* Agent listing
* Message persistence
* Workflow execution
* Telegram webhook message persistence
* WebSocket log streaming

Suggested command:

```bash
pytest
```

## Current Limitations

* Current runtime is a lightweight custom runtime.
* LLM API calls are not yet connected.
* UI is not included in this backend-only version.
* Telegram webhook endpoint is implemented as a base integration but requires real bot setup for production usage.
* Workflow builder is API-driven currently; visual UI can be added using React.

## Future Improvements

* Add LangGraph runtime
* Add React visual workflow builder
* Add drag-and-drop workflow canvas
* Add real OpenAI/Anthropic model calls
* Add Redis queue for workflow execution
* Add PostgreSQL for production persistence
* Add authentication
* Add role-based access control
* Add token and cost calculation from real model usage
* Add Docker Compose single-command setup

## Demo Flow

1. Start the backend.
2. Open Swagger UI.
3. Create two agents.
4. Run a workflow using both agents.
5. Check persisted messages.
6. Check workflow run status.
7. Test Telegram webhook.
8. Connect WebSocket logs to monitor events live.

## Challenge Coverage

| Requirement                  | Status                |
| ---------------------------- | --------------------- |
| Agent CRUD                   | Done                  |
| Agent configuration          | Done                  |
| Async communication          | Done                  |
| Message persistence          | Done                  |
| External channel integration | Telegram webhook base |
| Workflow execution           | Done                  |
| Real-time logs               | Done                  |
| Token/cost tracking fields   | Done                  |
| Web UI                       | To be added           |
| Workflow templates           | Documented            |
| README                       | Done                  |

```

This README aligns with the Yuno challenge requirements like agent CRUD, async communication, external channel integration, persistence, real-time logs, and documentation expectations. :contentReference[oaicite:0]{index=0}
```
