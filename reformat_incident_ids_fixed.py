#!/usr/bin/env python3
"""
Reformat incident IDs to use proper INC- prefix (fixed version)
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
from database.models import Incident, IncidentTimeline
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def reformat_incident_ids():
    """Reformat WAZUH incident IDs to INC- prefix"""
    db = SessionLocal()
    
    try:
        # Find all WAZUH incidents
        wazuh_incidents = db.query(Incident).filter(Incident.incident_id.like('INC-WAZUH-%')).all()
        logger.info(f"Found {len(wazuh_incidents)} WAZUH incidents to reformat")
        
        for incident in wazuh_incidents:
            old_id = incident.incident_id
            # Convert INC-WAZUH-20260408172946-A9B7C0 -> INC-20260408172946-A9B7C0
            new_id = old_id.replace('INC-WAZUH-', 'INC-')
            
            # Check if new ID already exists
            existing = db.query(Incident).filter(Incident.incident_id == new_id).first()
            if existing:
                logger.warning(f"Target ID {new_id} already exists, skipping {old_id}")
                continue
            
            # Update timeline entries FIRST
            timeline_entries = db.query(IncidentTimeline).filter(
                IncidentTimeline.incident_id == old_id
            ).all()
            
            for entry in timeline_entries:
                entry.incident_id = new_id
            
            logger.info(f"Updated {len(timeline_entries)} timeline entries for {old_id}")
            
            # Update incident ID
            incident.incident_id = new_id
            logger.info(f"Reformatted: {old_id} -> {new_id}")
        
        # Commit all changes at once
        db.commit()
        logger.info("Incident ID reformatting completed successfully")
        
        # Show final incident list
        incidents = db.query(Incident).all()
        logger.info(f"\nFinal incident list ({len(incidents)} total):")
        for inc in incidents:
            logger.info(f"  {inc.incident_id}: {inc.status} - {inc.severity}")
        
        return True
        
    except Exception as e:
        logger.error(f"Error reformatting incident IDs: {e}")
        db.rollback()
        return False
        
    finally:
        db.close()

if __name__ == "__main__":
    logger.info("=== Incident ID Reformatting (Fixed) ===")
    if reformat_incident_ids():
        logger.info("Reformatting completed successfully")
    else:
        logger.error("Reformatting failed")
        sys.exit(1)
