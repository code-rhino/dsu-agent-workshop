# 🦸 AI Agents Workshop - Code-Along Guide

Follow this guide step-by-step during the workshop. We'll build an AI agent from scratch!

---

## Part 1: Setup (Before Workshop)

### 1.1 Prerequisites Check

```bash
# Check Python version (need 3.10+)
python --version

# Check Docker
docker --version

# Check Ollama
ollama --version
```

### 1.2 Clone & Setup

```bash
# Clone the repository
git clone https://github.com/code-rhino/agent-workshop
cd agent-workshop

# Install dependencies
pip install -r requirements.txt

# Start PostgreSQL
docker compose up -d

# Pull the LLM model
ollama pull llama3.2
```

---

## Part 2: Understanding Tools (Slides 9-12)

### 2.1 What Makes a Tool?

A tool is a **dictionary** that tells the LLM:
- **name**: What to call it
- **description**: When to use it (the LLM reads this!)
- **parameters**: What arguments it accepts

### 2.2 Code Along: tools.py

Create `backend/tools.py` and add your first tool:

```python
TOOLS = [
    {
        "name": "get_equipment_status",
        "description": """Get the current status and latest sensor reading 
for a piece of equipment. Use this tool when the user asks about 
a specific machine's condition.""",
        "parameters": {
            "type": "object",
            "properties": {
                "equipment_name": {
                    "type": "string",
                    "description": "The name of the equipment"
                }
            },
            "required": ["equipment_name"]
        }
    }
]
```

### 2.3 Add Remaining Tools

Add these to the `TOOLS` list:

```python
    {
        "name": "get_reading_history",
        "description": """Get historical readings for trend analysis.
Use to check if a problem is new or ongoing.""",
        "parameters": {
            "type": "object",
            "properties": {
                "equipment_name": {"type": "string"},
                "num_readings": {"type": "integer", "default": 5}
            },
            "required": ["equipment_name"]
        }
    },
    {
        "name": "create_maintenance_ticket",
        "description": """Create a maintenance ticket for equipment 
that needs attention.""",
        "parameters": {
            "type": "object",
            "properties": {
                "equipment_name": {"type": "string"},
                "priority": {"type": "string", "enum": ["low", "medium", "high", "critical"]},
                "description": {"type": "string"}
            },
            "required": ["equipment_name", "priority", "description"]
        }
    },
    {
        "name": "send_alert",
        "description": """Send an alert to staff. Use for urgent situations.""",
        "parameters": {
            "type": "object",
            "properties": {
                "recipient": {"type": "string", "enum": ["floor_manager", "maintenance_team"]},
                "message": {"type": "string"},
                "urgency": {"type": "string", "enum": ["info", "warning", "critical"]}
            },
            "required": ["recipient", "message"]
        }
    }
```

---

## Part 3: Tool Implementations (Slides 13-16)

### 3.1 Create tool_implementations.py

```python
# backend/tool_implementations.py

from sqlalchemy.orm import Session
from .models import Equipment, MaintenanceTicket
from datetime import datetime
import uuid

def get_equipment_status(db: Session, equipment_name: str) -> dict:
    """Get current status for equipment."""
    
    equipment = db.query(Equipment).filter(
        Equipment.name.ilike(f"%{equipment_name}%")
    ).first()
    
    if not equipment:
        return {"error": f"Equipment '{equipment_name}' not found"}
    
    latest = equipment.readings[0] if equipment.readings else None
    
    return {
        "name": equipment.name,
        "type": equipment.type,
        "location": equipment.location,
        "latest_reading": {
            "temperature_celsius": latest.temperature_celsius,
            "vibration_mm_s": latest.vibration_mm_s,
            "pressure_psi": latest.pressure_psi,
        } if latest else None,
        "status": latest.prediction.status if latest and latest.prediction else "unknown"
    }
```

### 3.2 Add the Dispatcher

```python
# Add to tool_implementations.py

TOOL_FUNCTIONS = {
    "get_equipment_status": get_equipment_status,
    "get_reading_history": get_reading_history,
    "create_maintenance_ticket": create_maintenance_ticket,
    "send_alert": send_alert
}

TOOLS_REQUIRING_DB = {"get_equipment_status", "get_reading_history", "create_maintenance_ticket"}

def execute_tool(tool_name: str, args: dict, db: Session = None) -> dict:
    """Execute a tool by name."""
    if tool_name not in TOOL_FUNCTIONS:
        return {"error": f"Unknown tool: {tool_name}"}
    
    func = TOOL_FUNCTIONS[tool_name]
    
    if tool_name in TOOLS_REQUIRING_DB:
        return func(db, **args)
    return func(**args)
```

---

## Part 4: The Agent Loop (Slides 17-22)

### 4.1 Create agent.py - System Prompt

```python
# backend/agent.py

AGENT_SYSTEM_PROMPT = """You are an Equipment Health Assistant.

You have access to these tools:
{tools_description}

When you need to use a tool, respond with EXACTLY this format:
```tool
{"tool": "tool_name", "args": {"param1": "value1"}}
```

After receiving a tool result, either:
1. Use another tool if needed
2. Provide your final answer
"""
```

### 4.2 Helper Functions

```python
import json
import re
import httpx

def format_tools_for_prompt(tools: list) -> str:
    """Format tools for the system prompt."""
    formatted = []
    for tool in tools:
        name = tool["name"]
        desc = tool["description"].split("\n")[0]
        formatted.append(f"- {name}: {desc}")
    return "\n".join(formatted)

def extract_tool_call(response: str) -> dict | None:
    """Extract tool call from response."""
    pattern = r'```tool\s*(\{.*?\})\s*```'
    match = re.search(pattern, response, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except:
            return None
    return None

async def call_ollama(messages: list) -> str:
    """Call Ollama API."""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            "http://localhost:11434/api/chat",
            json={"model": "llama3.2", "messages": messages, "stream": False}
        )
        return response.json()["message"]["content"]
```

### 4.3 The Main Loop

```python
async def run_agent(user_query: str, db, max_iterations: int = 5):
    """Run the agent loop."""
    
    system_prompt = AGENT_SYSTEM_PROMPT.format(
        tools_description=format_tools_for_prompt(TOOLS)
    )
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_query}
    ]
    
    for i in range(max_iterations):
        response = await call_ollama(messages)
        print(f"🤖 Agent:\n{response}\n")
        
        tool_call = extract_tool_call(response)
        
        if tool_call:
            tool_name = tool_call.get("tool")
            tool_args = tool_call.get("args", {})
            
            result = execute_tool(tool_name, tool_args, db)
            print(f"🔧 {tool_name} → {result}\n")
            
            messages.append({"role": "assistant", "content": response})
            messages.append({"role": "user", "content": f"Tool result: {json.dumps(result)}"})
        else:
            return response  # Final answer!
    
    return response
```

---

## Part 5: FastAPI Integration (Slides 23-25)

### 5.1 Add Endpoint to main.py

```python
# In backend/main.py

from .agent import run_agent
from .schemas import AgentQuery, AgentResponse

@app.post("/api/agent", response_model=AgentResponse)
async def query_agent(data: AgentQuery, db: Session = Depends(get_db)):
    """Send a query to the AI agent."""
    response, iterations = await run_agent(data.query, db)
    return AgentResponse(query=data.query, response=response, iterations=iterations)
```

### 5.2 Test It!

```bash
# Terminal 1: Start the server
uvicorn backend.main:app --reload --port 8000

# Terminal 2: Seed the database
python -m backend.seed

# Terminal 3: Test the agent
curl -X POST http://localhost:8000/api/agent \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the status of CNC Machine #1?"}'
```

---

## Part 6: Apply to Your Project

### Your Turn!

Fill out the Agent Design Worksheet:

1. **Project Name**: _______________

2. **Agent Persona**: "My agent is a ___________ that helps users ___________"

3. **Tools**:
   - Tool 1: _______________ → Does: _______________
   - Tool 2: _______________ → Does: _______________
   - Tool 3: _______________ → Does: _______________
   - Tool 4: _______________ → Does: _______________

4. **Example Query**: "_______________________________________________"

5. **Agent Steps**: 
   1. Calls _______________ 
   2. Analyzes result 
   3. Calls _______________ 
   4. Responds to user

---

## Quick Reference

### Tool Call Format
```
```tool
{"tool": "tool_name", "args": {"param": "value"}}
```
```

### Status Thresholds
| Metric | Normal | Warning | Critical |
|--------|--------|---------|----------|
| Temperature | < 85°C | 85-95°C | > 95°C |
| Vibration | < 5 mm/s | 5-8 mm/s | > 8 mm/s |
| Pressure | 90-110 PSI | Outside range | < 70 or > 130 |

### Useful Commands
```bash
# Start PostgreSQL
docker compose up -d

# Seed database
python -m backend.seed

# Start server
uvicorn backend.main:app --reload --port 8000

# Interactive agent test
python -m backend.test_agent
```

---

Good luck at Innovation Venture! 🚀
