"""
Tool definitions for the AI Agent.

Each tool is defined as a dictionary with:
- name: Unique identifier for the tool
- description: What the tool does (LLM reads this to decide when to use it)
- parameters: JSON Schema defining the expected arguments

The LLM will read these definitions and decide which tool to call based on
the user's query and the tool descriptions.
"""

TOOLS = [
    {
        "name": "get_equipment_status",
        "description": """Get the current status and latest sensor reading for a piece of equipment. 
Use this tool when the user asks about a specific machine's condition, status, health, 
or current readings. Returns equipment details plus the most recent sensor data 
including temperature, vibration, pressure, and the AI-predicted status.""",
        "parameters": {
            "type": "object",
            "properties": {
                "equipment_name": {
                    "type": "string",
                    "description": "The name of the equipment to check (e.g., 'CNC Machine #1', 'Hydraulic Press')"
                }
            },
            "required": ["equipment_name"]
        }
    },
    {
        "name": "get_reading_history",
        "description": """Get historical sensor readings for a piece of equipment for trend analysis.
Use this tool when you need to analyze trends, check if a problem is new or ongoing,
or compare current readings to historical data. Returns the last N readings with
timestamps, sensor values, and status predictions.""",
        "parameters": {
            "type": "object",
            "properties": {
                "equipment_name": {
                    "type": "string",
                    "description": "The name of the equipment to get history for"
                },
                "num_readings": {
                    "type": "integer",
                    "description": "Number of historical readings to retrieve (default: 5)",
                    "default": 5
                }
            },
            "required": ["equipment_name"]
        }
    },
    {
        "name": "create_maintenance_ticket",
        "description": """Create a maintenance ticket for equipment that needs attention.
Use this tool when the user requests maintenance, when you've analyzed data and 
determined there's a problem, or when equipment is in warning/critical status.
The ticket will be stored in the database for the maintenance team to address.""",
        "parameters": {
            "type": "object",
            "properties": {
                "equipment_name": {
                    "type": "string",
                    "description": "The name of the equipment needing maintenance"
                },
                "priority": {
                    "type": "string",
                    "enum": ["low", "medium", "high", "critical"],
                    "description": "Priority level based on severity"
                },
                "description": {
                    "type": "string",
                    "description": "Detailed description of the issue and recommended action"
                }
            },
            "required": ["equipment_name", "priority", "description"]
        }
    },
    {
        "name": "send_alert",
        "description": """Send an alert notification to a staff member or team.
Use this tool for urgent situations that need immediate attention, or when 
the user explicitly requests that someone be notified. Alerts can be sent
to floor_manager or maintenance_team with different urgency levels.""",
        "parameters": {
            "type": "object",
            "properties": {
                "recipient": {
                    "type": "string",
                    "description": "Who to alert: 'floor_manager' or 'maintenance_team'",
                    "enum": ["floor_manager", "maintenance_team"]
                },
                "message": {
                    "type": "string",
                    "description": "The alert message content"
                },
                "urgency": {
                    "type": "string",
                    "enum": ["info", "warning", "critical"],
                    "description": "Urgency level of the alert (default: info)",
                    "default": "info"
                }
            },
            "required": ["recipient", "message"]
        }
    }
]


def get_tool_by_name(name: str) -> dict | None:
    """
    Get a tool definition by its name.
    
    Args:
        name: The tool name to look up
        
    Returns:
        The tool definition dict, or None if not found
    """
    for tool in TOOLS:
        if tool["name"] == name:
            return tool
    return None


def list_tool_names() -> list[str]:
    """Return a list of all available tool names."""
    return [tool["name"] for tool in TOOLS]
