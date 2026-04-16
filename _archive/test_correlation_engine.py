"""
Test script for enhanced correlation engine
"""
from backend.processors.correlation_engine import CorrelationEngine
from datetime import datetime, timedelta
import json

def create_test_alert(attack_type, source_ip, target_host, user='unknown', timestamp=None, risk_score=70):
    """Create a test alert"""
    if timestamp is None:
        timestamp = datetime.utcnow()
    
    return {
        'id': f'alert-{timestamp.timestamp()}',
        'timestamp': timestamp.isoformat() + 'Z',
        'attack_type': attack_type,
        'risk_score': risk_score,
        'data': {
            'srcip': source_ip,
            'dstuser': user
        },
        'agent': {
            'name': target_host
        },
        'rule': {
            'id': '5710',
            'level': 10,
            'description': 'SSH authentication failed',
            'mitre': {
                'technique': ['T1110'],
                'tactic': ['Credential Access']
            }
        }
    }

def test_ssh_brute_force_correlation():
    """Test SSH brute force attack correlation"""
    print("\n=== Test 1: SSH Brute Force Correlation ===")
    
    engine = CorrelationEngine()
    
    # Create 6 SSH brute force alerts from same IP to same host within 5 minutes
    base_time = datetime.utcnow()
    alerts = []
    for i in range(6):
        alert = create_test_alert(
            attack_type='ssh_brute_force',
            source_ip='45.142.212.61',
            target_host='web-server-01',
            timestamp=base_time + timedelta(seconds=i*30)
        )
        alerts.append(alert)
    
    incidents = engine.correlate_alerts(alerts)
    
    print(f"Input: {len(alerts)} SSH brute force alerts")
    print(f"Output: {len(incidents)} incident(s)")
    
    if incidents:
        incident = incidents[0]
        print(f"\nIncident Details:")
        print(f"  ID: {incident['incident_id']}")
        print(f"  Title: {incident['title']}")
        print(f"  Attack Type: {incident['attack_type']}")
        print(f"  Severity: {incident['severity']}")
        print(f"  Confidence Score: {incident['confidence_score']}")
        print(f"  Risk Score: {incident['risk_score']}")
        print(f"  Alert Count: {incident['alert_count']}")
        print(f"  Source IPs: {incident['source_ips']}")
        print(f"  Target Hosts: {incident['target_hosts']}")
        print(f"  MITRE Techniques: {incident['mitre_techniques']}")
        print(f"  Attack Fingerprint: {incident['attack_fingerprint'][:16]}...")
    
    assert len(incidents) == 1, "Should create 1 incident"
    assert incidents[0]['alert_count'] == 6, "Should have 6 alerts"
    assert incidents[0]['confidence_score'] >= 70, "Should have high confidence"
    print("\n✓ Test passed!")

def test_multi_attack_type_correlation():
    """Test correlation with multiple attack types"""
    print("\n=== Test 2: Multi-Attack Type Correlation ===")
    
    engine = CorrelationEngine()
    
    base_time = datetime.utcnow()
    alerts = []
    
    # 5 SSH brute force alerts
    for i in range(5):
        alerts.append(create_test_alert(
            attack_type='ssh_brute_force',
            source_ip='45.142.212.61',
            target_host='web-server-01',
            timestamp=base_time + timedelta(seconds=i*30)
        ))
    
    # 3 web attack alerts
    for i in range(3):
        alerts.append(create_test_alert(
            attack_type='web_attack',
            source_ip='185.220.101.50',
            target_host='web-server-02',
            timestamp=base_time + timedelta(seconds=i*20)
        ))
    
    incidents = engine.correlate_alerts(alerts)
    
    print(f"Input: {len(alerts)} alerts (5 SSH + 3 Web)")
    print(f"Output: {len(incidents)} incident(s)")
    
    for incident in incidents:
        print(f"\n  Incident: {incident['attack_type']}")
        print(f"    Alert Count: {incident['alert_count']}")
        print(f"    Confidence: {incident['confidence_score']}")
    
    assert len(incidents) == 2, "Should create 2 incidents (1 SSH, 1 Web)"
    print("\n✓ Test passed!")

def test_entity_correlation():
    """Test entity-based correlation"""
    print("\n=== Test 3: Entity Correlation ===")
    
    engine = CorrelationEngine()
    
    base_time = datetime.utcnow()
    alerts = []
    
    # 3 alerts from IP1 to Host1
    for i in range(3):
        alerts.append(create_test_alert(
            attack_type='ssh_brute_force',
            source_ip='45.142.212.61',
            target_host='web-server-01',
            timestamp=base_time + timedelta(seconds=i*30)
        ))
    
    # 3 alerts from IP2 to Host2 (different entities)
    for i in range(3):
        alerts.append(create_test_alert(
            attack_type='ssh_brute_force',
            source_ip='185.220.101.50',
            target_host='web-server-02',
            timestamp=base_time + timedelta(seconds=i*30)
        ))
    
    incidents = engine.correlate_alerts(alerts)
    
    print(f"Input: {len(alerts)} SSH alerts from 2 different source IPs")
    print(f"Output: {len(incidents)} incident(s)")
    
    # Should create 2 separate incidents due to different entities
    # But both have only 3 alerts, which is below the threshold of 5 for SSH
    print(f"Note: SSH brute force requires minimum 5 alerts")
    print(f"Each entity group has only 3 alerts, so no incidents created")
    
    assert len(incidents) == 0, "Should create 0 incidents (below threshold)"
    print("\n✓ Test passed!")

def test_time_window_enforcement():
    """Test time window enforcement"""
    print("\n=== Test 4: Time Window Enforcement ===")
    
    engine = CorrelationEngine()
    
    base_time = datetime.utcnow()
    alerts = []
    
    # 3 alerts within 5 minutes
    for i in range(3):
        alerts.append(create_test_alert(
            attack_type='ssh_brute_force',
            source_ip='45.142.212.61',
            target_host='web-server-01',
            timestamp=base_time + timedelta(seconds=i*60)
        ))
    
    # 3 alerts 15 minutes later (outside 10-minute window)
    for i in range(3):
        alerts.append(create_test_alert(
            attack_type='ssh_brute_force',
            source_ip='45.142.212.61',
            target_host='web-server-01',
            timestamp=base_time + timedelta(minutes=15) + timedelta(seconds=i*60)
        ))
    
    incidents = engine.correlate_alerts(alerts)
    
    print(f"Input: {len(alerts)} SSH alerts in 2 time clusters")
    print(f"Output: {len(incidents)} incident(s)")
    print(f"Note: Each cluster has 3 alerts, below threshold of 5")
    
    assert len(incidents) == 0, "Should create 0 incidents (each cluster below threshold)"
    print("\n✓ Test passed!")

def test_configuration():
    """Test configuration methods"""
    print("\n=== Test 5: Configuration Methods ===")
    
    engine = CorrelationEngine()
    
    # Test time window configuration
    print("Testing time window configuration...")
    engine.configure_time_window('ssh_brute_force', 1200)
    config = engine.get_time_window_config()
    assert config['ssh_brute_force'] == 1200, "Time window should be updated"
    print(f"  ✓ Time window configured: {config['ssh_brute_force']} seconds")
    
    # Test threshold configuration
    print("Testing threshold configuration...")
    engine.configure_threshold('ssh_brute_force', 3)
    assert engine._get_min_threshold('ssh_brute_force') == 3, "Threshold should be updated"
    print(f"  ✓ Threshold configured: 3 alerts")
    
    # Test custom rule
    print("Testing custom rule addition...")
    engine.add_custom_rule('custom_attack', {
        'time_window': 300,
        'min_threshold': 2
    })
    assert 'custom_attack' in engine._custom_rules, "Custom rule should be added"
    print(f"  ✓ Custom rule added")
    
    # Test stats
    stats = engine.get_correlation_stats()
    print(f"\nCorrelation Engine Stats:")
    print(f"  Attack Patterns: {stats['attack_patterns']}")
    print(f"  Custom Rules: {stats['custom_rules']}")
    print(f"  Time Window Overrides: {stats['time_window_overrides']}")
    print(f"  Supported Attack Types: {', '.join(stats['supported_attack_types'])}")
    
    print("\n✓ Test passed!")

def main():
    """Run all tests"""
    print("=" * 60)
    print("Enhanced Correlation Engine Test Suite")
    print("=" * 60)
    
    try:
        test_ssh_brute_force_correlation()
        test_multi_attack_type_correlation()
        test_entity_correlation()
        test_time_window_enforcement()
        test_configuration()
        
        print("\n" + "=" * 60)
        print("✓ All tests passed!")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\n✗ Test failed: {e}")
        return 1
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == '__main__':
    exit(main())
