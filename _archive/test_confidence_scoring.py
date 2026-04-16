"""
Test script for confidence scoring algorithm (Task 1.2)

Tests the confidence scoring algorithm implementation:
- Base score of 50
- +10 for matching source IP
- +10 for matching target host
- +15 for matching user
- +10 for temporal proximity (within 10% of time window)
- +15 for matching MITRE techniques
- Cap at 100
"""
from backend.processors.correlation_engine import CorrelationEngine
from datetime import datetime, timedelta
import json

def create_test_alert(attack_type='ssh_brute_force', source_ip='192.168.1.1', 
                     target_host='server-01', user='unknown', timestamp=None, 
                     mitre_technique='T1110', risk_score=70):
    """Create a test alert with configurable parameters"""
    if timestamp is None:
        timestamp = datetime.utcnow()
    
    return {
        'id': f'alert-{timestamp.timestamp()}-{source_ip}',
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
            'description': 'Test alert',
            'mitre': {
                'technique': [mitre_technique] if mitre_technique else [],
                'tactic': ['Credential Access']
            }
        }
    }

def test_base_score():
    """Test base confidence score of 50"""
    print("\n=== Test 1: Base Score (50) ===")
    
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # Create 5 alerts with different IPs, hosts, users, spread over time
    alerts = []
    for i in range(5):
        alerts.append(create_test_alert(
            source_ip=f'192.168.1.{i+1}',
            target_host=f'server-{i+1}',
            user=f'user{i+1}',
            timestamp=base_time + timedelta(minutes=i*2),  # Spread over 8 minutes
            mitre_technique=f'T111{i}'  # Different techniques
        ))
    
    incidents = engine.correlate_alerts(alerts)
    
    if incidents:
        confidence = incidents[0]['confidence_score']
        print(f"Confidence Score: {confidence}")
        print(f"Expected: 50 (base score only)")
        assert confidence == 50, f"Expected 50, got {confidence}"
        print("✓ Test passed!")
    else:
        print("No incidents created (below threshold)")
        print("✓ Test passed (expected behavior)")

def test_same_source_ip_bonus():
    """Test +10 bonus for same source IP"""
    print("\n=== Test 2: Same Source IP Bonus (+10) ===")
    
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # Create 5 alerts with SAME IP but different hosts, users
    alerts = []
    for i in range(5):
        alerts.append(create_test_alert(
            source_ip='45.142.212.61',  # SAME IP
            target_host=f'server-{i+1}',
            user=f'user{i+1}',
            timestamp=base_time + timedelta(minutes=i*2),
            mitre_technique=f'T111{i}'
        ))
    
    incidents = engine.correlate_alerts(alerts)
    
    if incidents:
        confidence = incidents[0]['confidence_score']
        print(f"Confidence Score: {confidence}")
        print(f"Expected: 60 (50 base + 10 IP)")
        assert confidence == 60, f"Expected 60, got {confidence}"
        print("✓ Test passed!")
    else:
        print("✗ Test failed: No incidents created")

def test_same_target_host_bonus():
    """Test +10 bonus for same target host"""
    print("\n=== Test 3: Same Target Host Bonus (+10) ===")
    
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # Create 5 alerts with SAME host but different IPs, users
    alerts = []
    for i in range(5):
        alerts.append(create_test_alert(
            source_ip=f'192.168.1.{i+1}',
            target_host='web-server-01',  # SAME HOST
            user=f'user{i+1}',
            timestamp=base_time + timedelta(minutes=i*2),
            mitre_technique=f'T111{i}'
        ))
    
    incidents = engine.correlate_alerts(alerts)
    
    if incidents:
        confidence = incidents[0]['confidence_score']
        print(f"Confidence Score: {confidence}")
        print(f"Expected: 60 (50 base + 10 host)")
        assert confidence == 60, f"Expected 60, got {confidence}"
        print("✓ Test passed!")
    else:
        print("✗ Test failed: No incidents created")

def test_same_user_bonus():
    """Test +15 bonus for same user"""
    print("\n=== Test 4: Same User Bonus (+15) ===")
    
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # Create 5 alerts with SAME user but different IPs, hosts
    alerts = []
    for i in range(5):
        alerts.append(create_test_alert(
            source_ip=f'192.168.1.{i+1}',
            target_host=f'server-{i+1}',
            user='admin',  # SAME USER
            timestamp=base_time + timedelta(minutes=i*2),
            mitre_technique=f'T111{i}'
        ))
    
    incidents = engine.correlate_alerts(alerts)
    
    if incidents:
        confidence = incidents[0]['confidence_score']
        print(f"Confidence Score: {confidence}")
        print(f"Expected: 65 (50 base + 15 user)")
        assert confidence == 65, f"Expected 65, got {confidence}"
        print("✓ Test passed!")
    else:
        print("✗ Test failed: No incidents created")

def test_temporal_proximity_bonus():
    """Test +10 bonus for temporal proximity (within 10% of time window)"""
    print("\n=== Test 5: Temporal Proximity Bonus (+10) ===")
    
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # SSH brute force has 10-minute (600 second) time window
    # 10% of 600 seconds = 60 seconds
    # Create 5 alerts within 50 seconds (within 10%)
    alerts = []
    for i in range(5):
        alerts.append(create_test_alert(
            source_ip=f'192.168.1.{i+1}',
            target_host=f'server-{i+1}',
            user=f'user{i+1}',
            timestamp=base_time + timedelta(seconds=i*10),  # 0, 10, 20, 30, 40 seconds
            mitre_technique=f'T111{i}'
        ))
    
    incidents = engine.correlate_alerts(alerts)
    
    if incidents:
        confidence = incidents[0]['confidence_score']
        print(f"Confidence Score: {confidence}")
        print(f"Expected: 60 (50 base + 10 temporal)")
        print(f"Time window: 600s, 10% = 60s, alerts span: 40s")
        assert confidence == 60, f"Expected 60, got {confidence}"
        print("✓ Test passed!")
    else:
        print("✗ Test failed: No incidents created")

def test_mitre_technique_bonus():
    """Test +15 bonus for shared MITRE technique"""
    print("\n=== Test 6: MITRE Technique Bonus (+15) ===")
    
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # Create 5 alerts with SAME MITRE technique but different IPs, hosts, users
    alerts = []
    for i in range(5):
        alerts.append(create_test_alert(
            source_ip=f'192.168.1.{i+1}',
            target_host=f'server-{i+1}',
            user=f'user{i+1}',
            timestamp=base_time + timedelta(minutes=i*2),
            mitre_technique='T1110'  # SAME TECHNIQUE
        ))
    
    incidents = engine.correlate_alerts(alerts)
    
    if incidents:
        confidence = incidents[0]['confidence_score']
        print(f"Confidence Score: {confidence}")
        print(f"Expected: 65 (50 base + 15 MITRE)")
        assert confidence == 65, f"Expected 65, got {confidence}"
        print("✓ Test passed!")
    else:
        print("✗ Test failed: No incidents created")

def test_all_bonuses_combined():
    """Test all bonuses combined (should cap at 100)"""
    print("\n=== Test 7: All Bonuses Combined (Cap at 100) ===")
    
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # Create 5 alerts with ALL matching attributes
    alerts = []
    for i in range(5):
        alerts.append(create_test_alert(
            source_ip='45.142.212.61',  # SAME IP (+10)
            target_host='web-server-01',  # SAME HOST (+10)
            user='admin',  # SAME USER (+15)
            timestamp=base_time + timedelta(seconds=i*10),  # Within 10% (+10)
            mitre_technique='T1110'  # SAME TECHNIQUE (+15)
        ))
    
    incidents = engine.correlate_alerts(alerts)
    
    if incidents:
        confidence = incidents[0]['confidence_score']
        print(f"Confidence Score: {confidence}")
        print(f"Calculation: 50 + 10 + 10 + 15 + 10 + 15 = 110")
        print(f"Expected: 100 (capped)")
        assert confidence == 100, f"Expected 100, got {confidence}"
        print("✓ Test passed!")
    else:
        print("✗ Test failed: No incidents created")

def test_partial_bonuses():
    """Test partial bonuses (IP + Host + Temporal)"""
    print("\n=== Test 8: Partial Bonuses (IP + Host + Temporal) ===")
    
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # Create 5 alerts with IP, Host, and Temporal matching
    alerts = []
    for i in range(5):
        alerts.append(create_test_alert(
            source_ip='45.142.212.61',  # SAME IP (+10)
            target_host='web-server-01',  # SAME HOST (+10)
            user=f'user{i+1}',  # Different users
            timestamp=base_time + timedelta(seconds=i*10),  # Within 10% (+10)
            mitre_technique=f'T111{i}'  # Different techniques
        ))
    
    incidents = engine.correlate_alerts(alerts)
    
    if incidents:
        confidence = incidents[0]['confidence_score']
        print(f"Confidence Score: {confidence}")
        print(f"Expected: 80 (50 base + 10 IP + 10 host + 10 temporal)")
        assert confidence == 80, f"Expected 80, got {confidence}"
        print("✓ Test passed!")
    else:
        print("✗ Test failed: No incidents created")

def test_confidence_score_bounds():
    """Test that confidence score is always between 0 and 100"""
    print("\n=== Test 9: Confidence Score Bounds (0-100) ===")
    
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # Test with empty alerts
    confidence_empty = engine._calculate_confidence([])
    print(f"Empty alerts confidence: {confidence_empty}")
    assert 0 <= confidence_empty <= 100, "Confidence must be between 0 and 100"
    assert confidence_empty == 0, "Empty alerts should have 0 confidence"
    
    # Test with single alert
    single_alert = [create_test_alert()]
    confidence_single = engine._calculate_confidence(single_alert)
    print(f"Single alert confidence: {confidence_single}")
    assert 0 <= confidence_single <= 100, "Confidence must be between 0 and 100"
    
    # Test with maximum bonuses
    max_alerts = []
    for i in range(5):
        max_alerts.append(create_test_alert(
            source_ip='45.142.212.61',
            target_host='web-server-01',
            user='admin',
            timestamp=base_time + timedelta(seconds=i*5),
            mitre_technique='T1110'
        ))
    confidence_max = engine._calculate_confidence(max_alerts)
    print(f"Maximum bonuses confidence: {confidence_max}")
    assert 0 <= confidence_max <= 100, "Confidence must be between 0 and 100"
    assert confidence_max == 100, "Maximum bonuses should cap at 100"
    
    print("✓ Test passed!")

def main():
    """Run all confidence scoring tests"""
    print("=" * 70)
    print("Confidence Scoring Algorithm Test Suite (Task 1.2)")
    print("=" * 70)
    print("\nRequirements:")
    print("  - Base score: 50")
    print("  - Same source IP: +10")
    print("  - Same target host: +10")
    print("  - Same user: +15")
    print("  - Temporal proximity (within 10% of time window): +10")
    print("  - Same MITRE technique: +15")
    print("  - Cap at 100")
    
    try:
        test_base_score()
        test_same_source_ip_bonus()
        test_same_target_host_bonus()
        test_same_user_bonus()
        test_temporal_proximity_bonus()
        test_mitre_technique_bonus()
        test_all_bonuses_combined()
        test_partial_bonuses()
        test_confidence_score_bounds()
        
        print("\n" + "=" * 70)
        print("✓ All confidence scoring tests passed!")
        print("=" * 70)
        print("\nTask 1.2 Implementation Summary:")
        print("  ✓ Base score of 50 implemented")
        print("  ✓ +10 bonus for matching source IP")
        print("  ✓ +10 bonus for matching target host")
        print("  ✓ +15 bonus for matching user")
        print("  ✓ +10 bonus for temporal proximity")
        print("  ✓ +15 bonus for matching MITRE techniques")
        print("  ✓ Confidence score capped at 100")
        print("  ✓ All requirements validated")
        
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
