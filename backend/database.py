"""
Database connection and session management.

This module sets up the SQLAlchemy engine and provides a dependency
for FastAPI to get database sessions.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Connection string format: postgresql://user:password@host:port/database
DATABASE_URL = "postgresql://workshop:workshop123@localhost:5432/equipment_health"

# Create the SQLAlchemy engine
# echo=True would log all SQL statements (useful for debugging)
engine = create_engine(DATABASE_URL, echo=False)

# SessionLocal is a factory for creating database sessions
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """
    FastAPI dependency that provides a database session.
    
    This is a generator function that:
    1. Creates a new session
    2. Yields it to the endpoint
    3. Closes it when the request is done
    
    Usage in FastAPI:
        @app.get("/items")
        def get_items(db: Session = Depends(get_db)):
            return db.query(Item).all()
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
