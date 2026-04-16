"""
Unit tests for unified risk score calculation (Task 2.4)
Tests the risk scoring algorithm with all components
"""
import pytest
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
from backend.services.incident_manager import IncidentManager
from backend.database.models import Incident, IncidentThreatIntel


class TestUnifiedRiskScoring:
    """Test suite for unified risk score calculation"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.manager = IncidentManager()
        self.mock_session = Mock()
    
    def test_calculate_unified_risk_score_all_components(self):
        """Test risk score calculation with all components"""
        # Create mock incident
        incident = Incident(
            incident_id='INC-2026-000001',
            attack_type='malware_detection',
            title='Test Incident'
        )
        
        # Create enriched alerts with risk scores
        alerts = [
            {'risk_score': 80, 'agent': {'name': 'web-server-01'}},
            {'risk_score': 85, 'agent': {'name': 'web-server-01'}},
            {'risk_score': 90, 'agent': {'name': 'web-server-01'}}
        ]
        
        # Mock asset service to return critical asset
        with patch.object(self.manager, '_get_asset_criticality_score', return_value=100):
            # Mock threat intel to return high threat score
            with patch.object(self.manager, '_get_threat_intel_score', return_value=75):
                result = self.manager.calculate_unified_risk_score(
                    self.mock_session,
                    incident,
                    alerts
                )
        
        # Verify risk score calculation
        # Alert risk: 85 (avg) * 0.40 = 34.0
        # Asset criticality: 100 * 0.25 = 25.0
        # Threat intel: 75 * 0.20 = 15.0
        # Attack pattern: 100 (malware) * 0.15 = 15.0
        # Total: 89
        assert result['risk_score'] == 89
        assert result['classification'] == 'Critical'
        assert result['breakdown']['alert_risk']['value'] == 85
        assert result['breakdown']['asset_criticality']['value'] == 100
        assert result['breakdown']['threat_intel']['value'] == 75
        assert result['breakdown']['attack_pattern']['value'] == 100
    
    def test_risk_score_auto_escalation(self):
        """Test auto-escalation when risk score >= 85"""
        incident = Incident(
            incident_id='INC-2026-000002',
            attack_type='privilege_escalation',
            priority='High'
        )
        
        alerts = [
            {'risk_score': 90, 'agent': {'name': 'db-server-01'}}
        ]
        
        with patch.object(self.manager, '_get_asset_criticality_score', return_value=100):
            with patch.object(self.manager, '_get_threat_intel_score', return_value=80):
                result = self.manager.calculate_unified_risk_score(
                    self.mock_session,
                    incident,
                    alerts
                )
        
        # Verify auto-escalation occurred
        assert result['risk_score'] >= 85
        assert incident.priority == 'Critical'
    
    def test_alert_risk_component_calculation(self):
        """Test alert risk component (40% weight)"""
        incident = Incident(
            incident_id='INC-2026-000003',
            attack_type='ssh_brute_force'
        )
        
        # Alerts with varying risk scores
        alerts = [
            {'risk_score': 60, 'agent': {'name': 'host1'}},
            {'risk_score': 70, 'agent': {'name': 'host1'}},
            {'risk_score': 80, 'agent': {'name': 'host1'}}
        ]
        
        with patch.object(self.manager, '_get_asset_criticality_score', return_value=50):
            with patch.object(self.manager, '_get_threat_intel_score', return_value=50):
                result = self.manager.calculate_unified_risk_score(
                    self.mock_session,
                    incident,
                    alerts
                )
        
        # Average alert risk: (60 + 70 + 80) / 3 = 70
        assert result['breakdown']['alert_risk']['value'] == 70
        assert result['breakdown']['alert_risk']['weight'] == '40%'
        # Contribution: 70 * 0.40 = 28.0
        assert result['breakdown']['alert_risk']['contribution'] == 28.0
    
    def test_asset_criticality_component(self):
        """Test asset criticality component (25% weight)"""
        incident = Incident(
            incident_id='INC-2026-000004',
            attack_type='web_attack'
        )
        
        alerts = [
            {'risk_score': 50, 'agent': {'name': 'web-server-01'}}
        ]
        
        # Test with critical asset
        with patch.object(self.manager, '_get_asset_criticality_score', return_value=100):
            with patch.object(self.manager, '_get_threat_intel_score', return_value=50):
                result = self.manager.calculate_unified_risk_score(
                    self.mock_session,
                    incident,
                    alerts
                )
        
        assert result['breakdown']['asset_criticality']['value'] == 100
        assert result['breakdown']['asset_criticality']['weight'] == '25%'
        # Contribution: 100 * 0.25 = 25.0
        assert result['breakdown']['asset_criticality']['contribution'] == 25.0
    
    def test_threat_intel_component_default(self):
        """Test threat intel component with default value (20% weight)"""
        incident = Incident(
            incident_id='INC-2026-000005',
            attack_type='ssh_brute_force'
        )
        
        alerts = [
            {'risk_score': 50, 'agent': {'name': 'host1'}}
        ]
        
        # Mock no threat intel available
        with patch.object(self.manager, '_get_asset_criticality_score', return_value=50):
            with patch.object(self.manager, '_get_threat_intel_score', return_value=50):
                result = self.manager.calculate_unified_risk_score(
                    self.mock_session,
                    incident,
                    alerts
                )
        
        # Default threat intel score is 50
        assert result['breakdown']['threat_intel']['value'] == 50
        assert result['breakdown']['threat_intel']['weight'] == '20%'
        # Contribution: 50 * 0.20 = 10.0
        assert result['breakdown']['threat_intel']['contribution'] == 10.0
    
    def test_attack_pattern_scores(self):
        """Test attack pattern scoring for different attack types"""
        test_cases = [
            ('malware_detection', 100),
            ('privilege_escalation', 90),
            ('vulnerability_exploit', 85),
            ('ssh_brute_force', 70),
            ('windows_auth_failure', 65),
            ('web_attack', 60),
            ('file_integrity', 55),
            ('unknown_type', 50)  # Default
        ]
        
        for attack_type, expected_score in test_cases:
            score = self.manager._get_attack_pattern_score(attack_type)
            assert score == expected_score, f"Attack type {attack_type} should have score {expected_score}"
    
    def test_risk_score_classification(self):
        """Test risk score classification into categories"""
        test_cases = [
            (95, 'Critical'),
            (80, 'Critical'),
            (75, 'High'),
            (60, 'High'),
            (55, 'Medium'),
            (40, 'Medium'),
            (35, 'Low'),
            (0, 'Low')
        ]
        
        for risk_score, expected_class in test_cases:
            classification = self.manager._classify_risk_score(risk_score)
            assert classification == expected_class
    
    def test_extract_target_hosts(self):
        """Test extraction of unique target hosts from alerts"""
        alerts = [
            {'agent': {'name': 'web-server-01'}},
            {'agent': {'name': 'web-server-01'}},
            {'agent': {'name': 'web-server-02'}},
            {'agent': {'hostname': 'db-server-01'}},
            {'agent': {}}  # No host
        ]
        
        hosts = self.manager._extract_target_hosts(alerts)
        assert len(hosts) == 3
        assert 'web-server-01' in hosts
        assert 'web-server-02' in hosts
        assert 'db-server-01' in hosts
    
    def test_asset_criticality_with_service_unavailable(self):
        """Test graceful handling when Asset Service is unavailable"""
        with patch('backend.services.asset_service.AssetService', side_effect=Exception('Service unavailable')):
            score = self.manager._get_asset_criticality_score(['web-server-01'])
            # Should return default medium score
            assert score == 50
    
    def test_threat_intel_score_with_threat_actor(self):
        """Test threat intel score boost when threat actor is attributed"""
        incident = Incident(incident_id='INC-2026-000006')
        
        # Mock threat intel with threat actor
        mock_threat_intel = Mock()
        mock_threat_intel.ip_reputation = 60
        mock_threat_intel.threat_actor = 'APT29'
        
        with patch.object(self.manager, '_get_incident_threat_intel', return_value=mock_threat_intel):
            score = self.manager._get_threat_intel_score(incident)
            # Score should be boosted: 60 * 1.5 = 90
            assert score == 90
    
    def test_risk_score_with_no_alerts(self):
        """Test risk score calculation with empty alert list"""
        incident = Incident(
            incident_id='INC-2026-000007',
            attack_type='ssh_brute_force'
        )
        
        alerts = []
        
        with patch.object(self.manager, '_get_asset_criticality_score', return_value=50):
            with patch.object(self.manager, '_get_threat_intel_score', return_value=50):
                result = self.manager.calculate_unified_risk_score(
                    self.mock_session,
                    incident,
                    alerts
                )
        
        # Should use default values
        assert result['risk_score'] >= 0
        assert result['breakdown']['alert_risk']['value'] == 50


class TestAssetCriticalityIntegration:
    """Test asset criticality integration with Asset Service"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.manager = IncidentManager()
    
    def test_asset_criticality_mapping(self):
        """Test criticality level to score mapping"""
        test_cases = [
            ('critical', 100),
            ('high', 75),
            ('medium', 50),
            ('low', 25)
        ]
        
        for criticality, expected_score in test_cases:
            # Mock asset service response
            mock_inventory = {
                'agents': [
                    {'name': 'test-host', 'criticality': criticality}
                ]
            }
            
            with patch('backend.services.asset_service.AssetService') as MockAssetService:
                mock_service = MockAssetService.return_value
                mock_service.get_asset_inventory.return_value = mock_inventory
                
                score = self.manager._get_asset_criticality_score(['test-host'])
                assert score == expected_score
    
    def test_asset_criticality_default_when_not_found(self):
        """Test default criticality when asset not found"""
        mock_inventory = {
            'agents': [
                {'name': 'other-host', 'criticality': 'high'}
            ]
        }
        
        with patch('backend.services.asset_service.AssetService') as MockAssetService:
            mock_service = MockAssetService.return_value
            mock_service.get_asset_inventory.return_value = mock_inventory
            
            score = self.manager._get_asset_criticality_score(['unknown-host'])
            # Should return default medium score
            assert score == 50
    
    def test_asset_criticality_average_multiple_hosts(self):
        """Test average criticality across multiple hosts"""
        mock_inventory = {
            'agents': [
                {'name': 'host1', 'criticality': 'critical'},  # 100
                {'name': 'host2', 'criticality': 'low'}  # 25
            ]
        }
        
        with patch('backend.services.asset_service.AssetService') as MockAssetService:
            mock_service = MockAssetService.return_value
            mock_service.get_asset_inventory.return_value = mock_inventory
            
            score = self.manager._get_asset_criticality_score(['host1', 'host2'])
            # Average: (100 + 25) / 2 = 62.5 -> 62
            assert score == 62


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
