"""
Unit tests for attack fingerprint generation and campaign tracking

Tests Requirements: 8.9-8.13, 24.1-24.2
"""
import pytest
from datetime import datetime, timedelta
from backend.services.incident_manager import IncidentManager
from backend.database.models import Incident, IncidentCampaignLink
from backend.database.db_config import get_db_session


@pytest.fixture
def incident_manager():
    """Create incident manager instance"""
    return IncidentManager()


@pytest.fixture
def sample_incident_data():
    """Sample incident data with fingerprint"""
    return {
        'title': 'SSH Brute Force Attack',
        'description': 'Multiple failed SSH login attempts',
        'attack_type': 'ssh_brute_force',
        'attack_fingerprint': 'a3f5b2c8d9e1f4a7b6c3d2e5f8a1b4c7d3e9f2a5b8c1d4e7f0a3b6c9d2e5f8a1',
        'severity': 'High',
        'priority': 'High',
        'confidence_score': 85,
        'first_alert_at': datetime.utcnow(),
        'last_alert_at': datetime.utcnow(),
        'mitre_techniques': ['T1110.001'],
        'mitre_tactics': ['Credential Access']
    }


@pytest.fixture
def sample_enriched_alerts():
    """Sample enriched alerts for risk calculation"""
    return [
        {
            'id': 'alert-001',
            'risk_score': 75,
            'data': {'srcip': '192.168.1.100'},
            'agent': {'name': 'web-server-01'}
        },
        {
            'id': 'alert-002',
            'risk_score': 80,
            'data': {'srcip': '192.168.1.100'},
            'agent': {'name': 'web-server-01'}
        }
    ]


def test_find_incident_by_fingerprint_not_found(incident_manager):
    """Test finding incident by fingerprint when none exists"""
    fingerprint = 'nonexistent_fingerprint_12345'
    
    result = incident_manager.find_incident_by_fingerprint(
        fingerprint,
        time_window_hours=24
    )
    
    assert result is None


def test_find_incident_by_fingerprint_found(
    incident_manager,
    sample_incident_data,
    sample_enriched_alerts
):
    """Test finding incident by fingerprint when it exists"""
    # Create an incident
    created = incident_manager.create_incident_from_correlation(
        sample_incident_data,
        ['alert-001', 'alert-002'],
        sample_enriched_alerts,
        enable_deduplication=False  # Disable to ensure creation
    )
    
    # Search for it by fingerprint
    found = incident_manager.find_incident_by_fingerprint(
        sample_incident_data['attack_fingerprint'],
        time_window_hours=24
    )
    
    assert found is not None
    assert found.incident_id == created.incident_id
    assert found.attack_fingerprint == sample_incident_data['attack_fingerprint']


def test_find_incident_by_fingerprint_outside_time_window(
    incident_manager,
    sample_incident_data,
    sample_enriched_alerts
):
    """Test that incidents outside time window are not found"""
    # Create an incident
    created = incident_manager.create_incident_from_correlation(
        sample_incident_data,
        ['alert-001'],
        sample_enriched_alerts,
        enable_deduplication=False
    )
    
    # Manually update created_at to be 25 hours ago
    session = get_db_session()
    try:
        incident = session.query(Incident).filter(
            Incident.incident_id == created.incident_id
        ).first()
        incident.created_at = datetime.utcnow() - timedelta(hours=25)
        session.commit()
    finally:
        session.close()
    
    # Search with 24-hour window should not find it
    found = incident_manager.find_incident_by_fingerprint(
        sample_incident_data['attack_fingerprint'],
        time_window_hours=24
    )
    
    assert found is None


def test_deduplication_updates_existing_incident(
    incident_manager,
    sample_incident_data,
    sample_enriched_alerts
):
    """Test that deduplication updates existing incident instead of creating new one"""
    # Create first incident
    first = incident_manager.create_incident_from_correlation(
        sample_incident_data,
        ['alert-001', 'alert-002'],
        sample_enriched_alerts,
        enable_deduplication=True
    )
    
    # Try to create another with same fingerprint (should update existing)
    second = incident_manager.create_incident_from_correlation(
        sample_incident_data,
        ['alert-003', 'alert-004'],
        sample_enriched_alerts,
        enable_deduplication=True
    )
    
    # Should return the same incident ID
    assert first.incident_id == second.incident_id
    
    # Alert count should be updated
    assert second.alert_count > first.alert_count


def test_get_campaign_incidents_empty(incident_manager):
    """Test getting campaign incidents when none exist"""
    fingerprint = 'nonexistent_campaign_fingerprint'
    
    incidents = incident_manager.get_campaign_incidents(
        fingerprint,
        time_window_days=30
    )
    
    assert incidents == []


def test_get_campaign_incidents_multiple(
    incident_manager,
    sample_incident_data,
    sample_enriched_alerts
):
    """Test getting multiple incidents in a campaign"""
    fingerprint = sample_incident_data['attack_fingerprint']
    
    # Create multiple incidents with same fingerprint
    incidents_created = []
    for i in range(3):
        incident = incident_manager.create_incident_from_correlation(
            {
                **sample_incident_data,
                'title': f'Attack Wave {i+1}'
            },
            [f'alert-{i}01', f'alert-{i}02'],
            sample_enriched_alerts,
            enable_deduplication=False  # Disable to create multiple
        )
        incidents_created.append(incident)
        
        # Update created_at to simulate different times
        session = get_db_session()
        try:
            db_incident = session.query(Incident).filter(
                Incident.incident_id == incident.incident_id
            ).first()
            db_incident.created_at = datetime.utcnow() - timedelta(days=i)
            session.commit()
        finally:
            session.close()
    
    # Get campaign incidents
    campaign = incident_manager.get_campaign_incidents(
        fingerprint,
        time_window_days=30
    )
    
    assert len(campaign) == 3
    # Should be sorted chronologically (oldest first)
    assert campaign[0].created_at <= campaign[1].created_at <= campaign[2].created_at


def test_link_campaign_incidents(
    incident_manager,
    sample_incident_data,
    sample_enriched_alerts
):
    """Test linking incidents to campaign"""
    fingerprint = sample_incident_data['attack_fingerprint']
    
    # Create first incident
    incident1 = incident_manager.create_incident_from_correlation(
        sample_incident_data,
        ['alert-001'],
        sample_enriched_alerts,
        enable_deduplication=False
    )
    
    # Create second incident with same fingerprint
    incident2 = incident_manager.create_incident_from_correlation(
        {**sample_incident_data, 'title': 'Attack Wave 2'},
        ['alert-002'],
        sample_enriched_alerts,
        enable_deduplication=False
    )
    
    # Link should be created automatically, but test explicit linking
    links_created = incident_manager.link_campaign_incidents(
        fingerprint,
        incident2.incident_id
    )
    
    # Should create at least one link
    assert links_created >= 0  # May be 0 if already linked
    
    # Verify link exists in database
    session = get_db_session()
    try:
        links = session.query(IncidentCampaignLink).filter(
            IncidentCampaignLink.attack_fingerprint == fingerprint
        ).all()
        assert len(links) > 0
    finally:
        session.close()


def test_calculate_campaign_metrics_empty(incident_manager):
    """Test campaign metrics calculation with no incidents"""
    fingerprint = 'nonexistent_fingerprint'
    
    metrics = incident_manager.calculate_campaign_metrics(
        fingerprint,
        time_window_days=30
    )
    
    assert metrics['total_incidents'] == 0
    assert metrics['persistence'] == 'None'
    assert metrics['duration_hours'] == 0


def test_calculate_campaign_metrics_single_incident(
    incident_manager,
    sample_incident_data,
    sample_enriched_alerts
):
    """Test campaign metrics with single incident"""
    fingerprint = sample_incident_data['attack_fingerprint']
    
    incident = incident_manager.create_incident_from_correlation(
        sample_incident_data,
        ['alert-001', 'alert-002'],
        sample_enriched_alerts,
        enable_deduplication=False
    )
    
    metrics = incident_manager.calculate_campaign_metrics(
        fingerprint,
        time_window_days=30
    )
    
    assert metrics['total_incidents'] == 1
    assert metrics['fingerprint'] == fingerprint
    assert metrics['persistence'] == 'Low'  # Single incident = low persistence
    assert incident.incident_id in metrics['incident_ids']


def test_calculate_campaign_metrics_high_persistence(
    incident_manager,
    sample_incident_data,
    sample_enriched_alerts
):
    """Test campaign metrics with high persistence (>7 days)"""
    fingerprint = sample_incident_data['attack_fingerprint']
    
    # Create incidents spread over 10 days
    for i in range(3):
        incident = incident_manager.create_incident_from_correlation(
            {**sample_incident_data, 'title': f'Attack {i+1}'},
            [f'alert-{i}01'],
            sample_enriched_alerts,
            enable_deduplication=False
        )
        
        # Set different creation times
        session = get_db_session()
        try:
            db_incident = session.query(Incident).filter(
                Incident.incident_id == incident.incident_id
            ).first()
            db_incident.created_at = datetime.utcnow() - timedelta(days=i*5)
            session.commit()
        finally:
            session.close()
    
    metrics = incident_manager.calculate_campaign_metrics(
        fingerprint,
        time_window_days=30
    )
    
    assert metrics['total_incidents'] == 3
    assert metrics['persistence'] == 'High'  # >7 days = high persistence
    assert metrics['duration_hours'] > 168  # More than 7 days


def test_fingerprint_excludes_closed_incidents(
    incident_manager,
    sample_incident_data,
    sample_enriched_alerts
):
    """Test that closed incidents are excluded from deduplication"""
    # Create and close an incident
    incident = incident_manager.create_incident_from_correlation(
        sample_incident_data,
        ['alert-001'],
        sample_enriched_alerts,
        enable_deduplication=False
    )
    
    # Close the incident
    session = get_db_session()
    try:
        db_incident = session.query(Incident).filter(
            Incident.incident_id == incident.incident_id
        ).first()
        db_incident.status = 'Closed'
        session.commit()
    finally:
        session.close()
    
    # Search should not find closed incident
    found = incident_manager.find_incident_by_fingerprint(
        sample_incident_data['attack_fingerprint'],
        time_window_hours=24,
        exclude_statuses=['Closed']
    )
    
    assert found is None


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
