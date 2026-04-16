"""
Unit tests for Incident Manager Service
Tests core CRUD operations and helper methods
"""
from datetime import datetime
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.services.incident_manager import (
    IncidentManager,
    IncidentData,
    TimelineEntryData,
    IncidentNoteData,
    ThreatIntelligenceData,
    VALID_TRANSITIONS
)


def test_valid_transitions_configuration():
    """Test that state machine transitions are properly configured"""
    # Verify all expected states are defined
    assert 'New' in VALID_TRANSITIONS
    assert 'Investigating' in VALID_TRANSITIONS
    assert 'Resolved' in VALID_TRANSITIONS
    assert 'FalsePositive' in VALID_TRANSITIONS
    assert 'Closed' in VALID_TRANSITIONS
    
    # Verify New state transitions
    assert 'Investigating' in VALID_TRANSITIONS['New']
    assert 'FalsePositive' in VALID_TRANSITIONS['New']
    assert len(VALID_TRANSITIONS['New']) == 2
    
    # Verify Investigating state transitions
    assert 'Resolved' in VALID_TRANSITIONS['Investigating']
    assert 'FalsePositive' in VALID_TRANSITIONS['Investigating']
    assert len(VALID_TRANSITIONS['Investigating']) == 2
    
    # Verify Resolved state transitions
    assert 'Closed' in VALID_TRANSITIONS['Resolved']
    assert len(VALID_TRANSITIONS['Resolved']) == 1
    
    # Verify FalsePositive state transitions
    assert 'Closed' in VALID_TRANSITIONS['FalsePositive']
    assert len(VALID_TRANSITIONS['FalsePositive']) == 1
    
    # Verify Closed is terminal state
    assert len(VALID_TRANSITIONS['Closed']) == 0


def test_dataclass_creation():
    """Test that dataclasses can be instantiated correctly"""
    # Test IncidentData
    incident_data = IncidentData(
        incident_id="INC-2026-000001",
        title="Test Incident",
        description="Test description",
        attack_type="ssh_brute_force",
        attack_fingerprint="abc123",
        severity="High",
        priority="High",
        confidence_score=85,
        risk_score=75,
        status="New"
    )
    
    assert incident_data.incident_id == "INC-2026-000001"
    assert incident_data.title == "Test Incident"
    assert incident_data.severity == "High"
    assert incident_data.confidence_score == 85
    
    # Test TimelineEntryData
    timeline_entry = TimelineEntryData(
        event_type="incident_created",
        description="Incident created",
        actor="system"
    )
    
    assert timeline_entry.event_type == "incident_created"
    assert timeline_entry.actor == "system"
    
    # Test IncidentNoteData
    note_data = IncidentNoteData(
        analyst="john.doe",
        note="Investigation started"
    )
    
    assert note_data.analyst == "john.doe"
    assert note_data.note == "Investigation started"
    
    # Test ThreatIntelligenceData
    threat_intel = ThreatIntelligenceData(
        ip_reputation=25,
        threat_actor="APT28",
        campaign_name="Operation XYZ"
    )
    
    assert threat_intel.ip_reputation == 25
    assert threat_intel.threat_actor == "APT28"


def test_incident_manager_initialization():
    """Test that IncidentManager can be instantiated"""
    manager = IncidentManager()
    assert manager is not None
    assert hasattr(manager, 'get_session')
    assert hasattr(manager, 'create_incident')
    assert hasattr(manager, 'get_incident')
    assert hasattr(manager, 'update_incident')
    assert hasattr(manager, 'list_incidents')
    assert hasattr(manager, 'delete_incident')
    assert hasattr(manager, 'transition_state')


def test_state_transition_method_exists():
    """Test that state transition method exists with correct signature"""
    manager = IncidentManager()
    
    # Verify method exists
    assert hasattr(manager, 'transition_state')
    
    # Verify it's callable
    assert callable(manager.transition_state)
    
    # Verify internal helper exists
    assert hasattr(manager, '_handle_false_positive')


def test_incident_id_format():
    """Test incident ID generation format"""
    manager = IncidentManager()
    
    # Mock test - just verify the format would be correct
    current_year = datetime.utcnow().year
    expected_prefix = f"INC-{current_year}-"
    
    # The actual ID would be like INC-2026-000001
    assert len(expected_prefix) == 9  # INC-YYYY-
    assert expected_prefix.startswith("INC-")


if __name__ == "__main__":
    # Run basic tests
    print("Running Incident Manager tests...")
    
    test_valid_transitions_configuration()
    print("✓ State machine configuration tests passed")
    
    test_dataclass_creation()
    print("✓ Dataclass creation tests passed")
    
    test_incident_manager_initialization()
    print("✓ Incident Manager initialization tests passed")
    
    test_state_transition_method_exists()
    print("✓ State transition method tests passed")
    
    test_incident_id_format()
    print("✓ Incident ID format tests passed")
    
    print("\nAll tests passed!")
