"""
SQLAlchemy models for the Equipment Health Monitor.

These classes define the database tables and their relationships.
Each class becomes a table in PostgreSQL.
"""

import uuid
from datetime import date, datetime
from typing import Optional

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for all models."""
    pass


class Equipment(Base):
    """
    Represents a piece of equipment on the factory floor.
    
    Examples: CNC Machine, Hydraulic Press, Conveyor Belt
    """
    __tablename__ = "equipment"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100))
    type: Mapped[str] = mapped_column(String(50))
    location: Mapped[str] = mapped_column(String(100))
    installed_date: Mapped[date]
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    # Relationship: one equipment has many readings
    # order_by ensures we get newest readings first
    readings: Mapped[list["SensorReading"]] = relationship(
        back_populates="equipment",
        order_by="desc(SensorReading.recorded_at)"
    )
    
    # Relationship: one equipment has many tickets
    tickets: Mapped[list["MaintenanceTicket"]] = relationship(
        back_populates="equipment",
        order_by="desc(MaintenanceTicket.created_at)"
    )


class SensorReading(Base):
    """
    A single sensor reading from a piece of equipment.
    
    Contains temperature, vibration, pressure, and operating hours.
    Each reading can have an AI-generated prediction.
    """
    __tablename__ = "sensor_readings"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    equipment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("equipment.id"))
    temperature_celsius: Mapped[float]
    vibration_mm_s: Mapped[float]
    pressure_psi: Mapped[float]
    operating_hours: Mapped[float]
    recorded_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    # Relationships
    equipment: Mapped["Equipment"] = relationship(back_populates="readings")
    
    # uselist=False means one-to-one: each reading has exactly one prediction
    prediction: Mapped[Optional["Prediction"]] = relationship(
        back_populates="reading",
        uselist=False
    )


class Prediction(Base):
    """
    AI-generated prediction for a sensor reading.
    
    Contains status (healthy/warning/critical), confidence score,
    reasoning, and recommended action.
    """
    __tablename__ = "predictions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    reading_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sensor_readings.id"),
        unique=True  # Ensures one prediction per reading
    )
    status: Mapped[str] = mapped_column(String(20))  # healthy, warning, critical
    confidence: Mapped[float]
    reasoning: Mapped[str] = mapped_column(Text)
    recommended_action: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    # Relationship back to reading
    reading: Mapped["SensorReading"] = relationship(back_populates="prediction")


class MaintenanceTicket(Base):
    """
    A maintenance ticket created by the AI agent.
    
    This is created when the agent determines equipment needs attention.
    """
    __tablename__ = "maintenance_tickets"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    equipment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("equipment.id"))
    priority: Mapped[str] = mapped_column(String(20))  # low, medium, high, critical
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="open")  # open, in_progress, resolved
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)

    # Relationship back to equipment
    equipment: Mapped["Equipment"] = relationship(back_populates="tickets")
