#!/usr/bin/env python3
"""
Test Alert Detail Fix
Verify that alert detail pages handle processed alerts correctly
"""
import requests
import json

def test_alert_detail_fix():
    """Test the alert detail handling for processed alerts"""
    
    print("🔧 Testing Alert Detail Fix")
    print("=" * 50)
    
    # 1. Test with a non-existent alert
    print("\n1. Testing non-existent alert...")
    try:
        response = requests.get('http://localhost:5000/api/alerts/WAZUH-9999-nonexistent')
        print(f"   📊 Status: {response.status_code}")
        if response.status_code == 404:
            data = response.json()
            print(f"   ✅ Correct 404 response: {data.get('message', 'Alert not found')}")
        else:
            print(f"   ⚠️  Unexpected status code: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 2. Test with a processed alert (if any exist)
    print("\n2. Checking for processed alerts...")
    try:
        import os
        tracking_file = "alert_read_status.json"
        
        if os.path.exists(tracking_file):
            with open(tracking_file, 'r') as f:
                data = json.load(f)
            
            if data:
                # Test the first processed alert
                processed_alert_id = list(data.keys())[0]
                processed_info = data[processed_alert_id]
                
                print(f"   🎯 Testing processed alert: {processed_alert_id}")
                print(f"   📋 Action: {processed_info.get('action')}")
                print(f"   📋 Processed by: {processed_info.get('read_by')}")
                
                response = requests.get(f'http://localhost:5000/api/alerts/{processed_alert_id}')
                print(f"   📊 Status: {response.status_code}")
                
                if response.status_code == 410:
                    data = response.json()
                    print(f"   ✅ Correct 410 Gone response for processed alert")
                    print(f"   📋 Message: {data.get('processed_info', {}).get('message', 'N/A')}")
                else:
                    print(f"   ⚠️  Unexpected status for processed alert: {response.status_code}")
            else:
                print("   ⚠️  No processed alerts found in tracking file")
        else:
            print("   ⚠️  No alert tracking file found")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 3. Test with current active alerts
    print("\n3. Testing active alerts...")
    try:
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=3')
        if response.status_code == 200:
            data = response.json()
            alerts = data.get('alerts', [])
            
            if alerts:
                # Test the first active alert
                test_alert = alerts[0]
                alert_id = test_alert['alert_id']
                
                print(f"   🎯 Testing active alert: {alert_id}")
                
                response = requests.get(f'http://localhost:5000/api/alerts/{alert_id}')
                print(f"   📊 Status: {response.status_code}")
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('success'):
                        print(f"   ✅ Active alert retrieved successfully")
                        print(f"   📋 Rule: {data.get('alert', {}).get('rule_name', 'N/A')}")
                        print(f"   📋 Severity: {data.get('alert', {}).get('severity', 'N/A')}")
                    else:
                        print(f"   ⚠️  Alert retrieval failed: {data.get('error')}")
                else:
                    print(f"   ❌ Unexpected status for active alert: {response.status_code}")
            else:
                print("   ⚠️  No active alerts found for testing")
        else:
            print(f"   ❌ Failed to get alerts: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 4. Test alert processing workflow
    print("\n4. Testing alert processing workflow...")
    try:
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=1')
        if response.status_code == 200:
            data = response.json()
            alerts = data.get('alerts', [])
            
            if alerts:
                test_alert = alerts[0]
                alert_id = test_alert['alert_id']
                
                print(f"   🎯 Processing alert: {alert_id}")
                
                # Mark as false positive
                fp_response = requests.post(
                    f'http://localhost:5000/api/alerts/{alert_id}/false-positive',
                    json={
                        'analyst': 'test_analyst',
                        'reason': 'Testing alert detail fix',
                        'learn_pattern': True
                    }
                )
                
                if fp_response.status_code == 200:
                    print(f"   ✅ Alert marked as false positive")
                    
                    # Now try to access the alert details
                    detail_response = requests.get(f'http://localhost:5000/api/alerts/{alert_id}')
                    print(f"   📊 Detail access status: {detail_response.status_code}")
                    
                    if detail_response.status_code == 410:
                        detail_data = detail_response.json()
                        print(f"   ✅ Processed alert correctly returns 410 Gone")
                        print(f"   📋 Processed info available: {bool(detail_data.get('processed_info'))}")
                    else:
                        print(f"   ⚠️  Unexpected status after processing: {detail_response.status_code}")
                else:
                    print(f"   ❌ Failed to mark as false positive: {fp_response.status_code}")
            else:
                print("   ⚠️  No alerts available for processing test")
        else:
            print(f"   ❌ Failed to get alerts for processing test: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n" + "=" * 50)
    print("🎯 Alert Detail Fix Test Complete")
    
    print("\n✅ EXPECTED BEHAVIOR:")
    print("   1. Non-existent alerts return 404 Not Found")
    print("   2. Processed alerts return 410 Gone with processing info")
    print("   3. Active alerts return 200 OK with full details")
    print("   4. Frontend shows appropriate messages for each case")

if __name__ == "__main__":
    test_alert_detail_fix()