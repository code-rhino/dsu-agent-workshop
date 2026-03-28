"""
FastAPI application for the Equipment Health Agent.

Endpoints:
- POST /api/agent - Send a query to the AI agent
- GET /api/agent/tools - List available tools
- GET /api/equipment - List all equipment
- GET /api/equipment/{id} - Get equipment details with readings
"""

from typing import Optional

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, joinedload

from .database import engine, get_db
from .models import Base, Equipment, SensorReading
from .schemas import (
    AgentQuery, 
    AgentResponse, 
    EquipmentRead, 
    SensorReadingRead
)
from .agent import run_agent
from .tools import TOOLS, list_tool_names


# Create database tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title="Equipment Health Agent API",
    description="AI-powered equipment monitoring with an intelligent agent",
    version="1.0.0"
)

# CORS middleware for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# AGENT ENDPOINTS
# =============================================================================

@app.post("/api/agent", response_model=AgentResponse)
async def query_agent(data: AgentQuery, db: Session = Depends(get_db)):
    """
    Send a query to the AI agent.
    
    The agent can:
    - Check equipment status
    - Analyze reading history for trends
    - Create maintenance tickets
    - Send alerts to staff
    
    Example queries:
    - "What is the status of CNC Machine #1?"
    - "Show me the last 5 readings for the Hydraulic Press"
    - "Check CNC Machine #1 and create a ticket if needed"
    """
    try:
        response, iterations = await run_agent(data.query, db, verbose=True)
        return AgentResponse(
            query=data.query,
            response=response,
            iterations=iterations
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")


@app.get("/api/agent/tools")
def list_available_tools():
    """
    List all tools available to the agent.
    
    Returns tool names and their descriptions.
    """
    return {
        "tools": [
            {
                "name": tool["name"],
                "description": tool["description"].split("\n")[0]  # First line
            }
            for tool in TOOLS
        ]
    }


# =============================================================================
# EQUIPMENT ENDPOINTS
# =============================================================================

@app.get("/api/equipment", response_model=list[EquipmentRead])
def list_equipment(db: Session = Depends(get_db)):
    """List all equipment."""
    equipment = db.query(Equipment).all()
    return equipment


@app.get("/api/equipment/{equipment_id}")
def get_equipment(equipment_id: str, db: Session = Depends(get_db)):
    """
    Get detailed equipment information including recent readings.
    """
    equipment = db.query(Equipment).options(
        joinedload(Equipment.readings).joinedload(SensorReading.prediction)
    ).filter(Equipment.id == equipment_id).first()
    
    if not equipment:
        raise HTTPException(status_code=404, detail="Equipment not found")
    
    return {
        "id": str(equipment.id),
        "name": equipment.name,
        "type": equipment.type,
        "location": equipment.location,
        "installed_date": equipment.installed_date.isoformat(),
        "readings": [
            {
                "id": str(r.id),
                "temperature_celsius": r.temperature_celsius,
                "vibration_mm_s": r.vibration_mm_s,
                "pressure_psi": r.pressure_psi,
                "operating_hours": r.operating_hours,
                "recorded_at": r.recorded_at.isoformat(),
                "status": r.prediction.status if r.prediction else "unknown"
            }
            for r in equipment.readings[:10]  # Last 10 readings
        ]
    }


# =============================================================================
# HEALTH CHECK
# =============================================================================

@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "equipment-health-agent"}


@app.get("/")
def root():
    """Root endpoint with API info."""
    return {
        "message": "Equipment Health Agent API",
        "docs": "/docs",
        "agent_endpoint": "/api/agent",
        "tools": list_tool_names()
    }
