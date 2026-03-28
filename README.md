# 🦸 AI Agents Workshop

**Give Your AI Superpowers: Building AI Agents with Ollama + FastAPI**

A 2-hour hands-on workshop where you'll build an AI agent that can take real actions — query databases, create tickets, and send alerts.

## What You'll Build

A **Smart Equipment Assistant** agent with 4 tools:

| Tool | Description |
|------|-------------|
| `get_equipment_status` | Query database for current equipment status |
| `get_reading_history` | Get historical sensor readings for trend analysis |
| `create_maintenance_ticket` | Create a ticket in the database |
| `send_alert` | Send notifications to staff |

## Prerequisites

- Python 3.10+
- Docker Desktop (for PostgreSQL)
- Ollama installed and running
- Basic familiarity with FastAPI

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/code-rhino/agent-workshop
cd agent-workshop
```

### 2. Start PostgreSQL

```bash
docker compose up -d
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Pull the Ollama Model

```bash
ollama pull llama3.2
```

### 5. Seed the Database

```bash
python -m backend.seed
```

### 6. Start the Server

```bash
uvicorn backend.main:app --reload --port 8000
```

### 7. Test the Agent

```bash
curl -X POST http://localhost:8000/api/agent \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the status of CNC Machine #1?"}'
```

## Project Structure

```
agent-workshop/
├── backend/
│   ├── __init__.py
│   ├── database.py        # Database connection
│   ├── models.py          # SQLAlchemy models
│   ├── schemas.py         # Pydantic schemas
│   ├── seed.py            # Seed data
│   ├── tools.py           # Tool definitions (JSON schema)
│   ├── tool_implementations.py  # Tool functions
│   ├── agent.py           # Agent system prompt + ReAct loop
│   └── main.py            # FastAPI app
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Try These Queries

```bash
# Simple status check
curl -X POST http://localhost:8000/api/agent \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the status of CNC Machine #1?"}'

# Trend analysis
curl -X POST http://localhost:8000/api/agent \
  -H "Content-Type: application/json" \
  -d '{"query": "Show me the last 5 readings for the Hydraulic Press. Is there a trend?"}'

# Multi-step task
curl -X POST http://localhost:8000/api/agent \
  -H "Content-Type: application/json" \
  -d '{"query": "Check on CNC Machine #1. If it looks bad, create a maintenance ticket and alert the floor manager."}'
```

## The ReAct Pattern

This agent uses the **ReAct** (Reason + Act) pattern:

```
User Query → LLM Thinks → Chooses Tool → Executes Tool → Observes Result → Thinks Again → ... → Final Answer
```

The LLM decides what to do based on the results of each tool call, allowing for multi-step reasoning.

## Extending for Your Project

1. **Define your tools** in `tools.py` (JSON schema format)
2. **Implement your tools** in `tool_implementations.py` (Python functions)
3. **Update the system prompt** in `agent.py` to match your domain
4. **Add your endpoint** in `main.py`

## Workshop Slides

See `AI_Agents_Workshop.pptx` for the full presentation.

## Resources

- [Ollama Function Calling](https://ollama.com/blog/functions)
- [LangChain Agents](https://python.langchain.com/docs/modules/agents)
- [ReAct Paper](https://arxiv.org/abs/2210.03629)
- [FastAPI Docs](https://fastapi.tiangolo.com/)

## License

MIT — use this code however you like!

---

Built for **Innovation Venture 2.0** at Delaware State University 🐝
