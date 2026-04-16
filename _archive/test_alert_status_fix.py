#!/usr/bin/env python3
"""
Test Alert Status Tracking Fix
Verify that alerts are marked as read when promoted to incidents or marked as false positives
"""
import requests
import json

def test_alert_status_tracking():
    """Test the alert status tracking (TheHive-like workflow)"""
    
    print("🔧 Testing Alert Status Tracking")
    print("=" * 50)
    
    # 1. Check initial alert count
    print("\n1. Checking initial alert count...")
    try:
        response = requests.get('http://localhost:5000/api/alerts/unread-count')
        if response.status_code == 200:
            data = response.json()
            initial_count = data.get('unread_count', 0)
            print(f"   📊 Initial unread alert count: {initial_count}")
        else:
            print(f"   ❌ Error getting unread count: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 2. Get available alerts
    print("\n2. Getting available alerts...")
    try:
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=5')
        if response.status_code == 200:
            data = response.json()
            alerts = data.get('alerts', [])
            print(f"   🚨 Found {len(alerts)} alerts in triage queue")
            
            if len(alerts) >= 2:
                # Test 1: Promote first alert to incident
                alert1 = alerts[0]
                alert1_id = alert1['alert_id']
                print(f"\n3. Testing incident promotion with alert: {alert1_id}")
                
                promote_data = {
                    'title': 'Test Incident for Alert Status',
                    'description': 'Testing alert read status after promotion',
                    'analyst': 'test_analyst'
                }
                
                promote_response = requests.post(
                    f'http://localhost:5000/api/alerts/{alert1_id}/promote',
                    json=promote_data
                )
                
                if promote_response.status_code == 200:
                    result = promote_response.json()
                    print(f"   ✅ Alert promoted to incident: {result.get('incident_id')}")
                else:
                    print(f"   ❌ Promotion failed: {promote_response.status_code}")
                
                # Test 2: Mark second alert as false positive
                if len(alerts) > 1:
                    alert2 = alerts[1]
                    alert2_id = alert2['alert_id']
                    print(f"\n4. Testing false positive marking with alert: {alert2_id}")
                    
                    fp_data = {
                        'analyst': 'test_analyst',
                        'reason': 'Testing false positive workflow',
                        'learn_pattern': True
                    }
                    
                    fp_response = requests.post(
                        f'http://localhost:5000/api/alerts/{alert2_id}/false-positive',
                        json=fp_data
                    )
                    
                    if fp_response.status_code == 200:
                        result = fp_response.json()
                        print(f"   ✅ Alert marked as false positive")
                        if result.get('pattern_learned'):
                            print(f"   🧠 Pattern learned: {result.get('pattern_id')}")
                    else:
                        print(f"   ❌ False positive marking failed: {fp_response.status_code}")
                
                # 5. Check alert count after processing
                print(f"\n5. Checking alert count after processing...")
                response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=10')
                if response.status_code == 200:
                    data = response.json()
                    new_alerts = data.get('alerts', [])
                    print(f"   📊 Alerts in triage queue after processing: {len(new_alerts)}")
                    
                    # Check if processed alerts are still in the queue
                    processed_alerts_still_visible = []
                    for alert in new_alerts:
                        if alert['alert_id'] in [alert1_id, alert2_id]:
                            processed_alerts_still_visible.append(alert['alert_id'])
                    
                    if processed_alerts_still_visible:
                        print(f"   ⚠️  Processed alerts still visible: {processed_alerts_still_visible}")
                        print("   📋 This indicates alert status tracking may need improvement")
                    else:
                        print(f"   ✅ SUCCESS: Processed alerts removed from triage queue")
                        print("   📋 Alert status tracking working correctly (TheHive-like workflow)")
                
                # 6. Check unread count
                print(f"\n6. Checking final unread count...")
                response = requests.get('http://localhost:5000/api/alerts/unread-count')
                if response.status_code == 200:
                    data = response.json()
                    final_count = data.get('unread_count', 0)
                    print(f"   📊 Final unread alert count: {final_count}")
                    
                    if final_count < initial_count:
                        print(f"   ✅ SUCCESS: Unread count decreased by {initial_count - final_count}")
                    else:
                        print(f"   ⚠️  Unread count did not decrease as expected")
                
            else:
                print("   ⚠️  Not enough alerts for comprehensive testing")
                
        else:
            print(f"   ❌ Error getting alerts: {response.status_code}")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n" + "=" * 50)
    print("🎯 Alert Status Tracking Test Complete")

if __name__ == "__main__":
    test_alert_status_tracking()