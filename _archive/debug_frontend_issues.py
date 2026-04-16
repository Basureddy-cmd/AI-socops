#!/usr/bin/env python3
"""
Debug frontend issues with false positive and incident assignment
"""
import requests
import json

def test_false_positive_issue():
    """Test false positive functionality step by step"""
    
    print("🔍 Debugging False Positive Button Issue")
    print("=" * 50)
    
    # Get an alert to test with
    print("1. Getting test alert...")
    try:
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=1')
        if response.status_code == 200:
            data = response.json()
            if data['success'] and data['alerts']:
                alert = data['alerts'][0]
                alert_id = alert['alert_id']
                print(f"   ✅ Test alert: {alert_id}")
                
                # Test false positive endpoint directly
                print(f"\n2. Testing false positive endpoint...")
                fp_payload = {
                    'analyst': 'debug_user',
                    'reason': 'Testing false positive functionality',
                    'learn_pattern': True
                }
                
                print(f"   📤 Payload: {json.dumps(fp_payload, indent=2)}")
                
                fp_response = requests.post(
                    f'http://localhost:5000/api/alerts/{alert_id}/false-positive',
                    json=fp_payload,
                    headers={'Content-Type': 'application/json'}
                )
                
                print(f"   📥 Response Status: {fp_response.status_code}")
                print(f"   📥 Response Headers: {dict(fp_response.headers)}")
                print(f"   📥 Response Body: {fp_response.text}")
                
                if fp_response.status_code == 200:
                    try:
                        fp_data = fp_response.json()
                        print(f"   ✅ JSON Response: {json.dumps(fp_data, indent=2)}")
                    except:
                        print(f"   ❌ Invalid JSON response")
                else:
                    print(f"   ❌ HTTP Error: {fp_response.status_code}")
                    
            else:
                print("   ❌ No alerts found")
        else:
            print(f"   ❌ Failed to get alerts: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

def test_incident_creation():
    """Test incident creation and assignment"""
    
    print(f"\n🎫 Testing Incident Creation")
    print("=" * 50)
    
    try:
        # Get an alert
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=1')
        if response.status_code == 200:
            data = response.json()
            if data['success'] and data['alerts']:
                alert = data['alerts'][0]
                alert_id = alert['alert_id']
                print(f"   📋 Test alert: {alert_id}")
                
                # Test incident creation
                print(f"\n   Creating incident...")
                incident_payload = {
                    'title': f'Debug Test Incident from {alert["rule_name"]}',
                    'description': 'Testing incident creation and assignment',
                    'analyst': 'debug_analyst'
                }
                
                print(f"   📤 Payload: {json.dumps(incident_payload, indent=2)}")
                
                incident_response = requests.post(
                    f'http://localhost:5000/api/alerts/{alert_id}/promote',
                    json=incident_payload,
                    headers={'Content-Type': 'application/json'}
                )
                
                print(f"   📥 Response Status: {incident_response.status_code}")
                print(f"   📥 Response Body: {incident_response.text}")
                
                if incident_response.status_code == 200:
                    try:
                        incident_data = incident_response.json()
                        print(f"   ✅ Incident Created: {json.dumps(incident_data, indent=2)}")
                        
                        incident_id = incident_data.get('incident_id')
                        if incident_id:
                            print(f"\n   🔍 Checking if incident exists...")
                            # Try to get incident details
                            check_response = requests.get(f'http://localhost:5000/api/incidents/{incident_id}')
                            print(f"   📥 Incident Check Status: {check_response.status_code}")
                            if check_response.status_code == 200:
                                print(f"   ✅ Incident exists and accessible")
                            else:
                                print(f"   ❌ Incident not accessible: {check_response.text}")
                        
                    except Exception as e:
                        print(f"   ❌ JSON parsing error: {e}")
                else:
                    print(f"   ❌ Incident creation failed")
            else:
                print("   ❌ No alerts found")
        else:
            print(f"   ❌ Failed to get alerts: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

def test_incident_listing():
    """Test where incidents can be viewed"""
    
    print(f"\n📋 Testing Incident Listing Options")
    print("=" * 50)
    
    # Test different endpoints where incidents might be listed
    endpoints_to_test = [
        '/api/incidents',
        '/api/incidents/active', 
        '/api/incidents/overview',
        '/api/dashboard/incidents'
    ]
    
    for endpoint in endpoints_to_test:
        print(f"\n   Testing {endpoint}...")
        try:
            response = requests.get(f'http://localhost:5000{endpoint}')
            print(f"   📥 Status: {response.status_code}")
            if response.status_code == 200:
                try:
                    data = response.json()
                    if isinstance(data, dict) and 'incidents' in data:
                        incident_count = len(data['incidents'])
                        print(f"   ✅ Found {incident_count} incidents")
                        if incident_count > 0:
                            print(f"   📋 Sample incident: {data['incidents'][0].get('incident_id', 'No ID')}")
                    else:
                        print(f"   📄 Response: {response.text[:100]}...")
                except:
                    print(f"   📄 Non-JSON response: {response.text[:100]}...")
            else:
                print(f"   ❌ Error: {response.text[:100]}...")
        except Exception as e:
            print(f"   ❌ Request failed: {e}")

if __name__ == "__main__":
    test_false_positive_issue()
    test_incident_creation()
    test_incident_listing()
    
    print("\n" + "=" * 50)
    print("🔧 Debug Summary:")
    print("   • False Positive: Check response format and error handling")
    print("   • Incident Creation: Verify backend processing and storage")
    print("   • Incident Listing: Find working endpoint for viewing incidents")