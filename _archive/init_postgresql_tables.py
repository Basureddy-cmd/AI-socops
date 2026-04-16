#!/usr/bin/env python3
"""
Initialize PostgreSQL tables using SQLAlchemy models
"""
import sys
import os

# Add backend directory to path
sys.path.insert(0, os.path.abspath('backend'))

from database.db_config import init_db, engine
from database.models import Base
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    """Initialize the database tables"""
    try:
        logger.info("Initializing PostgreSQL database tables...")
        
        # Test connection
        with engine.connect() as conn:
            logger.info("✓ Database connection successful")
        
        # Create all tables
        init_db()
        
        logger.info("✅ Database initialization complete!")
        
    except Exception as e:
        logger.error(f"❌ Database initialization failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()