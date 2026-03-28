"""
Pydantic schemas for API request/response validation.

These define the shape of JSON data going in and out of the API.
"""

from datetime import date, datetime
from uuid import UUID
from typing import Optional

from pydantic import BaseModel, Field


# =============================================================================
# EQUIPMENT SCHEMAS
# =============================================================================

class EquipmentBase(BaseModel):
    """Base schema for equipment data."""
    name: str
    type: str
    location: str
    installed_date: date


class EquipmentCreate(EquipmentBase):
    """Schema for creating new equipment."""
    pass


class EquipmentRead(EquipmentBase):
    """Schema for reading equipment data."""
    id: UUID
    created_at: datetime

    model_config = {"from_attributes": True}


# =============================================================================
# PREDICTION SCHEMAS
# =============================================================================

class PredictionRead(BaseModel):
    """Schema for reading prediction data."""
    id: UUID
    status: str
    confidence: float
    reasoning: str
    recommended_action: str
    created_at: datetime

    model_config = {"from_attributes": True}


# =============================================================================
# SENSOR READING SCHEMAS
# =============================================================================

class SensorReadingBase(BaseModel):
    """Base schema for sensor readings."""
    temperature_celsius: float = Field(ge=-50, le=500)
    vibration_mm_s: float = Field(ge=0)
    pressure_psi: float = Field(ge=0)
    operating_hours: float = Field(ge=0)


class SensorReadingCreate(SensorReadingBase):
    """Schema for creating a new sensor reading."""
    equipment_id: UUID


class SensorReadingRead(SensorReadingBase):
    """Schema for reading sensor data with optional prediction."""
    id: UUID
    equipment_id: UUID
    recorded_at: datetime
    prediction: Optional[PredictionRead] = None

    model_config = {"from_attributes": True}


# =============================================================================
# MAINTENANCE TICKET SCHEMAS
# =============================================================================

class MaintenanceTicketRead(BaseModel):
    """Schema for reading maintenance ticket data."""
    id: UUID
    equipment_id: UUID
    priority: str
    description: str
    status: str
    created_at: datetime
    resolved_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


# =============================================================================
# AGENT SCHEMAS
# =============================================================================

class AgentQuery(BaseModel):
    """Schema for agent query requests."""
    query: str = Field(min_length=1, max_length=1000)


class AgentResponse(BaseModel):
    """Schema for agent query responses."""
    query: str
    response: str
    iterations: int = 0
