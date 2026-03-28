"""
Tool implementations - the actual Python functions that do the work.

Each function here corresponds to a tool defined in tools.py.
These functions interact with the database, external APIs, or other systems
to perform real actions.
"""

import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from .models import Equipment, SensorReading, MaintenanceTicket


# =============================================================================
# TOOL 1: GET EQUIPMENT STATUS
# =============================================================================

def get_equipment_status(db: Session, equipment_name: str) -> dict:
    """
    Get current status and latest reading for equipment.
    
    Args:
        db: Database session
        equipment_name: Name of the equipment (partial match supported)
        
    Returns:
        Dict with equipment info and latest reading, or error message
    """
    # Find equipment by name (case-insensitive partial match)
    equipment = db.query(Equipment).filter(
        Equipment.name.ilike(f"%{equipment_name}%")
    ).first()
    
    if not equipment:
        return {"error": f"Equipment '{equipment_name}' not found"}
    
    # Get the latest reading (relationship is ordered by recorded_at desc)
    latest = equipment.readings[0] if equipment.readings else None
    
    result = {
        "equipment_id": str(equipment.id),
        "name": equipment.name,
        "type": equipment.type,
        "location": equipment.location,
        "installed_date": equipment.installed_date.isoformat(),
    }
    
    if latest:
        result["latest_reading"] = {
            "temperature_celsius": latest.temperature_celsius,
            "vibration_mm_s": latest.vibration_mm_s,
            "pressure_psi": latest.pressure_psi,
            "operating_hours": latest.operating_hours,
            "recorded_at": latest.recorded_at.isoformat()
        }
        
        if latest.prediction:
            result["status"] = latest.prediction.status
            result["status_confidence"] = latest.prediction.confidence
            result["reasoning"] = latest.prediction.reasoning
            result["recommended_action"] = latest.prediction.recommended_action
        else:
            result["status"] = "unknown"
    else:
        result["latest_reading"] = None
        result["status"] = "no_data"
    
    return result


# =============================================================================
# TOOL 2: GET READING HISTORY
# =============================================================================

def get_reading_history(db: Session, equipment_name: str, num_readings = 5) -> dict:
    """
    Get historical sensor readings for trend analysis.
    
    Args:
        db: Database session
        equipment_name: Name of the equipment
        num_readings: Number of readings to retrieve (default 5)
        
    Returns:
        Dict with equipment name and list of historical readings
    """
    equipment = db.query(Equipment).filter(
        Equipment.name.ilike(f"%{equipment_name}%")
    ).first()
    
    if not equipment:
        return {"error": f"Equipment '{equipment_name}' not found"}
    
    # Get the requested number of readings (already ordered by recorded_at desc)
    num_readings = int(num_readings)
    readings = equipment.readings[:num_readings]
    
    return {
        "equipment_name": equipment.name,
        "num_readings": len(readings),
        "readings": [
            {
                "temperature_celsius": r.temperature_celsius,
                "vibration_mm_s": r.vibration_mm_s,
                "pressure_psi": r.pressure_psi,
                "operating_hours": r.operating_hours,
                "status": r.prediction.status if r.prediction else "unknown",
                "recorded_at": r.recorded_at.isoformat()
            }
            for r in readings
        ]
    }


# =============================================================================
# TOOL 3: CREATE MAINTENANCE TICKET
# =============================================================================

def create_maintenance_ticket(
    db: Session, 
    equipment_name: str, 
    priority: str, 
    description: str
) -> dict:
    """
    Create a maintenance ticket for equipment.
    
    Args:
        db: Database session
        equipment_name: Name of the equipment
        priority: Priority level (low, medium, high, critical)
        description: Description of the issue
        
    Returns:
        Dict with success status and ticket ID
    """
    equipment = db.query(Equipment).filter(
        Equipment.name.ilike(f"%{equipment_name}%")
    ).first()
    
    if not equipment:
        return {"error": f"Equipment '{equipment_name}' not found"}
    
    # Validate priority
    valid_priorities = ["low", "medium", "high", "critical"]
    if priority not in valid_priorities:
        return {"error": f"Invalid priority. Must be one of: {valid_priorities}"}
    
    # Create the ticket
    ticket = MaintenanceTicket(
        id=uuid.uuid4(),
        equipment_id=equipment.id,
        priority=priority,
        description=description,
        status="open",
        created_at=datetime.utcnow()
    )
    
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    
    return {
        "success": True,
        "ticket_id": str(ticket.id),
        "equipment_name": equipment.name,
        "priority": priority,
        "status": "open",
        "created_at": ticket.created_at.isoformat()
    }


# =============================================================================
# TOOL 4: SEND ALERT
# =============================================================================

def send_alert(recipient: str, message: str, urgency: str = "info") -> dict:
    """
    Send an alert notification (simulated for workshop).
    
    In a real application, this would integrate with:
    - Slack API
    - Email service (SendGrid, SES)
    - SMS (Twilio)
    - Push notifications
    
    Args:
        recipient: Who to alert (floor_manager, maintenance_team)
        message: The alert message
        urgency: Urgency level (info, warning, critical)
        
    Returns:
        Dict confirming the alert was sent
    """
    # Validate recipient
    valid_recipients = ["floor_manager", "maintenance_team"]
    if recipient not in valid_recipients:
        return {"error": f"Invalid recipient. Must be one of: {valid_recipients}"}
    
    # Validate urgency
    valid_urgencies = ["info", "warning", "critical"]
    if urgency not in valid_urgencies:
        urgency = "info"
    
    # Simulate sending the alert
    emoji = {"info": "ℹ️", "warning": "⚠️", "critical": "🚨"}
    print(f"\n{emoji.get(urgency, 'ℹ️')} ALERT to {recipient.upper()} [{urgency}]:")
    print(f"   {message}\n")
    
    return {
        "success": True,
        "recipient": recipient,
        "message": message,
        "urgency": urgency,
        "sent_at": datetime.utcnow().isoformat()
    }


# =============================================================================
# TOOL DISPATCHER
# =============================================================================

# Registry mapping tool names to their implementation functions
TOOL_FUNCTIONS = {
    "get_equipment_status": get_equipment_status,
    "get_reading_history": get_reading_history,
    "create_maintenance_ticket": create_maintenance_ticket,
    "send_alert": send_alert
}

# Tools that require database access
TOOLS_REQUIRING_DB = {"get_equipment_status", "get_reading_history", "create_maintenance_ticket"}


def execute_tool(tool_name: str, args: dict, db: Session = None) -> dict:
    """
    Execute a tool by name with given arguments.
    
    This is the dispatcher that routes tool calls to their implementations.
    
    Args:
        tool_name: Name of the tool to execute
        args: Dictionary of arguments to pass to the tool
        db: Database session (required for some tools)
        
    Returns:
        The result from the tool function
    """
    if tool_name not in TOOL_FUNCTIONS:
        return {"error": f"Unknown tool: {tool_name}"}
    
    func = TOOL_FUNCTIONS[tool_name]
    
    # Inject db session for tools that need it
    if tool_name in TOOLS_REQUIRING_DB:
        if db is None:
            return {"error": f"Tool '{tool_name}' requires database access but no session provided"}
        return func(db, **args)
    
    # Tools that don't need db
    return func(**args)
