"""
Unit tests for confidence scoring algorithm (Task 1.2)

Direct unit tests of the _calculate_confidence method
"""
from backend.processors.correlation_engine import CorrelationEngine
from datetime import datetime, timedelta

def create_alert(source_ip='192.168.1.1', target_host='server-01', 
                user='unknown', timestamp=None, mitre_technique='T1110'):
    """Create a test alert"""
    if timestamp is None:
        timestamp = datetime.utcnow()
    
    return {
        'id': f'alert-{timestamp.timestamp()}',
        'timestamp': timestamp.isoformat() + 'Z',
        'attack_type': 'ssh_brute_force',
        'data': {
            'srcip': source_ip,
            'dstuser': user
        },
        'agent': {
            'name': target_host
        },
        'rule': {
            'mitre': {
                'technique': [mitre_technique] if mitre_technique else []
            }
        }
    }

def test_base_score():
    """Test base score of 50"""
    print("\n=== Test 1: Base Score ===")
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # All different attributes, spread over time
    alerts = [
        create_alert('192.168.1.1', 'server-01', 'user1', base_time, 'T1110'),
        create_alert('192.168.1.2', 'server-02', 'user2', base_time + timedelta(minutes=2), 'T1111'),
        create_alert('192.168.1.3', 'server-03', 'user3', base_time + timedelta(minutes=4), 'T1112'),
    ]
    
    score = engine._calculate_confidence(alerts)
    print(f"Score: {score}, Expected: 50")
    assert score == 50, f"Expected 50, got {score}"
    print("✓ Passed")

def test_same_ip_bonus():
    """Test +10 for same IP"""
    print("\n=== Test 2: Same IP Bonus (+10) ===")
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # Same IP, different hosts and users
    alerts = [
        create_alert('45.142.212.61', 'server-01', 'user1', base_time, 'T1110'),
        create_alert('45.142.212.61', 'server-02', 'user2', base_time + timedelta(minutes=2), 'T1111'),
        create_alert('45.142.212.61', 'server-03', 'user3', base_time + timedelta(minutes=4), 'T1112'),
    ]
    
    score = engine._calculate_confidence(alerts)
    print(f"Score: {score}, Expected: 60 (50 + 10)")
    assert score == 60, f"Expected 60, got {score}"
    print("✓ Passed")

def test_same_host_bonus():
    """Test +10 for same host"""
    print("\n=== Test 3: Same Host Bonus (+10) ===")
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # Same host, different IPs and users
    alerts = [
        create_alert('192.168.1.1', 'web-server-01', 'user1', base_time, 'T1110'),
        create_alert('192.168.1.2', 'web-server-01', 'user2', base_time + timedelta(minutes=2), 'T1111'),
        create_alert('192.168.1.3', 'web-server-01', 'user3', base_time + timedelta(minutes=4), 'T1112'),
    ]
    
    score = engine._calculate_confidence(alerts)
    print(f"Score: {score}, Expected: 60 (50 + 10)")
    assert score == 60, f"Expected 60, got {score}"
    print("✓ Passed")

def test_same_user_bonus():
    """Test +15 for same user"""
    print("\n=== Test 4: Same User Bonus (+15) ===")
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # Same user, different IPs and hosts
    alerts = [
        create_alert('192.168.1.1', 'server-01', 'admin', base_time, 'T1110'),
        create_alert('192.168.1.2', 'server-02', 'admin', base_time + timedelta(minutes=2), 'T1111'),
        create_alert('192.168.1.3', 'server-03', 'admin', base_time + timedelta(minutes=4), 'T1112'),
    ]
    
    score = engine._calculate_confidence(alerts)
    print(f"Score: {score}, Expected: 65 (50 + 15)")
    assert score == 65, f"Expected 65, got {score}"
    print("✓ Passed")

def test_temporal_proximity_bonus():
    """Test +10 for temporal proximity"""
    print("\n=== Test 5: Temporal Proximity Bonus (+10) ===")
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # Within 10% of 600-second window (60 seconds)
    alerts = [
        create_alert('192.168.1.1', 'server-01', 'user1', base_time, 'T1110'),
        create_alert('192.168.1.2', 'server-02', 'user2', base_time + timedelta(seconds=20), 'T1111'),
        create_alert('192.168.1.3', 'server-03', 'user3', base_time + timedelta(seconds=40), 'T1112'),
    ]
    
    score = engine._calculate_confidence(alerts)
    print(f"Score: {score}, Expected: 60 (50 + 10)")
    print(f"Time span: 40 seconds (within 60-second threshold)")
    assert score == 60, f"Expected 60, got {score}"
    print("✓ Passed")

def test_mitre_technique_bonus():
    """Test +15 for shared MITRE technique"""
    print("\n=== Test 6: MITRE Technique Bonus (+15) ===")
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # Same MITRE technique, different IPs, hosts, users
    alerts = [
        create_alert('192.168.1.1', 'server-01', 'user1', base_time, 'T1110'),
        create_alert('192.168.1.2', 'server-02', 'user2', base_time + timedelta(minutes=2), 'T1110'),
        create_alert('192.168.1.3', 'server-03', 'user3', base_time + timedelta(minutes=4), 'T1110'),
    ]
    
    score = engine._calculate_confidence(alerts)
    print(f"Score: {score}, Expected: 65 (50 + 15)")
    assert score == 65, f"Expected 65, got {score}"
    print("✓ Passed")

def test_multiple_bonuses():
    """Test multiple bonuses combined"""
    print("\n=== Test 7: Multiple Bonuses (IP + Host) ===")
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # Same IP and host
    alerts = [
        create_alert('45.142.212.61', 'web-server-01', 'user1', base_time, 'T1110'),
        create_alert('45.142.212.61', 'web-server-01', 'user2', base_time + timedelta(minutes=2), 'T1111'),
        create_alert('45.142.212.61', 'web-server-01', 'user3', base_time + timedelta(minutes=4), 'T1112'),
    ]
    
    score = engine._calculate_confidence(alerts)
    print(f"Score: {score}, Expected: 70 (50 + 10 + 10)")
    assert score == 70, f"Expected 70, got {score}"
    print("✓ Passed")

def test_all_bonuses_capped():
    """Test all bonuses capped at 100"""
    print("\n=== Test 8: All Bonuses Capped at 100 ===")
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # All matching attributes
    alerts = [
        create_alert('45.142.212.61', 'web-server-01', 'admin', base_time, 'T1110'),
        create_alert('45.142.212.61', 'web-server-01', 'admin', base_time + timedelta(seconds=10), 'T1110'),
        create_alert('45.142.212.61', 'web-server-01', 'admin', base_time + timedelta(seconds=20), 'T1110'),
    ]
    
    score = engine._calculate_confidence(alerts)
    print(f"Score: {score}")
    print(f"Calculation: 50 + 10 (IP) + 10 (host) + 15 (user) + 10 (temporal) + 15 (MITRE) = 110")
    print(f"Expected: 100 (capped)")
    assert score == 100, f"Expected 100, got {score}"
    print("✓ Passed")

def test_empty_alerts():
    """Test empty alerts return 0"""
    print("\n=== Test 9: Empty Alerts ===")
    engine = CorrelationEngine()
    
    score = engine._calculate_confidence([])
    print(f"Score: {score}, Expected: 0")
    assert score == 0, f"Expected 0, got {score}"
    print("✓ Passed")

def test_unknown_values_ignored():
    """Test that 'unknown' values don't trigger bonuses"""
    print("\n=== Test 10: Unknown Values Ignored ===")
    engine = CorrelationEngine()
    base_time = datetime.utcnow()
    
    # All have 'unknown' for IP, host, user
    alerts = [
        create_alert('unknown', 'unknown', 'unknown', base_time, 'T1110'),
        create_alert('unknown', 'unknown', 'unknown', base_time + timedelta(seconds=10), 'T1110'),
        create_alert('unknown', 'unknown', 'unknown', base_time + timedelta(seconds=20), 'T1110'),
    ]
    
    score = engine._calculate_confidence(alerts)
    print(f"Score: {score}")
    print(f"Expected: 75 (50 base + 10 temporal + 15 MITRE)")
    print(f"Note: 'unknown' values should not trigger entity bonuses")
    assert score == 75, f"Expected 75, got {score}"
    print("✓ Passed")

def main():
    """Run all unit tests"""
    print("=" * 70)
    print("Confidence Scoring Unit Tests (Task 1.2)")
    print("=" * 70)
    
    try:
        test_base_score()
        test_same_ip_bonus()
        test_same_host_bonus()
        test_same_user_bonus()
        test_temporal_proximity_bonus()
        test_mitre_technique_bonus()
        test_multiple_bonuses()
        test_all_bonuses_capped()
        test_empty_alerts()
        test_unknown_values_ignored()
        
        print("\n" + "=" * 70)
        print("✓ All unit tests passed!")
        print("=" * 70)
        print("\nTask 1.2 Validation Complete:")
        print("  ✓ Base score: 50")
        print("  ✓ Same source IP: +10")
        print("  ✓ Same target host: +10")
        print("  ✓ Same user: +15")
        print("  ✓ Temporal proximity: +10")
        print("  ✓ MITRE technique: +15")
        print("  ✓ Cap at 100: Verified")
        print("  ✓ Edge cases: Handled")
        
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
