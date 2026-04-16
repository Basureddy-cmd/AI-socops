#!/usr/bin/env python3
"""
Test Incident Creation Fix
Verify that incidents created from alerts now appear in the Incidents tab
"""
import requests
import json

def test_incident_creation_fix():
    """Test the incident creation and visibility fix"""
    
    print("🔧 Testing Incident Creation Fix")
    print("=" * 50)
    
    # 1. Check current incidents count
    print("\n1. Checking current incidents...")
    try:
        response = requests.get('http://localhost:5000/api/incidents/active?limit=10')
        if response.status_code == 200:
            data = response.json()
            initial_count = len(data.get('incidents', []))
            print(f"   📋 Initial incident count: {initial_count}")
        else:
            print(f"   ❌ Error getting incidents: {response.status_code}")
            return
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return
    
    # 2. Check alerts
    print("\n2. Checking available alerts...")
    try:
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=5')
        if response.status_code == 200:
            data = response.json()
            alerts = data.get('alerts', [])
            print(f"   🚨 Found {len(alerts)} alerts")
            
            if alerts:
                # Use the first alert for testing
                test_alert = alerts[0]
                alert_id = test_alert['alert_id']
                print(f"   🎯 Using alert: {alert_id}")
                print(f"   📋 Rule: {test_alert.get('rule_name', 'Unknown')}")
                print(f"   📋 Severity: {test_alert.get('severity', 'Unknown')}")
                
                # 3. Promote alert to incident
                print(f"\n3. Promoting alert {alert_id} to incident...")
                promote_data = {
                    'title': 'Test Incident - Visibility Fix Verification',
                    'description': 'Testing that incidents appear in Incidents tab after creation',
                    'analyst': 'test_analyst'
                }
                
                promote_response = requests.post(
                    f'http://localhost:5000/api/alerts/{alert_id}/promote',
                    json=promote_data
                )
                
                if promote_response.status_code == 200:
                    result = promote_response.json()
                    incident_id = result.get('incident_id')
                    print(f"   ✅ Incident created: {incident_id}")
                    
                    # 4. Verify incident appears in incidents list
                    print(f"\n4. Verifying incident appears in Incidents tab...")
                    response = requests.get('http://localhost:5000/api/incidents/active?limit=10')
                    if response.status_code == 200:
                        data = response.json()
                        new_count = len(data.get('incidents', []))
                        incidents = data.get('incidents', [])
                        
                        print(f"   📋 New incident count: {new_count}")
                        
                        # Check if our incident is in the list
                        found_incident = None
                        for inc in incidents:
                            if inc.get('incident_id') == incident_id:
                                found_incident = inc
                                break
                        
                        if found_incident:
                            print(f"   ✅ SUCCESS: Incident {incident_id} found in Incidents tab!")
                            print(f"   📋 Title: {found_incident.get('title')}")
                            print(f"   📋 Status: {found_incident.get('status')}")
                            print(f"   📋 Severity: {found_incident.get('severity')}")
                            print(f"   📋 Created: {found_incident.get('created_at')}")
                        else:
                            print(f"   ❌ FAILURE: Incident {incident_id} NOT found in Incidents tab")
                            print("   📋 Available incidents:")
                            for inc in incidents[:3]:  # Show first 3
                                print(f"      - {inc.get('incident_id')} - {inc.get('title')}")
                    else:
                        print(f"   ❌ Error getting incidents after creation: {response.status_code}")
                        
                    # 5. Test direct incident retrieval
                    print(f"\n5. Testing direct incident retrieval...")
                    direct_response = requests.get(f'http://localhost:5000/api/incidents/{incident_id}')
                    if direct_response.status_code == 200:
                        inc_data = direct_response.json()
                        print(f"   ✅ Direct retrieval successful")
                        print(f"   📋 Title: {inc_data.get('incident', {}).get('title')}")
                    else:
                        print(f"   ❌ Direct retrieval failed: {direct_response.status_code}")
                        
                else:
                    print(f"   ❌ Failed to promote alert: {promote_response.status_code}")
                    print(f"   📄 Response: {promote_response.text[:200]}")
            else:
                print("   ⚠️  No alerts available - testing with mock data")
                # Create a mock test by directly calling the incident creation
                print("\n   Creating mock incident for testing...")
                
        else:
            print(f"   ❌ Error getting alerts: {response.status_code}")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n" + "=" * 50)
    print("🎯 Test Complete")

if __name__ == "__main__":
    test_incident_creation_fix()