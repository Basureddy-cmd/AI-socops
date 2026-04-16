"""
Database Configuration
PostgreSQL connection and session management
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, scoped_session
import logging

logger = logging.getLogger(__name__)

# Database URL from environment or default to local PostgreSQL
DATABASE_URL = os.getenv(
    'DATABASE_URL',
    'postgresql://soc_analyst:soc_secure_2026@localhost:5432/soc_platform_enhanced'
)

# Create SQLAlchemy engine
engine = create_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,  # Verify connections before using
    echo=False  # Set to True for SQL query logging
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create scoped session for thread safety
db_session = scoped_session(SessionLocal)

# Base class for declarative models
Base = declarative_base()


def get_db():
    """
    Dependency function for getting database session
    Usage in Flask routes:
        db = get_db()
        try:
            # Use db session
            pass
        finally:
            db.close()
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Initialize database - create all tables"""
    from database.models import (
        Incident, IncidentAlert, IncidentTimeline, IncidentNote,
        IncidentTag, IncidentPlaybook, IncidentEscalation,
        IncidentThreatIntel, IncidentCampaignLink, IncidentFalsePositive
    )
    
    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully")


def drop_db():
    """Drop all database tables - USE WITH CAUTION"""
    logger.warning("Dropping all database tables...")
    Base.metadata.drop_all(bind=engine)
    logger.warning("All database tables dropped")


def get_db_session():
    """Get a new database session"""
    return SessionLocal()
