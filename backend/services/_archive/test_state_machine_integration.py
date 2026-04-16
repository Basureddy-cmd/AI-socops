"""
Integration tests for Incident State Machine
Tests actual state transitions with database operations
"""
from datetime import datetime
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.services.incident_manager import IncidentManager, VALID_TRANSITIONS
from backend.database.db_config import get_db_session
from backend.database.models import Incident, IncidentTimeline, IncidentTag, IncidentFalsePositive


def cleanup_test_incidents(session):
    """Clean up test incidents from database"""
    test_incidents = session.query(Incident).filter(
        Incident.incident_id.like('INC-TEST-%')
    ).all()
    
    for incident in test_incidents:
        # Delete related records
        session.query(IncidentTimeline).filter(
            IncidentTimeline.incident_id == incident.incident_id
        ).delete()
        session.query(IncidentTag).filter(
            IncidentTag.incident_id == incident.incident_id
        ).delete()
        session.query(IncidentFalsePositive).filter(
            IncidentFalsePositive.incident_id == incident.incident_id
        ).delete()
        
        # Delete incident
        session.delete(incident)
    
    session.commit()


def create_test_incident(session, incident_id="INC-TEST-000001", status="New"):
    """Create a test incident in the database"""
    incident = Incident(
        incident_id=incident_id,
        title="Test Incident for State Machine",
        description="Testing state transitions",
        attack_type="ssh_brute_force",
        attack_fingerprint="test_fingerprint_123",
        severity="High",
        priority="High",
        confidence_score=85,
        risk_score=75,
        status=status,
        alert_count=5,
        first_alert_at=datetime.utcnow(),
        last_alert_at=datetime.utcnow()
    )
    
    session.add(incident)
    session.commit()
    
    return incident


def test_valid_transition_new_to_investigating():
    """Test valid transition: New → Investigating"""
    print("\nTest: New → Investigating")
    
    manager = IncidentManager()
    session = get_db_session()
    
    try:
        # Clean up any existing test data
        cleanup_test_incidents(session)
        
        # Create test incident in New state
        incident = create_test_incident(session, "INC-TEST-000001", "New")
        
        # Transition to Investigating
        result = manager.transition_state(
            incident_id="INC-TEST-000001",
            new_state="Investigating",
            actor="test_analyst",
            reason="Starting investigation"
        )
        
        # Verify success
        assert result['success'] == True
        assert result['old_state'] == 'New'
        assert result['new_state'] == 'Investigating'
        
        # Verify database update
        updated_incident = session.query(Incident).filter(
            Incident.incident_id == "INC-TEST-000001"
        ).first()
        
        assert updated_incident.status == 'Investigating'
        
        # Verify timeline entry was created
        timeline_entries = session.query(IncidentTimeline).filter(
            IncidentTimeline.incident_id == "INC-TEST-000001",
            IncidentTimeline.event_type == 'state_transition'
        ).all()
        
        assert len(timeline_entries) > 0
        
        print("  ✓ Transition successful")
        print("  ✓ Database updated correctly")
        print("  ✓ Timeline entry created")
        
    finally:
        cleanup_test_incidents(session)
        session.close()


def test_valid_transition_investigating_to_resolved():
    """Test valid transition: Investigating → Resolved"""
    print("\nTest: Investigating → Resolved")
    
    manager = IncidentManager()
    session = get_db_session()
    
    try:
        cleanup_test_incidents(session)
        
        # Create test incident in Investigating state
        incident = create_test_incident(session, "INC-TEST-000002", "Investigating")
        
        # Transition to Resolved
        result = manager.transition_state(
            incident_id="INC-TEST-000002",
            new_state="Resolved",
            actor="test_analyst",
            reason="Threat mitigated"
        )
        
        assert result['success'] == True
        assert result['old_state'] == 'Investigating'
        assert result['new_state'] == 'Resolved'
        
        # Verify database update
        updated_incident = session.query(Incident).filter(
            Incident.incident_id == "INC-TEST-000002"
        ).first()
        
        assert updated_incident.status == 'Resolved'
        
        print("  ✓ Transition successful")
        print("  ✓ Database updated correctly")
        
    finally:
        cleanup_test_incidents(session)
        session.close()


def test_valid_transition_resolved_to_closed():
    """Test valid transition: Resolved → Closed"""
    print("\nTest: Resolved → Closed")
    
    manager = IncidentManager()
    session = get_db_session()
    
    try:
        cleanup_test_incidents(session)
        
        # Create test incident in Resolved state
        incident = create_test_incident(session, "INC-TEST-000003", "Resolved")
        
        # Transition to Closed
        result = manager.transition_state(
            incident_id="INC-TEST-000003",
            new_state="Closed",
            actor="system",
            reason="Auto-closed after 7 days"
        )
        
        assert result['success'] == True
        assert result['old_state'] == 'Resolved'
        assert result['new_state'] == 'Closed'
        
        # Verify database update
        updated_incident = session.query(Incident).filter(
            Incident.incident_id == "INC-TEST-000003"
        ).first()
        
        assert updated_incident.status == 'Closed'
        assert updated_incident.closed_at is not None
        
        print("  ✓ Transition successful")
        print("  ✓ Database updated correctly")
        print("  ✓ closed_at timestamp set")
        
    finally:
        cleanup_test_incidents(session)
        session.close()


def test_valid_transition_to_false_positive():
    """Test valid transition: Investigating → FalsePositive"""
    print("\nTest: Investigating → FalsePositive")
    
    manager = IncidentManager()
    session = get_db_session()
    
    try:
        cleanup_test_incidents(session)
        
        # Create test incident in Investigating state
        incident = create_test_incident(session, "INC-TEST-000004", "Investigating")
        
        # Transition to FalsePositive
        result = manager.transition_state(
            incident_id="INC-TEST-000004",
            new_state="FalsePositive",
            actor="test_analyst",
            reason="Determined to be benign activity"
        )
        
        assert result['success'] == True
        assert result['old_state'] == 'Investigating'
        assert result['new_state'] == 'FalsePositive'
        
        # Verify database update
        updated_incident = session.query(Incident).filter(
            Incident.incident_id == "INC-TEST-000004"
        ).first()
        
        assert updated_incident.status == 'FalsePositive'
        
        # Verify False Positive tag was added
        fp_tag = session.query(IncidentTag).filter(
            IncidentTag.incident_id == "INC-TEST-000004",
            IncidentTag.tag == "False Positive"
        ).first()
        
        assert fp_tag is not None
        
        # Verify false positive record was created
        fp_record = session.query(IncidentFalsePositive).filter(
            IncidentFalsePositive.incident_id == "INC-TEST-000004"
        ).first()
        
        assert fp_record is not None
        assert fp_record.reason == "Determined to be benign activity"
        
        print("  ✓ Transition successful")
        print("  ✓ Database updated correctly")
        print("  ✓ False Positive tag added")
        print("  ✓ False positive record created")
        
    finally:
        cleanup_test_incidents(session)
        session.close()


def test_invalid_transition_new_to_closed():
    """Test invalid transition: New → Closed (should fail)"""
    print("\nTest: Invalid transition New → Closed")
    
    manager = IncidentManager()
    session = get_db_session()
    
    try:
        cleanup_test_incidents(session)
        
        # Create test incident in New state
        incident = create_test_incident(session, "INC-TEST-000005", "New")
        
        # Attempt invalid transition to Closed
        result = manager.transition_state(
            incident_id="INC-TEST-000005",
            new_state="Closed",
            actor="test_analyst"
        )
        
        # Verify failure
        assert result['success'] == False
        assert 'Invalid transition' in result['message']
        
        # Verify database was NOT updated
        unchanged_incident = session.query(Incident).filter(
            Incident.incident_id == "INC-TEST-000005"
        ).first()
        
        assert unchanged_incident.status == 'New'  # Should still be New
        
        print("  ✓ Invalid transition correctly rejected")
        print("  ✓ Database unchanged")
        
    finally:
        cleanup_test_incidents(session)
        session.close()


def test_invalid_transition_from_closed():
    """Test invalid transition: Closed → any state (terminal state)"""
    print("\nTest: Invalid transition from Closed (terminal state)")
    
    manager = IncidentManager()
    session = get_db_session()
    
    try:
        cleanup_test_incidents(session)
        
        # Create test incident in Closed state
        incident = create_test_incident(session, "INC-TEST-000006", "Closed")
        
        # Attempt transition from Closed (should fail)
        result = manager.transition_state(
            incident_id="INC-TEST-000006",
            new_state="Investigating",
            actor="test_analyst"
        )
        
        # Verify failure
        assert result['success'] == False
        assert 'Invalid transition' in result['message']
        
        # Verify database was NOT updated
        unchanged_incident = session.query(Incident).filter(
            Incident.incident_id == "INC-TEST-000006"
        ).first()
        
        assert unchanged_incident.status == 'Closed'
        
        print("  ✓ Terminal state transition correctly rejected")
        print("  ✓ Database unchanged")
        
    finally:
        cleanup_test_incidents(session)
        session.close()


def test_transition_nonexistent_incident():
    """Test transition on non-existent incident"""
    print("\nTest: Transition on non-existent incident")
    
    manager = IncidentManager()
    
    # Attempt transition on non-existent incident
    result = manager.transition_state(
        incident_id="INC-NONEXISTENT-999999",
        new_state="Investigating",
        actor="test_analyst"
    )
    
    # Verify failure
    assert result['success'] == False
    assert 'not found' in result['message']
    
    print("  ✓ Non-existent incident handled correctly")


def test_complete_lifecycle():
    """Test complete incident lifecycle: New → Investigating → Resolved → Closed"""
    print("\nTest: Complete incident lifecycle")
    
    manager = IncidentManager()
    session = get_db_session()
    
    try:
        cleanup_test_incidents(session)
        
        # Create test incident in New state
        incident = create_test_incident(session, "INC-TEST-000007", "New")
        
        # Step 1: New → Investigating
        result1 = manager.transition_state(
            incident_id="INC-TEST-000007",
            new_state="Investigating",
            actor="analyst1"
        )
        assert result1['success'] == True
        
        # Step 2: Investigating → Resolved
        result2 = manager.transition_state(
            incident_id="INC-TEST-000007",
            new_state="Resolved",
            actor="analyst1"
        )
        assert result2['success'] == True
        
        # Step 3: Resolved → Closed
        result3 = manager.transition_state(
            incident_id="INC-TEST-000007",
            new_state="Closed",
            actor="system"
        )
        assert result3['success'] == True
        
        # Verify final state
        final_incident = session.query(Incident).filter(
            Incident.incident_id == "INC-TEST-000007"
        ).first()
        
        assert final_incident.status == 'Closed'
        assert final_incident.closed_at is not None
        
        # Verify all timeline entries
        timeline_entries = session.query(IncidentTimeline).filter(
            IncidentTimeline.incident_id == "INC-TEST-000007",
            IncidentTimeline.event_type == 'state_transition'
        ).all()
        
        assert len(timeline_entries) == 3  # Three transitions
        
        print("  ✓ Complete lifecycle executed successfully")
        print("  ✓ All transitions recorded in timeline")
        
    finally:
        cleanup_test_incidents(session)
        session.close()


if __name__ == "__main__":
    print("=" * 60)
    print("Running Incident State Machine Integration Tests")
    print("=" * 60)
    
    try:
        test_valid_transition_new_to_investigating()
        test_valid_transition_investigating_to_resolved()
        test_valid_transition_resolved_to_closed()
        test_valid_transition_to_false_positive()
        test_invalid_transition_new_to_closed()
        test_invalid_transition_from_closed()
        test_transition_nonexistent_incident()
        test_complete_lifecycle()
        
        print("\n" + "=" * 60)
        print("All integration tests passed! ✓")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\n✗ Test failed: {str(e)}")
        raise
    except Exception as e:
        print(f"\n✗ Unexpected error: {str(e)}")
        raise
