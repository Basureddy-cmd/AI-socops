#!/usr/bin/env python3
"""
Check what alert-related tables exist in the database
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

def check_alert_tables():
    """Check what alert-related tables exist"""
    
    db = SessionLocal()
    try:
        # Get all table names
        result = db.execute(text("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND (table_name LIKE '%alert%' OR table_name LIKE '%incident%')
            ORDER BY table_name
        """))
        
        tables = [row[0] for row in result.fetchall()]
        
        logger.info("=== Alert and Incident Related Tables ===")
        for table in tables:
            logger.info(f"  - {table}")
        
        # Check if incident_alerts_pg exists
        if 'incident_alerts_pg' in tables:
            logger.info("\n=== Checking incident_alerts_pg table ===")
            result = db.execute(text("SELECT COUNT(*) FROM incident_alerts_pg"))
            count = result.fetchone()[0]
            logger.info(f"  Records in incident_alerts_pg: {count}")
            
            if count > 0:
                result = db.execute(text("SELECT alert_id, assigned_to, status FROM incident_alerts_pg LIMIT 5"))
                rows = result.fetchall()
                logger.info("  Sample records:")
                for row in rows:
                    logger.info(f"    {row}")
        else:
            logger.warning("\nincident_alerts_pg table does not exist")
        
        # Check other potential alert tables
        potential_tables = [t for t in tables if 'alert' in t.lower()]
        logger.info(f"\n=== Checking Alert Tables ({len(potential_tables)} found) ===")
        
        for table in potential_tables:
            try:
                result = db.execute(text(f"SELECT COUNT(*) FROM {table}"))
                count = result.fetchone()[0]
                logger.info(f"  {table}: {count} records")
                
                if count > 0:
                    result = db.execute(text(f"SELECT * FROM {table} LIMIT 3"))
                    rows = result.fetchall()
                    columns = [desc[0] for desc in result.cursor.description]
                    logger.info(f"    Columns: {columns}")
                    for row in rows:
                        logger.info(f"    Sample: {row}")
                        
            except Exception as e:
                logger.warning(f"  Could not check {table}: {e}")
        
        return True
        
    except Exception as e:
        logger.error(f"Error checking tables: {e}")
        return False
    finally:
        db.close()

if __name__ == "__main__":
    check_alert_tables()
