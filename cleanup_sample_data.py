#!/usr/bin/env python3
"""
Clean up sample/demo data from the SOC platform database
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

def cleanup_sample_data():
    """Remove sample/demo incidents and clean up incident IDs"""
    db = SessionLocal()
    
    try:
        # Count total incidents before cleanup
        total_before = db.query(Incident).count()
        logger.info(f"Total incidents before cleanup: {total_before}")
        
        # Remove obvious sample/demo incidents
        sample_patterns = [
            'Web Application Attack',
            'Suspicious Login Activity',
            'Malware Detected',
            'Network Intrusion',
            'Data Exfiltration',
            'SQL Injection Attempt',
            'Brute Force Attack',
            'Phishing Campaign',
            'Ransomware Activity',
            'DDoS Attack',
            'example',
            'demo',
            'test',
            'sample'
        ]
        
        # Build query to find sample incidents
        from sqlalchemy import or_
        sample_query = db.query(Incident).filter(
            or_(
                *[Incident.title.ilike(f'%{pattern}%') for pattern in sample_patterns],
                *[Incident.description.ilike(f'%{pattern}%') for pattern in sample_patterns],
                Incident.title.like('%Web Application%'),
                Incident.title.like('%Suspicious%'),
                Incident.title.like('%Malware%')
            )
        )
        
        sample_incidents = sample_query.all()
        logger.info(f"Found {len(sample_incidents)} sample/demo incidents")
        
        # Remove sample incidents and their timeline
        for incident in sample_incidents:
            # Remove timeline entries first
            db.query(IncidentTimeline).filter(
                IncidentTimeline.incident_id == incident.incident_id
            ).delete()
            
            # Remove the incident
            db.delete(incident)
            logger.info(f"Removed sample incident: {incident.incident_id} - {incident.title}")
        
        # Clean up incident IDs to use proper format
        wazuh_incidents = db.query(Incident).filter(Incident.incident_id.like('WAZUH-%')).all()
        logger.info(f"Found {len(wazuh_incidents)} WAZUH incidents to reformat")
        
        for incident in wazuh_incidents:
            old_id = incident.incident_id
            new_id = f"INC-{old_id[6:]}"  # Remove 'WAZUH-' prefix
            incident.incident_id = new_id
            logger.info(f"Reformatted incident ID: {old_id} -> {new_id}")
        
        # Commit changes
        db.commit()
        
        # Count total incidents after cleanup
        total_after = db.query(Incident).count()
        logger.info(f"Total incidents after cleanup: {total_after}")
        logger.info(f"Removed {total_before - total_after} incidents")
        
        # Show remaining incidents
        remaining = db.query(Incident).all()
        logger.info("\nRemaining incidents:")
        for inc in remaining[:10]:  # Show first 10
            logger.info(f"  {inc.incident_id}: {inc.title} ({inc.status})")
        
        if len(remaining) > 10:
            logger.info(f"  ... and {len(remaining) - 10} more")
        
        return True
        
    except Exception as e:
        logger.error(f"Error during cleanup: {e}")
        db.rollback()
        return False
        
    finally:
        db.close()

def check_incident_quality():
    """Check the quality of remaining incidents"""
    db = SessionLocal()
    
    try:
        incidents = db.query(Incident).all()
        
        logger.info("\n=== Incident Quality Report ===")
        logger.info(f"Total incidents: {len(incidents)}")
        
        # Status distribution
        status_counts = {}
        severity_counts = {}
        
        for inc in incidents:
            status_counts[inc.status] = status_counts.get(inc.status, 0) + 1
            severity_counts[inc.severity] = severity_counts.get(inc.severity, 0) + 1
        
        logger.info("\nStatus Distribution:")
        for status, count in status_counts.items():
            logger.info(f"  {status}: {count}")
        
        logger.info("\nSeverity Distribution:")
        for severity, count in severity_counts.items():
            logger.info(f"  {severity}: {count}")
        
        # Check for potential remaining sample data
        suspicious = []
        for inc in incidents:
            if any(keyword in inc.title.lower() for keyword in ['test', 'demo', 'example', 'sample']):
                suspicious.append(inc.incident_id)
        
        if suspicious:
            logger.warning(f"\nSuspicious incidents still found: {suspicious}")
        else:
            logger.info("\nNo suspicious incidents found")
        
        return True
        
    except Exception as e:
        logger.error(f"Error checking quality: {e}")
        return False
        
    finally:
        db.close()

if __name__ == "__main__":
    logger.info("=== SOC Platform Data Cleanup ===")
    
    # Clean up sample data
    if cleanup_sample_data():
        logger.info("Sample data cleanup completed successfully")
        
        # Check data quality
        check_incident_quality()
    else:
        logger.error("Sample data cleanup failed")
        sys.exit(1)
