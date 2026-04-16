#!/usr/bin/env python3
"""
End-to-end test of the complete incident workflow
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
API_BASE = os.getenv("SOC_API_BASE_URL", "http://localhost:5000").rstrip("/")

def test_complete_workflow():
    """Test the complete incident workflow from creation to closure"""
    
    logger.info("=== Complete Incident Workflow Test ===")
    
    # Step 1: Create a new incident
    incident_id = create_test_incident()
    if not incident_id:
        logger.error("Failed to create test incident")
        return False
    
    logger.info(f"Created incident: {incident_id}")
    
    # Step 2: Test the full workflow
    workflow_steps = [
        {
            "step": "Assign Incident",
            "action": lambda: assign_incident(incident_id, "analyst_test"),
            "expected_status": "Investigating",
            "description": "Assign analyst to new incident (auto-moves to Investigating)"
        },
        {
            "step": "Start Investigation",
            "action": lambda: update_status(incident_id, "Investigating", "Starting investigation"),
            "expected_status": "Investigating",
            "description": "Confirm Investigating status"
        },
        {
            "step": "Add Investigation Notes",
            "action": lambda: add_note(incident_id, "Initial investigation notes"),
            "expected_status": "Investigating",
            "description": "Add timeline notes"
        },
        {
            "step": "Apply Containment",
            "action": lambda: update_status(incident_id, "Containment", "Threat contained, systems isolated"),
            "expected_status": "Containment",
            "description": "Move to Containment status"
        },
        {
            "step": "Resolve Incident",
            "action": lambda: update_status(incident_id, "Resolved", "Systems cleaned, threat eliminated"),
            "expected_status": "Resolved",
            "description": "Move to Resolved status"
        },
        {
            "step": "Close Incident",
            "action": lambda: update_status(incident_id, "Closed", "Incident documented and closed"),
            "expected_status": "Closed",
            "description": "Move to Closed status"
        }
    ]
    
    success_count = 0
    for i, step in enumerate(workflow_steps, 1):
        logger.info(f"\nStep {i}/{len(workflow_steps)}: {step['step']}")
        logger.info(f"  Description: {step['description']}")
        
        try:
            result = step["action"]()
            
            if result.get("success", False):
                logger.info(f"  PASS: {step['step']} completed successfully")
                
                # Verify status
                current_status = get_incident_status(incident_id)
                if current_status == step["expected_status"]:
                    logger.info(f"  PASS: Status correctly set to {current_status}")
                    success_count += 1
                else:
                    logger.error(f"  FAIL: Expected status {step['expected_status']}, got {current_status}")
            else:
                logger.error(f"  FAIL: {step['step']} failed - {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            logger.error(f"  FAIL: {step['step']} threw exception - {e}")
    
    # Step 3: Verify timeline entries
    logger.info(f"\n=== Verifying Timeline Entries ===")
    timeline_ok = verify_timeline(incident_id, len(workflow_steps))
    
    # Step 4: Clean up
    cleanup_incident(incident_id)
    
    # Results
    total_steps = len(workflow_steps)
    workflow_success = success_count == total_steps
    
    logger.info(f"\n=== Workflow Test Results ===")
    logger.info(f"Workflow Steps: {success_count}/{total_steps} passed")
    logger.info(f"Timeline Verification: {'PASS' if timeline_ok else 'FAIL'}")
    logger.info(f"Overall Result: {'PASS' if workflow_success and timeline_ok else 'FAIL'}")
    
    return workflow_success and timeline_ok

def create_test_incident():
    """Create a test incident for workflow testing"""
    db = SessionLocal()
    try:
        incident_id = f"WORKFLOW-TEST-{int(time.time())}"
        now = datetime.utcnow()
        incident = Incident(
            incident_id=incident_id,
            title="End-to-End Workflow Test Incident",
            description="This incident is testing the complete workflow from creation to closure",
            attack_type="Test Attack Pattern",
            attack_fingerprint="workflow-test-fingerprint",
            severity="Medium",
            priority="Medium",
            confidence_score=75,
            risk_score=60,
            status="New",
            assigned_to=None,
            first_alert_at=now,
            last_alert_at=now
        )
        db.add(incident)
        db.commit()
        return incident_id
    except Exception as e:
        logger.error(f"Error creating test incident: {e}")
        db.rollback()
        return None
    finally:
        db.close()

def assign_incident(incident_id, analyst):
    """Assign incident to analyst"""
    try:
        response = requests.post(
            f"{API_BASE}/api/incidents/{incident_id}/assign",
            json={"analyst": analyst},
            timeout=10
        )
        return response.json() if response.status_code == 200 else {"success": False, "error": f"HTTP {response.status_code}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def update_status(incident_id, status, reason):
    """Update incident status"""
    try:
        response = requests.put(
            f"{API_BASE}/api/incidents/{incident_id}/status",
            json={
                "status": status,
                "reason": reason,
                "analyst": "workflow_test_analyst"
            },
            timeout=10
        )
        return response.json() if response.status_code == 200 else {"success": False, "error": f"HTTP {response.status_code}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def add_note(incident_id, note):
    """Add a note to the incident timeline"""
    db = SessionLocal()
    try:
        timeline_entry = IncidentTimeline(
            incident_id=incident_id,
            event_type="note",
            description=note,
            actor="workflow_test_analyst",
            details={"note_type": "investigation"}
        )
        db.add(timeline_entry)
        db.commit()
        return {"success": True}
    except Exception as e:
        logger.error(f"Error adding note: {e}")
        db.rollback()
        return {"success": False, "error": str(e)}
    finally:
        db.close()

def get_incident_status(incident_id):
    """Get current incident status"""
    db = SessionLocal()
    try:
        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        return incident.status if incident else None
    finally:
        db.close()

def verify_timeline(incident_id, expected_entries):
    """Verify timeline entries were created"""
    db = SessionLocal()
    try:
        timeline = db.query(IncidentTimeline).filter(IncidentTimeline.incident_id == incident_id).all()
        
        logger.info(f"Timeline entries found: {len(timeline)}")
        
        for entry in timeline:
            logger.info(f"  - {entry.event_type}: {entry.description} by {entry.actor}")
        
        # Check for required event types
        required_events = {"state_transition", "note"}
        found_events = {entry.event_type for entry in timeline}
        
        missing_events = required_events - found_events
        if missing_events:
            logger.error(f"Missing timeline events: {missing_events}")
            return False
        
        logger.info("Timeline verification passed")
        return True
        
    except Exception as e:
        logger.error(f"Error verifying timeline: {e}")
        return False
    finally:
        db.close()

def cleanup_incident(incident_id):
    """Clean up test incident"""
    db = SessionLocal()
    try:
        # Remove timeline entries
        db.query(IncidentTimeline).filter(IncidentTimeline.incident_id == incident_id).delete()
        
        # Remove incident
        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        if incident:
            db.delete(incident)
        
        db.commit()
        logger.info(f"Cleaned up test incident: {incident_id}")
        
    except Exception as e:
        logger.error(f"Error cleaning up incident: {e}")
        db.rollback()
    finally:
        db.close()

def test_invalid_workflows():
    """Test invalid workflow scenarios"""
    logger.info("\n=== Testing Invalid Workflow Scenarios ===")
    
    # Create a test incident
    db = SessionLocal()
    try:
        incident_id = f"INVALID-TEST-{int(time.time())}"
        now = datetime.utcnow()
        incident = Incident(
            incident_id=incident_id,
            title="Invalid Workflow Test",
            description="Testing invalid workflow scenarios",
            attack_type="Test Attack",
            attack_fingerprint="invalid-test-fingerprint",
            severity="Low",
            priority="Low",
            confidence_score=50,
            risk_score=30,
            status="New",
            assigned_to=None,
            first_alert_at=now,
            last_alert_at=now
        )
        db.add(incident)
        db.commit()
        
        # Test invalid transitions
        invalid_scenarios = [
            {
                "name": "Skip from New to Resolved",
                "action": lambda: update_status(incident_id, "Resolved", "Trying to skip phases"),
                "should_fail": True
            },
            {
                "name": "Skip from New to Closed", 
                "action": lambda: update_status(incident_id, "Closed", "Trying to skip phases"),
                "should_fail": True
            },
            {
                "name": "Move from Closed to Investigating",
                "action": lambda: update_status(incident_id, "Investigating", "Trying to reopen"),
                "should_fail": True
            }
        ]
        
        success_count = 0
        for scenario in invalid_scenarios:
            logger.info(f"Testing: {scenario['name']}")
            result = scenario["action"]()
            
            if scenario["should_fail"]:
                if not result.get("success", False):
                    logger.info(f"  PASS: {scenario['name']} correctly rejected")
                    success_count += 1
                else:
                    logger.error(f"  FAIL: {scenario['name']} should have been rejected")
            else:
                if result.get("success", False):
                    logger.info(f"  PASS: {scenario['name']} correctly accepted")
                    success_count += 1
                else:
                    logger.error(f"  FAIL: {scenario['name']} should have been accepted")
        
        # Cleanup
        db.query(IncidentTimeline).filter(IncidentTimeline.incident_id == incident_id).delete()
        db.query(Incident).filter(Incident.incident_id == incident_id).delete()
        db.commit()
        
        logger.info(f"Invalid workflow tests: {success_count}/{len(invalid_scenarios)} passed")
        return success_count == len(invalid_scenarios)
        
    except Exception as e:
        logger.error(f"Error in invalid workflow tests: {e}")
        return False
    finally:
        db.close()

if __name__ == "__main__":
    logger.info("=== End-to-End Incident Workflow Testing ===")
    
    # Test complete workflow
    workflow_ok = test_complete_workflow()
    
    # Test invalid scenarios
    invalid_ok = test_invalid_workflows()
    
    if workflow_ok and invalid_ok:
        logger.info("\n=== ALL WORKFLOW TESTS PASSED! ===")
        logger.info("Incident management system is working correctly")
        logger.info("All phases of the incident lifecycle are functioning as expected")
    else:
        logger.error("\n=== SOME WORKFLOW TESTS FAILED ===")
        logger.error("Please check the incident management system")
        sys.exit(1)
