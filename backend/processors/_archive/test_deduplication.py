"""
Unit tests for incident deduplication logic in correlation engine

Tests Requirements 8.1-8.13:
- Check for existing incidents with same fingerprint
- Update existing incidents instead of creating duplicates
- Append new alerts to existing incidents
- Recalculate confidence scores on update
"""
import pytest
import sys
import os
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.processors.correlation_engine import CorrelationEngine
from backend.services.incident_manager import IncidentData


class TestDeduplication:
    """Test deduplication logic in correlation engine"""
    
    @pytest.fixture
    def correlation_engine(self):
        """Create correlation engine instance"""
        with patch('backend.processors.correlation_engine.IncidentManager'):
            engine = CorrelationEngine()
            engine.incident_manager = Mock()
            return engine
    
    @pytest.fixture
    def sample_alerts(self):
        """Create sample alerts for testing"""
        base_time = datetime.utcnow()
        return [
            {
                'id': 'alert-001',
                'timestamp': base_time.isoformat(),
                'attack_type': 'ssh_brute_force',
                'rule': {
                    'id': '5710',
                    'description': 'SSH brute force attempt',
                    'mitre': {
                        'technique': ['T1110'],
                        'tactic': ['Credential Access']
                    }
                },
                'data': {
                    'srcip': '192.168.1.100',
                    'dstip': '10.0.0.5'
                },
                'agent': {
                    'name': 'server-01'
                },
                'risk_score': 75
            },
            {
                'id': 'alert-002',
                'timestamp': (base_time + timedelta(minutes=2)).isoformat(),
                'attack_type': 'ssh_brute_force',
                'rule': {
                    'id': '5710',
                    'description': 'SSH brute force attempt',
                    'mitre': {
                        'technique': ['T1110'],
                        'tactic': ['Credential Access']
                    }
                },
                'data': {
                    'srcip': '192.168.1.100',
                    'dstip': '10.0.0.5'
                },
                'agent': {
                    'name': 'server-01'
                },
                'risk_score': 75
            },
            {
                'id': 'alert-003',
                'timestamp': (base_time + timedelta(minutes=4)).isoformat(),
                'attack_type': 'ssh_brute_force',
                'rule': {
                    'id': '5710',
                    'description': 'SSH brute force attempt',
                    'mitre': {
                        'technique': ['T1110'],
                        'tactic': ['Credential Access']
                    }
                },
                'data': {
                    'srcip': '192.168.1.100',
                    'dstip': '10.0.0.5'
                },
                'agent': {
                    'name': 'server-01'
                },
                'risk_score': 75
            },
            {
                'id': 'alert-004',
                'timestamp': (base_time + timedelta(minutes=6)).isoformat(),
                'attack_type': 'ssh_brute_force',
                'rule': {
                    'id': '5710',
                    'description': 'SSH brute force attempt',
                    'mitre': {
                        'technique': ['T1110'],
                        'tactic': ['Credential Access']
                    }
                },
                'data': {
                    'srcip': '192.168.1.100',
                    'dstip': '10.0.0.5'
                },
                'agent': {
                    'name': 'server-01'
                },
                'risk_score': 75
            },
            {
                'id': 'alert-005',
                'timestamp': (base_time + timedelta(minutes=8)).isoformat(),
                'attack_type': 'ssh_brute_force',
                'rule': {
                    'id': '5710',
                    'description': 'SSH brute force attempt',
                    'mitre': {
                        'technique': ['T1110'],
                        'tactic': ['Credential Access']
                    }
                },
                'data': {
                    'srcip': '192.168.1.100',
                    'dstip': '10.0.0.5'
                },
                'agent': {
                    'name': 'server-01'
                },
                'risk_score': 75
            }
        ]
    
    def test_no_existing_incident_creates_new(self, correlation_engine, sample_alerts):
        """
        Test: When no existing incident found, create new incident
        Requirement: 8.1, 8.9
        """
        # Mock: No existing incident found
        correlation_engine.incident_manager.find_incident_by_fingerprint.return_value = None
        
        # Execute correlation
        incidents = correlation_engine.correlate_alerts(sample_alerts)
        
        # Verify: find_incident_by_fingerprint was called
        assert correlation_engine.incident_manager.find_incident_by_fingerprint.called
        
        # Verify: New incident was created (not updated)
        assert correlation_engine.incident_manager.update_incident_with_new_alerts.call_count == 0
        
        # Verify: One incident returned
        assert len(incidents) == 1
        assert incidents[0]['attack_type'] == 'ssh_brute_force'
        assert incidents[0]['alert_count'] == 5
    
    def test_existing_incident_updates_instead_of_creating(self, correlation_engine, sample_alerts):
        """
        Test: When existing incident found, update instead of creating new
        Requirement: 8.2
        """
        # Mock: Existing incident found
        existing_incident = IncidentData(
            incident_id='INC-2026-000001',
            attack_type='ssh_brute_force',
            attack_fingerprint='abc123',
            title='SSH Brute Force Attack',
            description='Multiple SSH login attempts',
            severity='High',
            priority='High',
            confidence_score=80,
            risk_score=75,
            status='New',
            created_at=datetime.utcnow() - timedelta(hours=2),
            updated_at=datetime.utcnow() - timedelta(hours=2),
            first_alert_at=datetime.utcnow() - timedelta(hours=2),
            last_alert_at=datetime.utcnow() - timedelta(hours=2),
            assigned_to=None,
            closed_at=None,
            mitre_techniques=['T1110'],
            mitre_tactics=['Credential Access'],
            escalation_count=0,
            last_escalated_at=None,
            alert_count=1
        )
        correlation_engine.incident_manager.find_incident_by_fingerprint.return_value = existing_incident
        
        # Mock: Update returns updated incident
        updated_incident = IncidentData(
            incident_id='INC-2026-000001',
            attack_type='ssh_brute_force',
            attack_fingerprint='abc123',
            title='SSH Brute Force Attack',
            description='Multiple SSH login attempts',
            severity='High',
            priority='High',
            confidence_score=85,  # Recalculated
            risk_score=78,  # Recalculated
            status='New',
            created_at=datetime.utcnow() - timedelta(hours=2),
            updated_at=datetime.utcnow(),
            first_alert_at=datetime.utcnow() - timedelta(hours=2),
            last_alert_at=datetime.utcnow(),  # Updated
            assigned_to=None,
            closed_at=None,
            mitre_techniques=['T1110'],
            mitre_tactics=['Credential Access'],
            escalation_count=0,
            last_escalated_at=None,
            alert_count=6  # Appended 5 new alerts to 1 existing
        )
        correlation_engine.incident_manager.update_incident_with_new_alerts.return_value = updated_incident
        
        # Execute correlation
        incidents = correlation_engine.correlate_alerts(sample_alerts)
        
        # Verify: find_incident_by_fingerprint was called with correct parameters
        correlation_engine.incident_manager.find_incident_by_fingerprint.assert_called()
        call_args = correlation_engine.incident_manager.find_incident_by_fingerprint.call_args
        assert call_args[1]['time_window_hours'] == 24
        assert 'Closed' in call_args[1]['exclude_statuses']
        
        # Verify: update_incident_with_new_alerts was called
        assert correlation_engine.incident_manager.update_incident_with_new_alerts.called
        update_call = correlation_engine.incident_manager.update_incident_with_new_alerts.call_args
        assert update_call[1]['incident_id'] == 'INC-2026-000001'
        assert len(update_call[1]['alert_ids']) == 5
        
        # Verify: One incident returned (updated, not new)
        assert len(incidents) == 1
        assert incidents[0]['incident_id'] == 'INC-2026-000001'
        assert incidents[0]['confidence_score'] == 85  # Recalculated
        assert incidents[0]['risk_score'] == 78  # Recalculated
    
    def test_deduplication_uses_24_hour_window(self, correlation_engine, sample_alerts):
        """
        Test: Deduplication uses 24-hour time window
        Requirement: 8.8
        """
        # Mock: No existing incident
        correlation_engine.incident_manager.find_incident_by_fingerprint.return_value = None
        
        # Execute correlation
        correlation_engine.correlate_alerts(sample_alerts)
        
        # Verify: find_incident_by_fingerprint called with 24-hour window
        call_args = correlation_engine.incident_manager.find_incident_by_fingerprint.call_args
        assert call_args[1]['time_window_hours'] == 24
    
    def test_deduplication_excludes_closed_incidents(self, correlation_engine, sample_alerts):
        """
        Test: Deduplication excludes closed incidents
        Requirement: 8.2
        """
        # Mock: No existing incident
        correlation_engine.incident_manager.find_incident_by_fingerprint.return_value = None
        
        # Execute correlation
        correlation_engine.correlate_alerts(sample_alerts)
        
        # Verify: Closed status excluded from search
        call_args = correlation_engine.incident_manager.find_incident_by_fingerprint.call_args
        assert 'Closed' in call_args[1]['exclude_statuses']
    
    def test_fingerprint_used_for_deduplication(self, correlation_engine, sample_alerts):
        """
        Test: Attack fingerprint is used for deduplication
        Requirement: 8.9-8.11
        """
        # Mock: No existing incident
        correlation_engine.incident_manager.find_incident_by_fingerprint.return_value = None
        
        # Execute correlation
        incidents = correlation_engine.correlate_alerts(sample_alerts)
        
        # Verify: Fingerprint was generated and used
        assert correlation_engine.incident_manager.find_incident_by_fingerprint.called
        call_args = correlation_engine.incident_manager.find_incident_by_fingerprint.call_args
        fingerprint = call_args[1]['fingerprint']
        
        # Verify: Fingerprint is a valid SHA256 hash (64 hex characters)
        assert len(fingerprint) == 64
        assert all(c in '0123456789abcdef' for c in fingerprint)
        
        # Verify: Incident has the same fingerprint
        assert incidents[0]['attack_fingerprint'] == fingerprint
    
    def test_multiple_attack_types_deduplicated_separately(self, correlation_engine):
        """
        Test: Different attack types are deduplicated separately
        Requirement: 8.1, 8.9
        """
        # Create alerts with different attack types
        base_time = datetime.utcnow()
        mixed_alerts = [
            # SSH brute force alerts
            {
                'id': 'alert-ssh-1',
                'timestamp': base_time.isoformat(),
                'attack_type': 'ssh_brute_force',
                'rule': {'id': '5710', 'mitre': {}},
                'data': {'srcip': '192.168.1.100', 'dstip': '10.0.0.5'},
                'agent': {'name': 'server-01'},
                'risk_score': 75
            },
            {
                'id': 'alert-ssh-2',
                'timestamp': (base_time + timedelta(minutes=2)).isoformat(),
                'attack_type': 'ssh_brute_force',
                'rule': {'id': '5710', 'mitre': {}},
                'data': {'srcip': '192.168.1.100', 'dstip': '10.0.0.5'},
                'agent': {'name': 'server-01'},
                'risk_score': 75
            },
            {
                'id': 'alert-ssh-3',
                'timestamp': (base_time + timedelta(minutes=4)).isoformat(),
                'attack_type': 'ssh_brute_force',
                'rule': {'id': '5710', 'mitre': {}},
                'data': {'srcip': '192.168.1.100', 'dstip': '10.0.0.5'},
                'agent': {'name': 'server-01'},
                'risk_score': 75
            },
            {
                'id': 'alert-ssh-4',
                'timestamp': (base_time + timedelta(minutes=6)).isoformat(),
                'attack_type': 'ssh_brute_force',
                'rule': {'id': '5710', 'mitre': {}},
                'data': {'srcip': '192.168.1.100', 'dstip': '10.0.0.5'},
                'agent': {'name': 'server-01'},
                'risk_score': 75
            },
            {
                'id': 'alert-ssh-5',
                'timestamp': (base_time + timedelta(minutes=8)).isoformat(),
                'attack_type': 'ssh_brute_force',
                'rule': {'id': '5710', 'mitre': {}},
                'data': {'srcip': '192.168.1.100', 'dstip': '10.0.0.5'},
                'agent': {'name': 'server-01'},
                'risk_score': 75
            },
            # Web attack alerts (same source IP, different attack type)
            {
                'id': 'alert-web-1',
                'timestamp': base_time.isoformat(),
                'attack_type': 'web_attack',
                'rule': {'id': '31101', 'mitre': {}},
                'data': {'srcip': '192.168.1.100', 'dstip': '10.0.0.10'},
                'agent': {'name': 'web-server-01'},
                'risk_score': 80
            },
            {
                'id': 'alert-web-2',
                'timestamp': (base_time + timedelta(minutes=1)).isoformat(),
                'attack_type': 'web_attack',
                'rule': {'id': '31101', 'mitre': {}},
                'data': {'srcip': '192.168.1.100', 'dstip': '10.0.0.10'},
                'agent': {'name': 'web-server-01'},
                'risk_score': 80
            },
            {
                'id': 'alert-web-3',
                'timestamp': (base_time + timedelta(minutes=2)).isoformat(),
                'attack_type': 'web_attack',
                'rule': {'id': '31101', 'mitre': {}},
                'data': {'srcip': '192.168.1.100', 'dstip': '10.0.0.10'},
                'agent': {'name': 'web-server-01'},
                'risk_score': 80
            }
        ]
        
        # Mock: No existing incidents
        correlation_engine.incident_manager.find_incident_by_fingerprint.return_value = None
        
        # Execute correlation
        incidents = correlation_engine.correlate_alerts(mixed_alerts)
        
        # Verify: Two separate incidents created (one for SSH, one for Web)
        assert len(incidents) == 2
        
        # Verify: Different fingerprints for different attack types
        fingerprints = [inc['attack_fingerprint'] for inc in incidents]
        assert len(set(fingerprints)) == 2  # Two unique fingerprints
        
        # Verify: find_incident_by_fingerprint called twice (once per attack type)
        assert correlation_engine.incident_manager.find_incident_by_fingerprint.call_count == 2


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
