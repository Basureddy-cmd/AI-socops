"""
Unit tests for incident creation and update logic (Task 2.5)
Tests incident creation from correlation and update with new alerts
"""
import pytest
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock, call
from backend.services.incident_manager import IncidentManager, IncidentData
from backend.database.models import Incident, IncidentAlert, IncidentTimeline


class TestIncidentCreation:
    """Test suite for incident creation from correlation"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.manager = IncidentManager()
    
    @patch('backend.services.incident_manager.get_db_session')
    def test_create_incident_from_correlation_basic(self, mock_get_session):
        """Test basic incident creation with risk scoring"""
        # Setup mock session
        mock_session = MagicMock()
        mock_get_session.return_value = mock_session
        
        # Mock generate_incident_id
        with patch.object(self.manager, 'generate_incident_id', return_value='INC-2026-000001'):
            # Mock risk score calculation
            mock_risk_data = {
                'risk_score': 75,
                'breakdown': {
                    'alert_risk': {'value': 70, 'contribution': 28.0, 'weight': '40%'},
                    'asset_criticality': {'value': 75, 'contribution': 18.75, 'weight': '25%'},
                    'threat_intel': {'value': 50, 'contribution': 10.0, 'weight': '20%'},
                    'attack_pattern': {'value': 90, 'contribution': 13.5, 'weight': '15%'}
                },
                'classification': 'High'
            }
            
            with patch.object(self.manager, 'calculate_unified_risk_score', return_value=mock_risk_data):
                # Create incident data
                incident_data = {
                    'title': 'SSH Brute Force Attack',
                    'description': 'Multiple failed SSH login attempts',
                    'attack_type': 'ssh_brute_force',
                    'attack_fingerprint': 'abc123def456',
                    'severity': 'High',
                    'priority': 'High',
                    'confidence_score': 85,
                    'mitre_techniques': ['T1110'],
                    'mitre_tactics': ['Credential Access'],
                    'first_alert_at': datetime(2026, 1, 15, 10, 0, 0),
                    'last_alert_at': datetime(2026, 1, 15, 10, 15, 0)
                }
                
                alert_ids = ['alert-001', 'alert-002', 'alert-003']
                enriched_alerts = [
                    {'risk_score': 70, 'agent': {'name': 'web-server-01'}},
                    {'risk_score': 75, 'agent': {'name': 'web-server-01'}},
                    {'risk_score': 80, 'agent': {'name': 'web-server-01'}}
                ]
                
                # Create incident
                result = self.manager.create_incident_from_correlation(
                    incident_data,
                    alert_ids,
                    enriched_alerts
                )
        
        # Verify incident was created
        assert result.incident_id == 'INC-2026-000001'
        assert result.title == 'SSH Brute Force Attack'
        assert result.attack_type == 'ssh_brute_force'
        assert result.risk_score == 75
        assert result.alert_count == 3
        assert result.status == 'New'
    
    @patch('backend.services.incident_manager.get_db_session')
    def test_create_incident_links_alerts(self, mock_get_session):
        """Test that alerts are properly linked to incident"""
        mock_session = MagicMock()
        mock_get_session.return_value = mock_session
        
        with patch.object(self.manager, 'generate_incident_id', return_value='INC-2026-000002'):
            mock_risk_data = {
                'risk_score': 60,
                'breakdown': {},
                'classification': 'High'
            }
            
            with patch.object(self.manager, 'calculate_unified_risk_score', return_value=mock_risk_data):
                incident_data = {
                    'title': 'Test Incident',
                    'attack_type': 'web_attack',
                    'attack_fingerprint': 'xyz789',
                    'severity': 'Medium',
                    'priority': 'Medium',
                    'confidence_score': 70,
                    'first_alert_at': datetime.utcnow(),
                    'last_alert_at': datetime.utcnow()
                }
                
                alert_ids = ['alert-A', 'alert-B', 'alert-C', 'alert-D']
                enriched_alerts = [
                    {'risk_score': 60, 'agent': {'name': 'host1'}}
                    for _ in alert_ids
                ]
                
                result = self.manager.create_incident_from_correlation(
                    incident_data,
                    alert_ids,
                    enriched_alerts
                )
        
        # Verify all alerts were linked
        assert result.alert_count == 4
        
        # Verify IncidentAlert objects were created
        add_calls = [call for call in mock_session.add.call_args_list]
        incident_alert_adds = [
            call for call in add_calls
            if len(call[0]) > 0 and isinstance(call[0][0], IncidentAlert)
        ]
        assert len(incident_alert_adds) == 4
    
    @patch('backend.services.incident_manager.get_db_session')
    def test_create_incident_creates_timeline_entry(self, mock_get_session):
        """Test that initial timeline entry is created"""
        mock_session = MagicMock()
        mock_get_session.return_value = mock_session
        
        with patch.object(self.manager, 'generate_incident_id', return_value='INC-2026-000003'):
            mock_risk_data = {
                'risk_score': 85,
                'breakdown': {
                    'alert_risk': {'value': 80, 'contribution': 32.0, 'weight': '40%'}
                },
                'classification': 'Critical'
            }
            
            with patch.object(self.manager, 'calculate_unified_risk_score', return_value=mock_risk_data):
                incident_data = {
                    'title': 'Malware Detection',
                    'attack_type': 'malware_detection',
                    'attack_fingerprint': 'mal123',
                    'severity': 'Critical',
                    'priority': 'Critical',
                    'confidence_score': 95,
                    'first_alert_at': datetime.utcnow(),
                    'last_alert_at': datetime.utcnow()
                }
                
                alert_ids = ['alert-M1']
                enriched_alerts = [{'risk_score': 95, 'agent': {'name': 'host1'}}]
                
                result = self.manager.create_incident_from_correlation(
                    incident_data,
                    alert_ids,
                    enriched_alerts
                )
        
        # Verify timeline entry was created
        add_calls = [call for call in mock_session.add.call_args_list]
        timeline_adds = [
            call for call in add_calls
            if len(call[0]) > 0 and isinstance(call[0][0], IncidentTimeline)
        ]
        assert len(timeline_adds) >= 1


class TestIncidentUpdate:
    """Test suite for updating incidents with new alerts"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.manager = IncidentManager()
    
    @patch('backend.services.incident_manager.get_db_session')
    def test_update_incident_with_new_alerts(self, mock_get_session):
        """Test updating incident with new alerts and recalculating scores"""
        # Create existing incident
        existing_incident = Incident(
            incident_id='INC-2026-000010',
            title='Ongoing Attack',
            attack_type='ssh_brute_force',
            attack_fingerprint='abc123',
            severity='Medium',
            priority='Medium',
            confidence_score=70,
            risk_score=55,
            status='New',
            alert_count=5,
            first_alert_at=datetime(2026, 1, 15, 10, 0, 0),
            last_alert_at=datetime(2026, 1, 15, 10, 10, 0)
        )
        
        mock_session = MagicMock()
        mock_session.query.return_value.filter.return_value.first.return_value = existing_incident
        mock_get_session.return_value = mock_session
        
        # Mock risk score calculation with higher score
        mock_risk_data = {
            'risk_score': 78,
            'breakdown': {
                'alert_risk': {'value': 75, 'contribution': 30.0, 'weight': '40%'},
                'asset_criticality': {'value': 75, 'contribution': 18.75, 'weight': '25%'},
                'threat_intel': {'value': 60, 'contribution': 12.0, 'weight': '20%'},
                'attack_pattern': {'value': 70, 'contribution': 10.5, 'weight': '15%'}
            },
            'classification': 'High'
        }
        
        with patch.object(self.manager, 'calculate_unified_risk_score', return_value=mock_risk_data):
            with patch.object(self.manager, '_recalculate_confidence', return_value=80):
                new_alert_ids = ['alert-006', 'alert-007', 'alert-008']
                all_enriched_alerts = [
                    {'risk_score': 70, 'agent': {'name': 'host1'}}
                    for _ in range(8)  # 5 existing + 3 new
                ]
                
                result = self.manager.update_incident_with_new_alerts(
                    'INC-2026-000010',
                    new_alert_ids,
                    all_enriched_alerts
                )
        
        # Verify incident was updated
        assert result is not None
        assert result.incident_id == 'INC-2026-000010'
        assert result.alert_count == 8  # 5 + 3
        assert result.risk_score == 78
        assert result.severity == 'High'  # Escalated from Medium
        assert result.confidence_score == 80
    
    @patch('backend.services.incident_manager.get_db_session')
    def test_update_incident_recalculates_severity(self, mock_get_session):
        """Test that severity is recalculated based on new risk score"""
        existing_incident = Incident(
            incident_id='INC-2026-000011',
            attack_type='web_attack',
            severity='Low',
            risk_score=35,
            alert_count=2
        )
        
        mock_session = MagicMock()
        mock_session.query.return_value.filter.return_value.first.return_value = existing_incident
        mock_get_session.return_value = mock_session
        
        # New risk score pushes to High severity
        mock_risk_data = {
            'risk_score': 82,
            'breakdown': {
                'asset_criticality': {'value': 100}
            }
        }
        
        with patch.object(self.manager, 'calculate_unified_risk_score', return_value=mock_risk_data):
            with patch.object(self.manager, '_recalculate_confidence', return_value=75):
                result = self.manager.update_incident_with_new_alerts(
                    'INC-2026-000011',
                    ['alert-new'],
                    [{'risk_score': 85, 'agent': {'name': 'host1'}}]
                )
        
        # Verify severity was recalculated
        assert result.severity == 'Critical'  # risk_score 82 -> Critical
    
    @patch('backend.services.incident_manager.get_db_session')
    def test_update_incident_recalculates_priority(self, mock_get_session):
        """Test that priority is recalculated based on severity and asset criticality"""
        existing_incident = Incident(
            incident_id='INC-2026-000012',
            attack_type='privilege_escalation',
            severity='Medium',
            priority='Medium',
            risk_score=50,
            alert_count=2  # Initialize alert_count
        )
        
        mock_session = MagicMock()
        mock_session.query.return_value.filter.return_value.first.return_value = existing_incident
        mock_get_session.return_value = mock_session
        
        # High risk score + critical asset -> Critical priority
        mock_risk_data = {
            'risk_score': 88,
            'breakdown': {
                'asset_criticality': {'value': 100}  # Critical asset
            }
        }
        
        with patch.object(self.manager, 'calculate_unified_risk_score', return_value=mock_risk_data):
            with patch.object(self.manager, '_recalculate_confidence', return_value=85):
                result = self.manager.update_incident_with_new_alerts(
                    'INC-2026-000012',
                    ['alert-escalate'],
                    [{'risk_score': 90, 'agent': {'name': 'critical-server'}}]
                )
        
        # Verify priority was escalated
        assert result.priority == 'Critical'
    
    @patch('backend.services.incident_manager.get_db_session')
    def test_update_incident_adds_timeline_entry(self, mock_get_session):
        """Test that timeline entry is added when incident is updated"""
        existing_incident = Incident(
            incident_id='INC-2026-000013',
            attack_type='ssh_brute_force',
            severity='Medium',
            priority='Medium',
            confidence_score=70,
            risk_score=55,
            alert_count=3
        )
        
        mock_session = MagicMock()
        mock_session.query.return_value.filter.return_value.first.return_value = existing_incident
        mock_get_session.return_value = mock_session
        
        mock_risk_data = {
            'risk_score': 65,
            'breakdown': {'asset_criticality': {'value': 50}}
        }
        
        with patch.object(self.manager, 'calculate_unified_risk_score', return_value=mock_risk_data):
            with patch.object(self.manager, '_recalculate_confidence', return_value=75):
                result = self.manager.update_incident_with_new_alerts(
                    'INC-2026-000013',
                    ['alert-new1', 'alert-new2'],
                    [{'risk_score': 60, 'agent': {'name': 'host1'}}] * 5
                )
        
        # Verify timeline entry was added
        add_calls = [call for call in mock_session.add.call_args_list]
        timeline_adds = [
            call for call in add_calls
            if len(call[0]) > 0 and isinstance(call[0][0], IncidentTimeline)
        ]
        assert len(timeline_adds) >= 1
    
    @patch('backend.services.incident_manager.get_db_session')
    def test_update_incident_not_found(self, mock_get_session):
        """Test updating non-existent incident returns None"""
        mock_session = MagicMock()
        mock_session.query.return_value.filter.return_value.first.return_value = None
        mock_get_session.return_value = mock_session
        
        result = self.manager.update_incident_with_new_alerts(
            'INC-2026-999999',
            ['alert-new'],
            [{'risk_score': 50, 'agent': {'name': 'host1'}}]
        )
        
        assert result is None


class TestSeverityAndPriorityCalculation:
    """Test suite for severity and priority calculation logic"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.manager = IncidentManager()
    
    def test_calculate_severity_from_risk_score(self):
        """Test severity calculation based on risk score"""
        test_cases = [
            (85, 10, 'Critical'),
            (75, 10, 'High'),
            (55, 10, 'Medium'),
            (35, 10, 'Low')
        ]
        
        for risk_score, alert_count, expected_severity in test_cases:
            severity = self.manager._calculate_severity_from_risk(risk_score, alert_count)
            assert severity == expected_severity
    
    def test_calculate_severity_escalation_high_volume(self):
        """Test severity escalation when alert count > 100"""
        # Medium severity (risk_score=50) should escalate to High with 101 alerts
        severity = self.manager._calculate_severity_from_risk(50, 101)
        assert severity == 'High'
        
        # High severity (risk_score=70) should escalate to Critical with 101 alerts
        severity = self.manager._calculate_severity_from_risk(70, 101)
        assert severity == 'Critical'
        
        # Critical severity stays Critical (can't escalate further)
        severity = self.manager._calculate_severity_from_risk(85, 101)
        assert severity == 'Critical'
    
    def test_calculate_priority_matrix(self):
        """Test priority calculation matrix"""
        test_cases = [
            # (severity, asset_criticality, expected_priority)
            # Severity scores: Critical=4, High=3, Medium=2, Low=1
            # Asset scores: >=75=4, >=50=3, >=25=2, <25=1
            # Combined = (severity + asset) / 2
            # Critical: >=3.5, High: >=2.5, Medium: >=1.5, Low: <1.5
            ('Critical', 100, 'Critical'),  # (4+4)/2 = 4.0 -> Critical
            ('Critical', 25, 'High'),       # (4+2)/2 = 3.0 -> High
            ('Medium', 100, 'High'),        # (2+4)/2 = 3.0 -> High
            ('Low', 20, 'Low'),             # (1+1)/2 = 1.0 -> Low
            ('High', 75, 'Critical'),       # (3+4)/2 = 3.5 -> Critical
            ('Medium', 50, 'High'),         # (2+3)/2 = 2.5 -> High
            ('Low', 50, 'Medium'),          # (1+3)/2 = 2.0 -> Medium
            ('High', 50, 'High')            # (3+3)/2 = 3.0 -> High
        ]
        
        for severity, asset_crit, expected_priority in test_cases:
            priority = self.manager._calculate_priority(severity, asset_crit)
            assert priority == expected_priority, \
                f"Severity {severity} + Asset {asset_crit} should be {expected_priority}, got {priority}"


class TestConfidenceRecalculation:
    """Test suite for confidence score recalculation"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.manager = IncidentManager()
    
    def test_recalculate_confidence_same_source_ip(self):
        """Test confidence boost for same source IP"""
        alerts = [
            {'source_ip': '192.168.1.100', 'agent': {'name': 'host1'}},
            {'source_ip': '192.168.1.100', 'agent': {'name': 'host1'}},
            {'source_ip': '192.168.1.100', 'agent': {'name': 'host1'}}
        ]
        
        confidence = self.manager._recalculate_confidence(alerts)
        # Base 50 + same IP 10 + same host 10 = 70
        assert confidence >= 60
    
    def test_recalculate_confidence_same_user(self):
        """Test confidence boost for same user"""
        alerts = [
            {'user': 'admin', 'agent': {'name': 'host1'}},
            {'user': 'admin', 'agent': {'name': 'host1'}},
            {'user': 'admin', 'agent': {'name': 'host1'}}
        ]
        
        confidence = self.manager._recalculate_confidence(alerts)
        # Base 50 + same user 15 + same host 10 = 75
        assert confidence >= 70
    
    def test_recalculate_confidence_same_mitre_technique(self):
        """Test confidence boost for same MITRE technique"""
        alerts = [
            {'mitre_techniques': ['T1110'], 'agent': {'name': 'host1'}},
            {'mitre_techniques': ['T1110'], 'agent': {'name': 'host1'}},
            {'mitre_techniques': ['T1110'], 'agent': {'name': 'host1'}}
        ]
        
        confidence = self.manager._recalculate_confidence(alerts)
        # Base 50 + same MITRE 15 + same host 10 = 75
        assert confidence >= 70
    
    def test_recalculate_confidence_temporal_clustering(self):
        """Test confidence boost for tight temporal clustering"""
        base_time = datetime(2026, 1, 15, 10, 0, 0)
        alerts = [
            {'timestamp': base_time.isoformat(), 'agent': {'name': 'host1'}},
            {'timestamp': (base_time).isoformat(), 'agent': {'name': 'host1'}},
            {'timestamp': (base_time).isoformat(), 'agent': {'name': 'host1'}}
        ]
        
        confidence = self.manager._recalculate_confidence(alerts)
        # Base 50 + temporal 10 + same host 10 = 70
        assert confidence >= 60
    
    def test_recalculate_confidence_maximum_score(self):
        """Test that confidence is capped at 100"""
        alerts = [
            {
                'source_ip': '192.168.1.100',
                'user': 'admin',
                'mitre_techniques': ['T1110'],
                'timestamp': datetime.utcnow().isoformat(),
                'agent': {'name': 'host1'}
            }
        ] * 3
        
        confidence = self.manager._recalculate_confidence(alerts)
        # Should be capped at 100
        assert confidence <= 100


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
