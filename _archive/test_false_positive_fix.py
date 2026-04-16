#!/usr/bin/env python3
"""
Test script to verify false positive functionality is working
"""
import requests
import json

def test_false_positive_marking():
    """Test marking an alert as false positive"""
    
    # First, get a list of alerts
    print("1. Fetching alerts...")
    try:
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=5')
        if response.status_code == 200:
            data = response.json()
            if data['success'] and data['alerts']:
                alert = data['alerts'][0]  # Get first alert
                alert_id = alert['alert_id']
                print(f"   Found alert: {alert_id} - {alert['rule_name']}")
                
                # Test marking as false positive
                print(f"2. Marking alert {alert_id} as false positive...")
                fp_response = requests.post(f'http://localhost:5000/api/alerts/{alert_id}/false-positive', 
                    json={
                        'analyst': 'test_user',
                        'reason': 'Testing false positive functionality',
                        'learn_pattern': True
                    },
                    headers={'Content-Type': 'application/json'}
                )
                
                print(f"   Response status: {fp_response.status_code}")
                print(f"   Response body: {fp_response.text}")
                
                if fp_response.status_code == 200:
                    fp_data = fp_response.json()
                    if fp_data.get('success'):
                        print("   ✅ False positive marked successfully!")
                        if fp_data.get('pattern_learned'):
                            print(f"   ✅ Pattern learned: {fp_data.get('pattern_id')}")
                        else:
                            print("   ⚠️  Pattern not learned")
                    else:
                        print(f"   ❌ Failed: {fp_data.get('error')}")
                else:
                    print(f"   ❌ HTTP Error: {fp_response.status_code}")
                    
            else:
                print("   ❌ No alerts found")
        else:
            print(f"   ❌ Failed to fetch alerts: {response.status_code}")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")

def test_false_positive_patterns():
    """Test getting false positive patterns"""
    print("\n3. Fetching false positive patterns...")
    try:
        response = requests.get('http://localhost:5000/api/alerts/false-positive/patterns')
        if response.status_code == 200:
            data = response.json()
            if data['success']:
                patterns = data['patterns']
                print(f"   Found {len(patterns)} patterns")
                for pattern in patterns[:3]:  # Show first 3
                    print(f"   - Pattern {pattern['pattern_id']}: Rule {pattern['rule_id']}, Confidence: {pattern['confidence']}")
            else:
                print(f"   ❌ Failed: {data.get('error')}")
        else:
            print(f"   ❌ HTTP Error: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

def test_suppression_stats():
    """Test getting suppression statistics"""
    print("\n4. Fetching suppression statistics...")
    try:
        response = requests.get('http://localhost:5000/api/alerts/false-positive/stats')
        if response.status_code == 200:
            data = response.json()
            if data['success']:
                stats = data['stats']
                print(f"   Active patterns: {stats.get('active_patterns', 0)}")
                print(f"   Expired patterns: {stats.get('expired_patterns', 0)}")
                print(f"   Action counts: {stats.get('action_counts', {})}")
            else:
                print(f"   ❌ Failed: {data.get('error')}")
        else:
            print(f"   ❌ HTTP Error: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

if __name__ == "__main__":
    print("Testing False Positive Functionality")
    print("=" * 50)
    
    test_false_positive_marking()
    test_false_positive_patterns()
    test_suppression_stats()
    
    print("\n" + "=" * 50)
    print("Test completed!")