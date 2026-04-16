#!/usr/bin/env python3
"""
Check the incident_alerts table structure
"""
import sys
import os
from dotenv import load_dotenv

# Load environment variables
project_root = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(project_root, '.env')
load_dotenv(env_path)

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from database.db_config import SessionLocal
from sqlalchemy import text
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def check_incident_alerts():
    """Check incident_alerts table structure and content"""
    
    db = SessionLocal()
    try:
        # Get table structure
        result = db.execute(text("""
            SELECT column_name, data_type, is_nullable 
            FROM information_schema.columns 
            WHERE table_name = 'incident_alerts' 
            ORDER BY ordinal_position
        """))
        
        columns = result.fetchall()
        logger.info("=== incident_alerts Table Structure ===")
        for col in columns:
            logger.info(f"  {col[0]}: {col[1]} (nullable: {col[2]})")
        
        # Get sample data
        result = db.execute(text("SELECT * FROM incident_alerts LIMIT 3"))
        rows = result.fetchall()
        
        logger.info(f"\n=== Sample Data ({len(rows)} records) ===")
        for i, row in enumerate(rows):
            logger.info(f"  Record {i+1}: {row}")
        
        # Check if there are any alerts with alert_id that matches our test
        result = db.execute(text("""
            SELECT alert_id, assigned_to, status 
            FROM incident_alerts 
            WHERE alert_id IS NOT NULL 
            LIMIT 5
        """))
        
        alert_records = result.fetchall()
        logger.info(f"\n=== Alert Records ({len(alert_records)} found) ===")
        for record in alert_records:
            logger.info(f"  {record}")
        
        return True
        
    except Exception as e:
        logger.error(f"Error checking incident_alerts: {e}")
        return False
    finally:
        db.close()

if __name__ == "__main__":
    check_incident_alerts()
