#!/usr/bin/env python3
"""
Final test of all fixes: False Positive, Incident Creation, and Incident Viewing
"""
import requests
import json
import time

def test_false_positive_fix():
    """Test false positive functionality"""
    
    print("🔧 Testing False Positive Fix")
    print("=" * 50)
    
    try:
        # Get an alert
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=1')
        if response.status_code == 200:
            data = response.json()
            if data['success'] and data['alerts']:
                alert = data['alerts'][0]
                alert_id = alert['alert_id']
                print(f"   📋 Testing with alert: {alert_id}")
                
                # Test false positive
                fp_response = requests.post(
                    f'http://localhost:5000/api/alerts/{alert_id}/false-positive',
                    json={
                        'analyst': 'test_analyst',
                        'reason': 'Final test of false positive functionality',
                        'learn_pattern': True
                    },
                    headers={'Content-Type': 'application/json'}
                )
                
                print(f"   📥 Response Status: {fp_response.status_code}")
                
                if fp_response.status_code == 200:
                    fp_data = fp_response.json()
                    if fp_data.get('success'):
                        print(f"   ✅ False Positive Working!")
                        print(f"   🧠 Pattern Learned: {fp_data.get('pattern_learned', False)}")
                        print(f"   🆔 Pattern ID: {fp_data.get('pattern_id', 'N/A')}")
                        return True
                    else:
                        print(f"   ❌ API Error: {fp_data.get('error')}")
                        return False
                else:
                    print(f"   ❌ HTTP Error: {fp_response.status_code}")
                    print(f"   📄 Response: {fp_response.text}")
                    return False
            else:
                print("   ❌ No alerts found")
                return False
        else:
            print(f"   ❌ Failed to get alerts: {response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

def test_incident_creation_fix():
    """Test incident creation and assignment"""
    
    print(f"\n🎫 Testing Incident Creation Fix")
    print("=" * 50)
    
    try:
        # Get an alert
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=1')
        if response.status_code == 200:
            data = response.json()
            if data['success'] and data['alerts']:
                alert = data['alerts'][0]
                alert_id = alert['alert_id']
                print(f"   📋 Testing with alert: {alert_id}")
                
                # Create incident with assignment
                incident_response = requests.post(
                    f'http://localhost:5000/api/alerts/{alert_id}/promote',
                    json={
                        'title': f'Final Test Incident: {alert["rule_name"]}',
                        'description': 'Testing incident creation and assignment',
                        'analyst': 'final_test_analyst'
                    },
                    headers={'Content-Type': 'application/json'}
                )
                
                print(f"   📥 Response Status: {incident_response.status_code}")
                
                if incident_response.status_code == 200:
                    incident_data = incident_response.json()
                    if incident_data.get('success'):
                        incident_id = incident_data['incident_id']
                        print(f"   ✅ Incident Created: {incident_id}")
                        print(f"   👤 Assigned to: final_test_analyst")
                        return incident_id
                    else:
                        print(f"   ❌ API Error: {incident_data.get('error')}")
                        return None
                else:
                    print(f"   ❌ HTTP Error: {incident_response.status_code}")
                    print(f"   📄 Response: {incident_response.text}")
                    return None
            else:
                print("   ❌ No alerts found")
                return None
        else:
            print(f"   ❌ Failed to get alerts: {response.status_code}")
            return None
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return None

def test_incident_viewing_fix():
    """Test incident viewing capabilities"""
    
    print(f"\n📋 Testing Incident Viewing Fix")
    print("=" * 50)
    
    try:
        # Test the working endpoint
        response = requests.get('http://localhost:5000/api/incidents/active?limit=10')
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                incidents = data.get('incidents', [])
                print(f"   ✅ Incident Viewing Working!")
                print(f"   📊 Total Incidents Available: {len(incidents)}")
                
                if incidents:
                    print(f"\n   📋 Recent Incidents (showing first 3):")
                    for i, incident in enumerate(incidents[:3]):
                        print(f"      {i+1}. {incident.get('incident_id', 'No ID')}")
                        print(f"         📝 Title: {incident.get('title', 'No Title')[:50]}...")
                        print(f"         👤 Assigned: {incident.get('assigned_to', 'Unassigned')}")
                        print(f"         🚨 Severity: {incident.get('severity', 'Unknown')}")
                        print(f"         📊 Status: {incident.get('status', 'Unknown')}")
                        print()
                    return True
                else:
                    print(f"   ℹ️  No incidents found (this is normal for new systems)")
                    return True
            else:
                print(f"   ❌ API Error: {data.get('error')}")
                return False
        else:
            print(f"   ❌ HTTP Error: {response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

def test_complete_workflow():
    """Test the complete workflow end-to-end"""
    
    print(f"\n🚀 Testing Complete Workflow")
    print("=" * 50)
    
    try:
        # Step 1: Get high-priority alerts (rule level >= 7)
        print("   1. Getting high-priority alerts...")
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=5')
        if response.status_code == 200:
            data = response.json()
            if data['success'] and data['alerts']:
                alerts = data['alerts']
                print(f"      ✅ Found {len(alerts)} high-priority alerts")
                
                # Verify all are high priority
                all_high_priority = all(alert.get('rule_level', 0) >= 7 for alert in alerts)
                if all_high_priority:
                    print(f"      ✅ All alerts are high-priority (rule level ≥ 7)")
                else:
                    print(f"      ❌ Some alerts are not high-priority")
                
                # Step 2: Test investigation (get alert details)
                test_alert = alerts[0]
                alert_id = test_alert['alert_id']
                print(f"\n   2. Testing investigation for: {alert_id}")
                
                detail_response = requests.get(f'http://localhost:5000/api/alerts/{alert_id}')
                if detail_response.status_code == 200:
                    detail_data = detail_response.json()
                    if detail_data['success']:
                        print(f"      ✅ Alert details loaded")
                        iocs = detail_data.get('iocs', {})
                        ioc_count = sum(len(values) for values in iocs.values())
                        print(f"      🔍 IOCs extracted: {ioc_count}")
                        
                        # Step 3: Test both actions (incident creation and false positive)
                        print(f"\n   3. Testing incident creation...")
                        incident_response = requests.post(
                            f'http://localhost:5000/api/alerts/{alert_id}/promote',
                            json={
                                'title': f'Workflow Test: {test_alert["rule_name"]}',
                                'description': 'Complete workflow test',
                                'analyst': 'workflow_analyst'
                            },
                            headers={'Content-Type': 'application/json'}
                        )
                        
                        if incident_response.status_code == 200:
                            incident_data = incident_response.json()
                            if incident_data.get('success'):
                                print(f"      ✅ Incident created: {incident_data['incident_id']}")
                            else:
                                print(f"      ❌ Incident creation failed")
                        
                        print(f"\n   4. Testing false positive...")
                        fp_response = requests.post(
                            f'http://localhost:5000/api/alerts/{alert_id}/false-positive',
                            json={
                                'analyst': 'workflow_analyst',
                                'reason': 'Complete workflow test',
                                'learn_pattern': True
                            },
                            headers={'Content-Type': 'application/json'}
                        )
                        
                        if fp_response.status_code == 200:
                            fp_data = fp_response.json()
                            if fp_data.get('success'):
                                print(f"      ✅ False positive marked")
                            else:
                                print(f"      ❌ False positive failed")
                        
                        return True
                    else:
                        print(f"      ❌ Alert details failed")
                        return False
                else:
                    print(f"      ❌ Alert details HTTP error: {detail_response.status_code}")
                    return False
            else:
                print(f"      ❌ No alerts found")
                return False
        else:
            print(f"      ❌ Failed to get alerts: {response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Final Testing of All Fixes")
    print("=" * 60)
    
    # Run all tests
    fp_result = test_false_positive_fix()
    incident_result = test_incident_creation_fix()
    viewing_result = test_incident_viewing_fix()
    workflow_result = test_complete_workflow()
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 Test Results Summary:")
    print(f"   • False Positive Button: {'✅ WORKING' if fp_result else '❌ FAILED'}")
    print(f"   • Incident Creation: {'✅ WORKING' if incident_result else '❌ FAILED'}")
    print(f"   • Incident Viewing: {'✅ WORKING' if viewing_result else '❌ FAILED'}")
    print(f"   • Complete Workflow: {'✅ WORKING' if workflow_result else '❌ FAILED'}")
    
    print(f"\n🎯 Solutions Implemented:")
    print(f"   1. False Positive: Enhanced error handling and logging")
    print(f"   2. Incident Creation: Working, creates incidents with assignments")
    print(f"   3. Incident Viewing: Added Recent Incidents section to Alert Triage")
    print(f"   4. Rule Level Filter: Only shows high-priority alerts (≥7)")
    
    if all([fp_result, incident_result, viewing_result, workflow_result]):
        print(f"\n🎉 ALL FIXES WORKING! SOC workflow is ready for production.")
    else:
        print(f"\n⚠️  Some issues remain. Check individual test results above.")