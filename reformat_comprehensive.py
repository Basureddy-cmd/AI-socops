#!/usr/bin/env python3
"""
Comprehensive incident ID reformatting with all foreign key constraints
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

def reformat_incident_ids_comprehensive():
    """Reformat WAZUH incident IDs handling all foreign key constraints"""
    
    # Find all WAZUH incidents
    db = SessionLocal()
    try:
        wazuh_incidents = db.query(Incident).filter(Incident.incident_id.like('INC-WAZUH-%')).all()
        logger.info(f"Found {len(wazuh_incidents)} WAZUH incidents to reformat")
        incident_ids = [(inc.incident_id, inc.incident_id.replace('INC-WAZUH-', 'INC-')) for inc in wazuh_incidents]
    finally:
        db.close()
    
    # Process each incident individually
    success_count = 0
    for old_id, new_id in incident_ids:
        db = SessionLocal()
        try:
            # Check if new ID already exists
            existing = db.query(Incident).filter(Incident.incident_id == new_id).first()
            if existing:
                logger.warning(f"Target ID {new_id} already exists, skipping {old_id}")
                continue
            
            # Update all related tables that reference incident_id
            tables_updated = 0
            
            # Update incident_timeline
            timeline_entries = db.query(IncidentTimeline).filter(
                IncidentTimeline.incident_id == old_id
            ).all()
            for entry in timeline_entries:
                entry.incident_id = new_id
            tables_updated += len(timeline_entries)
            
            # Update incident_alerts (if exists)
            try:
                from database.models import IncidentAlert
                alert_entries = db.query(IncidentAlert).filter(
                    IncidentAlert.incident_id == old_id
                ).all()
                for entry in alert_entries:
                    entry.incident_id = new_id
                tables_updated += len(alert_entries)
            except ImportError:
                # IncidentAlert model doesn't exist, skip
                pass
            
            # Update incident itself
            incident = db.query(Incident).filter(Incident.incident_id == old_id).first()
            if incident:
                incident.incident_id = new_id
            
            # Commit this transaction
            db.commit()
            logger.info(f"Successfully reformatted: {old_id} -> {new_id} (updated {tables_updated} related records)")
            success_count += 1
            
        except Exception as e:
            logger.error(f"Error reformatting {old_id}: {e}")
            db.rollback()
        finally:
            db.close()
    
    logger.info(f"Successfully reformatted {success_count}/{len(incident_ids)} incidents")
    
    # Show final results
    db = SessionLocal()
    try:
        incidents = db.query(Incident).all()
        logger.info(f"\nFinal incident list ({len(incidents)} total):")
        for inc in incidents:
            logger.info(f"  {inc.incident_id}: {inc.status} - {inc.severity}")
        return success_count > 0
    finally:
        db.close()

if __name__ == "__main__":
    logger.info("=== Incident ID Reformatting (Comprehensive) ===")
    if reformat_incident_ids_comprehensive():
        logger.info("Reformatting completed successfully")
    else:
        logger.error("Reformatting failed")
        sys.exit(1)
