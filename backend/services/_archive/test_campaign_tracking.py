"""
Unit tests for 30-day campaign tracking and correlation memory

Tests Requirements: 24.3-24.20
Task: 4.1 Implement 30-day correlation memory
"""
import pytest
from datetime import datetime, timedelta
from backend.services.incident_manager import IncidentManager
from backend.database.models import Incident, IncidentCampaignLink, IncidentTimeline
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
        'attack_fingerprint': 'campaign_test_fingerprint_12345678901234567890123456789012',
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


def test_30_day_correlation_memory_query(
    incident_manager,
    sample_incident_data,
    sample_enriched_alerts
):
    """
    Test that incidents with matching fingerprint within 30-day window are found
    Requirements: 24.3, 24.4
    """
    fingerprint = sample_incident_data['attack_fingerprint']
    
    # Create incidents at different times within 30 days
    incidents_created = []
    for i in range(3):
        incident = incident_manager.create_incident_from_correlation(
            {
                **sample_incident_data,
                'title': f'Attack Wave {i+1}'
            },
            [f'alert-{i}01', f'alert-{i}02'],
            sample_enriched_alerts,
            enable_deduplication=False
        )
        incidents_created.append(incident)
        
        # Update created_at to simulate different times (5 days apart)
        session = get_db_session()
        try:
            db_incident = session.query(Incident).filter(
                Incident.incident_id == incident.incident_id
            ).first()
            db_incident.created_at = datetime.utcnow() - timedelta(days=i*5)
            session.commit()
        finally:
            session.close()
    
    # Query for campaign incidents within 30 days
    campaign_incidents = incident_manager.get_campaign_incidents(
        fingerprint,
        time_window_days=30
    )
    
    # Should find all 3 incidents
    assert len(campaign_incidents) == 3
    assert all(inc.attack_fingerprint == fingerprint for inc in campaign_incidents)


def test_30_day_correlation_excludes_older_incidents(
    incident_manager,
    sample_incident_data,
    sample_enriched_alerts
):
    """
    Test that incidents outside 30-day window are excluded
    Requirements: 24.3
    """
    fingerprint = sample_incident_data['attack_fingerprint']
    
    # Create incident 35 days ago (outside window)
    old_incident = incident_manager.create_incident_from_correlation(
        {**sample_incident_data, 'title': 'Old Attack'},
        ['alert-old-01'],
        sample_enriched_alerts,
        enable_deduplication=False
    )
    
    session = get_db_session()
    try:
        db_incident = session.query(Incident).filter(
            Incident.incident_id == old_incident.incident_id
        ).first()
        db_incident.created_at = datetime.utcnow() - timedelta(days=35)
        session.commit()
    finally:
        session.close()
    
    # Create recent incident (within window)
    recent_incident = incident_manager.create_incident_from_correlation(
        {**sample_incident_data, 'title': 'Recent Attack'},
        ['alert-recent-01'],
        sample_enriched_alerts,
        enable_deduplication=False
    )
    
    # Query should only find recent incident
    campaign_incidents = incident_manager.get_campaign_incidents(
        fingerprint,
        time_window_days=30
    )
    
    assert len(campaign_incidents) == 1
    assert campaign_incidents[0].incident_id == recent_incident.incident_id


def test_campaign_links_created_in_database(
    incident_manager,
    sample_incident_data,
    sample_enriched_alerts
):
    """
    Test that campaign relationships are stored in incident_campaign_links table
    Requirements: 24.5, 24.6
    """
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
    
    # Verify campaign links exist in database
    session = get_db_session()
    try:
        links = session.query(IncidentCampaignLink).filter(
            IncidentCampaignLink.attack_fingerprint == fingerprint
        ).all()
        
        # Should have at least one link
        assert len(links) > 0
        
        # Verify link contains correct incident ID
        link_incident_ids = [link.incident_id for link in links]
        assert incident2.incident_id in link_incident_ids
    finally:
        session.close()


def test_campaign_metrics_calculation(
    incident_manager,
    sample_incident_data,
    sample_enriched_alerts
):
    """
    Test campaign metrics calculation (duration, frequency, persistence)
    Requirements: 24.12, 24.13, 24.14
    """
    fingerprint = sample_incident_data['attack_fingerprint']
    
    # Create incidents spread over 10 days
    for i in range(4):
        incident = incident_manager.create_incident_from_correlation(
            {**sample_incident_data, 'title': f'Attack {i+1}'},
            [f'alert-{i}01', f'alert-{i}02'],
            sample_enriched_alerts,
            enable_deduplication=False
        )
        
        # Set different creation times (3 days apart)
        session = get_db_session()
        try:
            db_incident = session.query(Incident).filter(
                Incident.incident_id == incident.incident_id
            ).first()
            db_incident.created_at = datetime.utcnow() - timedelta(days=i*3)
            session.commit()
        finally:
            session.close()
    
    # Calculate campaign metrics
    metrics = incident_manager.calculate_campaign_metrics(
        fingerprint,
        time_window_days=30
    )
    
    # Verify metrics structure
    assert metrics['fingerprint'] == fingerprint
    assert metrics['total_incidents'] == 4
    assert metrics['first_seen'] is not None
    assert metrics['last_seen'] is not None
    
    # Duration should be approximately 9 days (3 incidents * 3 days apart)
    assert metrics['duration_hours'] > 200  # More than 8 days
    
    # Frequency should be calculated
    assert metrics['frequency_per_day'] > 0
    
    # Persistence should be High (>7 days)
    assert metrics['persistence'] == 'High'
    
    # Should include incident IDs
    assert len(metrics['incident_ids']) == 4


def test_campaign_persistence_levels(
    incident_manager,
    sample_incident_data,
    sample_enriched_alerts
):
    """
    Test persistence level classification (High: >7 days, Medium: >2 days, Low: <=2 days)
    Requirements: 24.14
    """
    # Test Low persistence (1 day)
    fingerprint_low = 'low_persistence_fingerprint_123456789012345678901234567890'
    for i in range(2):
        incident = incident_manager.create_incident_from_correlation(
            {
                **sample_incident_data,
                'attack_fingerprint': fingerprint_low,
                'title': f'Low Persistence {i+1}'
            },
            [f'alert-low-{i}01'],
            sample_enriched_alerts,
            enable_deduplication=False
        )
        
        session = get_db_session()
        try:
            db_incident = session.query(Incident).filter(
                Incident.incident_id == incident.incident_id
            ).first()
            db_incident.created_at = datetime.utcnow() - timedelta(hours=i*12)
            session.commit()
        finally:
            session.close()
    
    metrics_low = incident_manager.calculate_campaign_metrics(fingerprint_low, 30)
    assert metrics_low['persistence'] == 'Low'
    
    # Test Medium persistence (3 days)
    fingerprint_med = 'med_persistence_fingerprint_123456789012345678901234567890'
    for i in range(2):
        incident = incident_manager.create_incident_from_correlation(
            {
                **sample_incident_data,
                'attack_fingerprint': fingerprint_med,
                'title': f'Medium Persistence {i+1}'
            },
            [f'alert-med-{i}01'],
            sample_enriched_alerts,
            enable_deduplication=False
        )
        
        session = get_db_session()
        try:
            db_incident = session.query(Incident).filter(
                Incident.incident_id == incident.incident_id
            ).first()
            db_incident.created_at = datetime.utcnow() - timedelta(days=i*3)
            session.commit()
        finally:
            session.close()
    
    metrics_med = incident_manager.calculate_campaign_metrics(fingerprint_med, 30)
    assert metrics_med['persistence'] == 'Medium'


def test_timeline_entry_for_campaign_relationship(
    incident_manager,
    sample_incident_data,
    sample_enriched_alerts
):
    """
    Test that timeline entries are added noting campaign relationships
    Requirements: 24.15
    """
    fingerprint = sample_incident_data['attack_fingerprint']
    
    # Create first incident
    incident1 = incident_manager.create_incident_from_correlation(
        sample_incident_data,
        ['alert-001'],
        sample_enriched_alerts,
        enable_deduplication=False
    )
    
    # Create second incident (should trigger campaign linking)
    incident2 = incident_manager.create_incident_from_correlation(
        {**sample_incident_data, 'title': 'Attack Wave 2'},
        ['alert-002'],
        sample_enriched_alerts,
        enable_deduplication=False
    )
    
    # Check timeline for campaign-related entries
    session = get_db_session()
    try:
        timeline_entries = session.query(IncidentTimeline).filter(
            IncidentTimeline.incident_id == incident2.incident_id,
            IncidentTimeline.event_type.in_(['campaign_linked', 'campaign_metrics'])
        ).all()
        
        # Should have campaign-related timeline entries
        assert len(timeline_entries) > 0
        
        # Verify timeline entry mentions related incidents
        descriptions = [entry.description for entry in timeline_entries]
        assert any('campaign' in desc.lower() for desc in descriptions)
    finally:
        session.close()


def test_campaign_metrics_in_timeline(
    incident_manager,
    sample_incident_data,
    sample_enriched_alerts
):
    """
    Test that campaign metrics are added to timeline entries
    Requirements: 24.15, 24.20
    """
    fingerprint = sample_incident_data['attack_fingerprint']
    
    # Create multiple incidents to form a campaign
    for i in range(3):
        incident = incident_manager.create_incident_from_correlation(
            {**sample_incident_data, 'title': f'Attack {i+1}'},
            [f'alert-{i}01'],
            sample_enriched_alerts,
            enable_deduplication=False
        )
    
    # Get the last incident's timeline
    session = get_db_session()
    try:
        timeline_entries = session.query(IncidentTimeline).filter(
            IncidentTimeline.incident_id == incident.incident_id,
            IncidentTimeline.event_type == 'campaign_metrics'
        ).all()
        
        # Should have campaign metrics timeline entry
        assert len(timeline_entries) > 0
        
        # Verify timeline entry contains metrics information
        for entry in timeline_entries:
            assert 'incidents' in entry.description.lower()
            # Check if details contain campaign metrics
            if entry.details:
                assert 'campaign_metrics' in entry.details
    finally:
        session.close()


def test_campaign_frequency_calculation(
    incident_manager,
    sample_incident_data,
    sample_enriched_alerts
):
    """
    Test campaign frequency calculation (incidents per day)
    Requirements: 24.13
    """
    fingerprint = sample_incident_data['attack_fingerprint']
    
    # Create 6 incidents over 3 days (2 per day)
    for i in range(6):
        incident = incident_manager.create_incident_from_correlation(
            {**sample_incident_data, 'title': f'Attack {i+1}'},
            [f'alert-{i}01'],
            sample_enriched_alerts,
            enable_deduplication=False
        )
        
        session = get_db_session()
        try:
            db_incident = session.query(Incident).filter(
                Incident.incident_id == incident.incident_id
            ).first()
            # Spread over 3 days
            db_incident.created_at = datetime.utcnow() - timedelta(days=(i // 2))
            session.commit()
        finally:
            session.close()
    
    metrics = incident_manager.calculate_campaign_metrics(fingerprint, 30)
    
    # Frequency should be approximately 2 incidents per day
    assert metrics['frequency_per_day'] >= 1.5
    assert metrics['frequency_per_day'] <= 3.0


def test_update_incident_recalculates_campaign_metrics(
    incident_manager,
    sample_incident_data,
    sample_enriched_alerts
):
    """
    Test that campaign metrics are recalculated when incident is updated
    Requirements: 24.3-24.20
    """
    fingerprint = sample_incident_data['attack_fingerprint']
    
    # Create initial incident
    incident1 = incident_manager.create_incident_from_correlation(
        sample_incident_data,
        ['alert-001', 'alert-002'],
        sample_enriched_alerts,
        enable_deduplication=False
    )
    
    # Create second incident (triggers campaign)
    incident2 = incident_manager.create_incident_from_correlation(
        {**sample_incident_data, 'title': 'Attack Wave 2'},
        ['alert-003'],
        sample_enriched_alerts,
        enable_deduplication=False
    )
    
    # Update incident2 with new alerts (should recalculate campaign metrics)
    updated = incident_manager.update_incident_with_new_alerts(
        incident2.incident_id,
        ['alert-004', 'alert-005'],
        sample_enriched_alerts + [
            {'id': 'alert-004', 'risk_score': 70, 'data': {'srcip': '192.168.1.100'}, 'agent': {'name': 'web-server-01'}},
            {'id': 'alert-005', 'risk_score': 75, 'data': {'srcip': '192.168.1.100'}, 'agent': {'name': 'web-server-01'}}
        ]
    )
    
    # Check timeline for campaign metrics update
    session = get_db_session()
    try:
        timeline_entries = session.query(IncidentTimeline).filter(
            IncidentTimeline.incident_id == incident2.incident_id,
            IncidentTimeline.event_type == 'campaign_metrics_updated'
        ).all()
        
        # Should have campaign metrics update entry
        assert len(timeline_entries) > 0
    finally:
        session.close()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
