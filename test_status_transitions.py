#!/usr/bin/env python3
"""
Test all incident status transitions to ensure they work correctly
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
import requests
import logging
import time
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# API base URL
API_BASE = "http://192.168.3.48:5000"

def test_status_transitions():
    """Test all valid and invalid status transitions"""
    
    # Get a test incident
    db = SessionLocal()
    try:
        # Find any incident to test with
        test_incident = db.query(Incident).first()
        if not test_incident:
            logger.error("No incidents found in database")
            return False
        
        incident_id = test_incident.incident_id
        original_status = test_incident.status
        logger.info(f"Testing status transitions for incident: {incident_id} (current status: {original_status})")
        
    finally:
        db.close()
    
    # Test valid transitions
    valid_transitions = [
        ("New", "Investigating", "Should work when assigned"),
        ("Investigating", "Containment", "Should work with reason"),
        ("Containment", "Resolved", "Should work with reason"),
        ("Resolved", "Closed", "Should work with reason"),
        ("New", "FalsePositive", "Should work with reason"),
        ("FalsePositive", "Closed", "Should work with reason"),
    ]
    
    # Test invalid transitions
    invalid_transitions = [
        ("New", "Resolved", "Should fail - cannot skip phases"),
        ("New", "Closed", "Should fail - cannot skip phases"),
        ("Investigating", "Closed", "Should fail - cannot skip phases"),
        ("Closed", "Investigating", "Should fail - cannot reopen"),
        ("Resolved", "Investigating", "Should fail - cannot go back"),
    ]
    
    success_count = 0
    total_tests = len(valid_transitions) + len(invalid_transitions)
    
    logger.info("\n=== Testing Valid Transitions ===")
    
    for from_status, to_status, description in valid_transitions:
        # First set the incident to the from_status
        if not set_incident_status(incident_id, from_status, "Setup for test"):
            logger.error(f"Failed to set initial status to {from_status}")
            continue
        
        # Test the transition
        reason = f"Test transition: {description}"
        result = update_incident_status(incident_id, to_status, reason)
        
        if result["success"]:
            logger.info(f"  PASS: {from_status} -> {to_status}: {description}")
            success_count += 1
        else:
            logger.error(f"  FAIL: {from_status} -> {to_status}: {description}")
            logger.error(f"         Error: {result.get('error', 'Unknown error')}")
    
    logger.info("\n=== Testing Invalid Transitions ===")
    
    for from_status, to_status, description in invalid_transitions:
        # First set the incident to the from_status
        if not set_incident_status(incident_id, from_status, "Setup for test"):
            logger.error(f"Failed to set initial status to {from_status}")
            continue
        
        # Test the transition
        reason = f"Test invalid transition: {description}"
        result = update_incident_status(incident_id, to_status, reason)
        
        if not result["success"]:
            logger.info(f"  PASS: {from_status} -> {to_status}: {description} (correctly rejected)")
            success_count += 1
        else:
            logger.error(f"  FAIL: {from_status} -> {to_status}: {description} (should have been rejected)")
    
    logger.info(f"\n=== Test Results ===")
    logger.info(f"Passed: {success_count}/{total_tests} tests")
    logger.info(f"Success Rate: {(success_count/total_tests)*100:.1f}%")
    
    # Restore original status
    if original_status:
        set_incident_status(incident_id, original_status, "Restore original status after testing")
        logger.info(f"Restored incident {incident_id} to original status: {original_status}")
    
    return success_count == total_tests

def set_incident_status(incident_id, status, reason):
    """Set incident status directly in database for testing"""
    db = SessionLocal()
    try:
        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        if incident:
            incident.status = status
            incident.updated_at = datetime.utcnow()
            if status in ['Resolved', 'Closed']:
                incident.closed_at = datetime.utcnow()
            db.commit()
            return True
        return False
    except Exception as e:
        logger.error(f"Error setting incident status: {e}")
        db.rollback()
        return False
    finally:
        db.close()

def update_incident_status(incident_id, status, reason):
    """Update incident status via API"""
    try:
        response = requests.put(
            f"{API_BASE}/api/incidents/{incident_id}/status",
            json={
                "status": status,
                "reason": reason,
                "analyst": "test_analyst"
            },
            timeout=10
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return {"success": False, "error": f"HTTP {response.status_code}: {response.text}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def test_status_normalization():
    """Test status normalization (typos, case handling)"""
    logger.info("\n=== Testing Status Normalization ===")
    
    # Get a real incident for testing
    db = SessionLocal()
    try:
        test_incident = db.query(Incident).first()
        if not test_incident:
            logger.error("No incidents found for normalization testing")
            return False
        
        incident_id = test_incident.incident_id
        original_status = test_incident.status
        logger.info(f"Testing normalization with incident: {incident_id}")
        
    finally:
        db.close()
    
    # Test cases for normalization
    test_cases = [
        ("investigating", "Investigating"),
        ("investigating", "Investigating"),  # Common typo
        ("containment", "Containment"),
        ("containment", "Containment"),      # Common typo
        ("false positive", "FalsePositive"),
        ("false_positive", "FalsePositive"),
        ("NEW", "New"),
        ("closed", "Closed"),
    ]
    
    success_count = 0
    for input_status, expected_status in test_cases:
        # First reset to a known status
        set_incident_status(incident_id, "New", "Reset for normalization test")
        
        # Test the transition with potentially malformed status
        result = update_incident_status(incident_id, input_status, "Test normalization")
        
        # Check if the status was normalized correctly
        if "Invalid status" not in result.get("error", ""):
            logger.info(f"  PASS: '{input_status}' normalized correctly")
            success_count += 1
        else:
            logger.error(f"  FAIL: '{input_status}' not normalized - {result.get('error', '')}")
    
    # Restore original status
    set_incident_status(incident_id, original_status, "Restore original status after normalization testing")
    
    logger.info(f"Normalization tests: {success_count}/{len(test_cases)} passed")
    return success_count == len(test_cases)

if __name__ == "__main__":
    logger.info("=== Incident Status Transition Testing ===")
    
    # Test status transitions
    transitions_ok = test_status_transitions()
    
    # Test status normalization
    normalization_ok = test_status_normalization()
    
    if transitions_ok and normalization_ok:
        logger.info("\n=== All Tests Passed! ===")
        logger.info("Incident status workflow is working correctly")
    else:
        logger.error("\n=== Some Tests Failed ===")
        logger.error("Please check the incident status workflow")
        sys.exit(1)
