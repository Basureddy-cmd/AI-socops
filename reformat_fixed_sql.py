#!/usr/bin/env python3
"""
Reformat incident IDs using raw SQL with proper SQLAlchemy text()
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
from database.models import Incident
from sqlalchemy import text
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def reformat_with_fixed_sql():
    """Reformat incident IDs using raw SQL commands with text()"""
    db = SessionLocal()
    
    try:
        # Get all WAZUH incidents
        wazuh_incidents = db.query(Incident).filter(Incident.incident_id.like('INC-WAZUH-%')).all()
        logger.info(f"Found {len(wazuh_incidents)} WAZUH incidents to reformat")
        
        success_count = 0
        for incident in wazuh_incidents:
            old_id = incident.incident_id
            new_id = old_id.replace('INC-WAZUH-', 'INC-')
            
            try:
                # Check if new ID already exists
                existing = db.query(Incident).filter(Incident.incident_id == new_id).first()
                if existing:
                    logger.warning(f"Target ID {new_id} already exists, skipping {old_id}")
                    continue
                
                # Use raw SQL to update all related tables
                # Update incident_timeline
                db.execute(text(f"""
                    UPDATE incident_timeline 
                    SET incident_id = '{new_id}' 
                    WHERE incident_id = '{old_id}'
                """))
                
                # Update incident_alerts (if table exists)
                try:
                    db.execute(text(f"""
                        UPDATE incident_alerts 
                        SET incident_id = '{new_id}' 
                        WHERE incident_id = '{old_id}'
                    """))
                except Exception as e:
                    # Table might not exist or no records
                    pass
                
                # Update incidents table
                db.execute(text(f"""
                    UPDATE incidents 
                    SET incident_id = '{new_id}' 
                    WHERE incident_id = '{old_id}'
                """))
                
                db.commit()
                logger.info(f"Successfully reformatted: {old_id} -> {new_id}")
                success_count += 1
                
            except Exception as e:
                logger.error(f"Error reformatting {old_id}: {e}")
                db.rollback()
        
        logger.info(f"Successfully reformatted {success_count}/{len(wazuh_incidents)} incidents")
        
        # Show final results
        incidents = db.query(Incident).all()
        logger.info(f"\nFinal incident list ({len(incidents)} total):")
        for inc in incidents:
            logger.info(f"  {inc.incident_id}: {inc.status} - {inc.severity}")
        
        return success_count > 0
        
    except Exception as e:
        logger.error(f"Error during reformatting: {e}")
        db.rollback()
        return False
        
    finally:
        db.close()

if __name__ == "__main__":
    logger.info("=== Incident ID Reformatting (Fixed SQL) ===")
    if reformat_with_fixed_sql():
        logger.info("Reformatting completed successfully")
    else:
        logger.error("Reformatting failed")
        sys.exit(1)
