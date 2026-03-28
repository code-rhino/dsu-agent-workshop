"""
Seed script to populate the database with sample equipment and readings.

Run with: python -m backend.seed
"""

import uuid
from datetime import date, datetime, timedelta
import random

from .database import engine, SessionLocal
from .models import Base, Equipment, SensorReading, Prediction


def create_tables():
    """Create all database tables."""
    print("Creating tables...")
    Base.metadata.create_all(bind=engine)
    print("✅ Tables created")


def seed_equipment(db):
    """Create sample equipment."""
    equipment_data = [
        {
            "name": "CNC Machine #1",
            "type": "CNC Milling Machine",
            "location": "Building A, Floor 1",
            "installed_date": date(2020, 3, 15)
        },
        {
            "name": "CNC Machine #2",
            "type": "CNC Milling Machine",
            "location": "Building A, Floor 1",
            "installed_date": date(2021, 6, 22)
        },
        {
            "name": "Hydraulic Press",
            "type": "Industrial Press",
            "location": "Building A, Floor 2",
            "installed_date": date(2019, 11, 8)
        },
        {
            "name": "Conveyor Belt A",
            "type": "Conveyor System",
            "location": "Building B, Floor 1",
            "installed_date": date(2022, 1, 10)
        },
        {
            "name": "Industrial Robot Arm #1",
            "type": "6-Axis Robot",
            "location": "Building A, Floor 1",
            "installed_date": date(2023, 4, 5)
        }
    ]
    
    equipment_list = []
    for eq_data in equipment_data:
        eq = Equipment(
            id=uuid.uuid4(),
            **eq_data,
            created_at=datetime.utcnow()
        )
        db.add(eq)
        equipment_list.append(eq)
    
    db.commit()
    print(f"✅ Created {len(equipment_list)} equipment records")
    return equipment_list


def generate_reading_with_status(equipment_id, base_temp, base_vib, base_pressure, hours, recorded_at):
    """
    Generate a sensor reading with realistic values and appropriate status.
    
    Status is determined by thresholds:
    - Temperature: Normal < 85, Warning 85-95, Critical > 95
    - Vibration: Normal < 5, Warning 5-8, Critical > 8
    - Pressure: Normal 90-110, Warning outside, Critical < 70 or > 130
    """
    # Add some random variation
    temp = base_temp + random.uniform(-5, 5)
    vib = base_vib + random.uniform(-1, 1)
    pressure = base_pressure + random.uniform(-5, 5)
    
    # Determine status based on thresholds
    if temp > 95 or vib > 8 or pressure < 70 or pressure > 130:
        status = "critical"
        confidence = random.uniform(0.85, 0.95)
    elif temp > 85 or vib > 5 or pressure < 90 or pressure > 110:
        status = "warning"
        confidence = random.uniform(0.75, 0.90)
    else:
        status = "healthy"
        confidence = random.uniform(0.90, 0.99)
    
    # Generate reasoning based on status
    if status == "critical":
        reasoning = f"CRITICAL: Temperature at {temp:.1f}°C, vibration at {vib:.1f} mm/s, pressure at {pressure:.0f} PSI. Immediate attention required."
        action = "Stop equipment immediately and perform emergency maintenance inspection."
    elif status == "warning":
        reasoning = f"Warning indicators detected. Temperature: {temp:.1f}°C, vibration: {vib:.1f} mm/s, pressure: {pressure:.0f} PSI."
        action = "Schedule maintenance inspection within 24-48 hours. Monitor closely."
    else:
        reasoning = f"All parameters within normal range. Temperature: {temp:.1f}°C, vibration: {vib:.1f} mm/s, pressure: {pressure:.0f} PSI."
        action = "Continue normal operation. Next scheduled maintenance in 30 days."
    
    # Create reading
    reading = SensorReading(
        id=uuid.uuid4(),
        equipment_id=equipment_id,
        temperature_celsius=round(temp, 1),
        vibration_mm_s=round(vib, 2),
        pressure_psi=round(pressure, 1),
        operating_hours=hours,
        recorded_at=recorded_at
    )
    
    # Create prediction
    prediction = Prediction(
        id=uuid.uuid4(),
        reading_id=reading.id,
        status=status,
        confidence=round(confidence, 2),
        reasoning=reasoning,
        recommended_action=action,
        created_at=recorded_at
    )
    
    return reading, prediction


def seed_readings(db, equipment_list):
    """Generate sensor readings for each piece of equipment."""
    
    # Define base parameters for each equipment type
    # (equipment_name_contains, base_temp, base_vib, base_pressure, status_trend)
    equipment_profiles = {
        "CNC Machine #1": (92, 7.5, 105, "degrading"),  # This one is having issues
        "CNC Machine #2": (75, 3.5, 100, "healthy"),
        "Hydraulic Press": (70, 4.0, 115, "warning"),  # Slightly elevated pressure
        "Conveyor Belt": (55, 2.5, 95, "healthy"),
        "Robot Arm": (65, 3.0, 100, "healthy")
    }
    
    now = datetime.utcnow()
    total_readings = 0
    
    for equipment in equipment_list:
        # Find matching profile
        profile = None
        for name_pattern, params in equipment_profiles.items():
            if name_pattern in equipment.name:
                profile = params
                break
        
        if not profile:
            profile = (70, 3.0, 100, "healthy")  # Default
        
        base_temp, base_vib, base_pressure, trend = profile
        
        # Generate 10 readings over the past 10 hours
        for i in range(10):
            recorded_at = now - timedelta(hours=10-i)
            hours = 1500 + (i * 0.5)  # Simulated operating hours
            
            # Adjust base values based on trend
            if trend == "degrading":
                # Values get progressively worse for recent readings
                temp_adj = base_temp + (i * 0.5)
                vib_adj = base_vib + (i * 0.3)
            elif trend == "warning":
                temp_adj = base_temp + random.uniform(-2, 2)
                vib_adj = base_vib + random.uniform(-0.5, 0.5)
            else:
                temp_adj = base_temp
                vib_adj = base_vib
            
            reading, prediction = generate_reading_with_status(
                equipment.id, temp_adj, vib_adj, base_pressure, hours, recorded_at
            )
            
            db.add(reading)
            db.add(prediction)
            total_readings += 1
    
    db.commit()
    print(f"✅ Created {total_readings} sensor readings with predictions")


def main():
    """Main seeding function."""
    print("\n🌱 Seeding database...\n")
    
    # Create tables
    create_tables()
    
    # Create session
    db = SessionLocal()
    
    try:
        # Check if data already exists
        existing = db.query(Equipment).count()
        if existing > 0:
            print(f"⚠️ Database already has {existing} equipment records.")
            response = input("Clear and reseed? (y/n): ").strip().lower()
            if response == 'y':
                db.query(Prediction).delete()
                db.query(SensorReading).delete()
                db.query(Equipment).delete()
                db.commit()
                print("🗑️ Cleared existing data")
            else:
                print("Skipping seed")
                return
        
        # Seed data
        equipment = seed_equipment(db)
        seed_readings(db, equipment)
        
        print("\n✅ Database seeded successfully!")
        print("\nEquipment created:")
        for eq in equipment:
            print(f"  - {eq.name} ({eq.type})")
        
        print("\n🚀 Ready to start the server with:")
        print("   uvicorn backend.main:app --reload --port 8000\n")
        
    finally:
        db.close()


if __name__ == "__main__":
    main()
