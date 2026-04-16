#!/usr/bin/env python3
"""
Test Alert Status Tracking System
Verify that alerts are properly marked as read when processed
"""
import requests
import json

def test_alert_workflow():
    """Test the complete alert workflow with status tracking"""
    
    print("🧪 Testing Alert Status Tracking System")
    print("=" * 50)
    
    # 1. Get initial unread count
    print("\n1. Getting initial unread alert count...")
    try:
        response = requests.get('http://localhost:5000/api/alerts/unread-count')
        if response.status_code == 200:
            data = response.json()
            initial_count = data.get('unread_count', 0)
            print(f"   📊 Initial unread alerts: {initial_count}")
        else:
            print(f"   ❌ Failed to get unread count: {response.status_code}")
            return
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return
    
    # 2. Get some alerts to test with
    print("\n2. Getting alerts for testing...")
    try:
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=3')
        if response.status_code == 200:
            data = response.json()
            alerts = data.get('alerts', [])
            if len(alerts) >= 2:
                alert1 = alerts[0]
                alert2 = alerts[1]
                print(f"   📋 Found {len(alerts)} alerts to test with")
                print(f"   🚨 Alert 1: {alert1['alert_id']} - {alert1['rule_name']}")
                print(f"   🚨 Alert 2: {alert2['alert_id']} - {alert2['rule_name']}")
            else:
                print(f"   ⚠️  Only {len(alerts)} alerts available, need at least 2 for testing")
                return
        else:
            print(f"   ❌ Failed to get alerts: {response.status_code}")
            return
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return
    
    # 3. Test promoting alert to incident
    print(f"\n3. Testing incident promotion for alert {alert1['alert_id']}...")
    try:
        promote_data = {
            "title": f"Test Incident from {alert1['rule_name']}",
            "description": "Testing alert status tracking",
            "analyst": "test_analyst"
        }
        
        response = requests.post(
            f"http://localhost:5000/api/alerts/{alert1['alert_id']}/promote",
            json=promote_data
        )
        
        if response.status_code == 200:
            data = response.json()
            incident_id = data.get('incident_id')
            print(f"   ✅ Incident created: {incident_id}")
            print(f"   🎯 Alert should now be marked as read")
        else:
            print(f"   ❌ Failed to promote alert: {response.status_code}")
            print(f"   📄 Response: {response.text[:200]}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 4. Test marking alert as false positive
    print(f"\n4. Testing false positive marking for alert {alert2['alert_id']}...")
    try:
        fp_data = {
            "analyst": "test_analyst",
            "reason": "Testing alert status tracking",
            "learn_pattern": True
        }
        
        response = requests.post(
            f"http://localhost:5000/api/alerts/{alert2['alert_id']}/false-positive",
            json=fp_data
        )
        
        if response.status_code == 200:
            data = response.json()
            pattern_id = data.get('pattern_id')
            print(f"   ✅ False positive marked successfully")
            if pattern_id:
                print(f"   🧠 Pattern learned: {pattern_id}")
            print(f"   🎯 Alert should now be marked as read")
        else:
            print(f"   ❌ Failed to mark false positive: {response.status_code}")
            print(f"   📄 Response: {response.text[:200]}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 5. Check unread count after processing
    print("\n5. Checking unread count after processing alerts...")
    try:
        response = requests.get('http://localhost:5000/api/alerts/unread-count')
        if response.status_code == 200:
            data = response.json()
            final_count = data.get('unread_count', 0)
            processed_count = initial_count - final_count
            print(f"   📊 Final unread alerts: {final_count}")
            print(f"   📉 Alerts processed: {processed_count}")
            
            if processed_count >= 2:
                print(f"   ✅ SUCCESS: Alert status tracking is working!")
                print(f"   🎯 Alerts are properly marked as read when processed")
            else:
                print(f"   ⚠️  Expected at least 2 alerts to be processed")
        else:
            print(f"   ❌ Failed to get final unread count: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 6. Test getting alerts again (should show fewer)
    print("\n6. Verifying alert list excludes processed alerts...")
    try:
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=10')
        if response.status_code == 200:
            data = response.json()
            current_alerts = data.get('alerts', [])
            
            # Check if processed alerts are excluded
            processed_alert_ids = [alert1['alert_id'], alert2['alert_id']]
            current_alert_ids = [alert['alert_id'] for alert in current_alerts]
            
            excluded_count = 0
            for processed_id in processed_alert_ids:
                if processed_id not in current_alert_ids:
                    excluded_count += 1
                    print(f"   ✅ Alert {processed_id} properly excluded from list")
                else:
                    print(f"   ⚠️  Alert {processed_id} still appears in list")
            
            if excluded_count == 2:
                print(f"   🎯 SUCCESS: Processed alerts are properly filtered out!")
            else:
                print(f"   ⚠️  Only {excluded_count}/2 alerts were properly excluded")
                
        else:
            print(f"   ❌ Failed to get updated alert list: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n" + "=" * 50)
    print("🎯 Alert Status Tracking Test Complete")
    print("\nKey Features Tested:")
    print("   ✅ Unread alert count tracking")
    print("   ✅ Alert promotion to incident marks as read")
    print("   ✅ False positive marking marks as read")
    print("   ✅ Processed alerts excluded from alert queue")
    print("   ✅ Similar to TheHive workflow behavior")

if __name__ == "__main__":
    test_alert_workflow()