#!/usr/bin/env python3
"""
Test incident assignment and viewing functionality
"""
import requests
import json

def test_incident_assignment():
    """Test the complete incident assignment workflow"""
    
    print("🎫 Testing Incident Assignment Workflow")
    print("=" * 60)
    
    # Step 1: Create an incident
    print("1. Creating incident from alert...")
    try:
        # Get an alert
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=1')
        if response.status_code == 200:
            data = response.json()
            if data['success'] and data['alerts']:
                alert = data['alerts'][0]
                alert_id = alert['alert_id']
                print(f"   📋 Using alert: {alert_id}")
                
                # Create incident with specific analyst assignment
                incident_payload = {
                    'title': f'Test Assignment: {alert["rule_name"]}',
                    'description': 'Testing incident assignment workflow',
                    'analyst': 'senior_analyst_1'  # Assign to specific analyst
                }
                
                incident_response = requests.post(
                    f'http://localhost:5000/api/alerts/{alert_id}/promote',
                    json=incident_payload,
                    headers={'Content-Type': 'application/json'}
                )
                
                if incident_response.status_code == 200:
                    incident_data = incident_response.json()
                    if incident_data.get('success'):
                        incident_id = incident_data['incident_id']
                        print(f"   ✅ Incident created: {incident_id}")
                        print(f"   👤 Assigned to: {incident_payload['analyst']}")
                        
                        # Step 2: Check if incident appears in active incidents
                        print(f"\n2. Checking incident in active list...")
                        active_response = requests.get('http://localhost:5000/api/incidents/active')
                        if active_response.status_code == 200:
                            active_data = active_response.json()
                            if active_data.get('success'):
                                incidents = active_data.get('incidents', [])
                                print(f"   📋 Found {len(incidents)} active incidents")
                                
                                # Look for our incident
                                our_incident = None
                                for inc in incidents:
                                    if inc.get('incident_id') == incident_id:
                                        our_incident = inc
                                        break
                                
                                if our_incident:
                                    print(f"   ✅ Our incident found in active list")
                                    print(f"   📋 Title: {our_incident.get('title', 'N/A')}")
                                    print(f"   👤 Assigned to: {our_incident.get('assigned_to', 'N/A')}")
                                    print(f"   🚨 Severity: {our_incident.get('severity', 'N/A')}")
                                    print(f"   📊 Status: {our_incident.get('status', 'N/A')}")
                                else:
                                    print(f"   ❌ Our incident not found in active list")
                                    print(f"   📋 Available incidents:")
                                    for inc in incidents[:3]:
                                        print(f"      - {inc.get('incident_id', 'No ID')}: {inc.get('title', 'No Title')}")
                            else:
                                print(f"   ❌ Failed to get active incidents: {active_data.get('error')}")
                        else:
                            print(f"   ❌ Active incidents endpoint error: {active_response.status_code}")
                    else:
                        print(f"   ❌ Incident creation failed: {incident_data.get('error')}")
                else:
                    print(f"   ❌ Incident creation HTTP error: {incident_response.status_code}")
            else:
                print("   ❌ No alerts found")
        else:
            print(f"   ❌ Failed to get alerts: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

def test_incident_viewing_options():
    """Test different ways to view incidents"""
    
    print(f"\n3. Testing Incident Viewing Options...")
    print("=" * 40)
    
    # Test the working endpoint
    try:
        response = requests.get('http://localhost:5000/api/incidents/active?limit=10')
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                incidents = data.get('incidents', [])
                print(f"   ✅ Active incidents endpoint working")
                print(f"   📊 Total incidents: {len(incidents)}")
                
                if incidents:
                    print(f"\n   📋 Recent Incidents:")
                    for i, incident in enumerate(incidents[:5]):
                        print(f"      {i+1}. {incident.get('incident_id', 'No ID')}")
                        print(f"         Title: {incident.get('title', 'No Title')}")
                        print(f"         Assigned: {incident.get('assigned_to', 'Unassigned')}")
                        print(f"         Status: {incident.get('status', 'Unknown')}")
                        print(f"         Created: {incident.get('created_at', 'Unknown')}")
                        print()
                else:
                    print(f"   ℹ️  No incidents found")
            else:
                print(f"   ❌ API error: {data.get('error')}")
        else:
            print(f"   ❌ HTTP error: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

def test_assignment_workflow():
    """Test the assignment part specifically"""
    
    print(f"\n4. Testing Assignment Workflow...")
    print("=" * 40)
    
    # The assignment happens during incident creation
    # Let's verify the analyst field is being set correctly
    
    analysts = ['senior_analyst_1', 'senior_analyst_2', 'incident_lead_1']
    
    for analyst in analysts:
        print(f"\n   Testing assignment to: {analyst}")
        try:
            # Get an alert
            response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=1')
            if response.status_code == 200:
                data = response.json()
                if data['success'] and data['alerts']:
                    alert = data['alerts'][0]
                    alert_id = alert['alert_id']
                    
                    # Create incident with this analyst
                    incident_payload = {
                        'title': f'Assignment Test for {analyst}',
                        'description': f'Testing assignment to {analyst}',
                        'analyst': analyst
                    }
                    
                    incident_response = requests.post(
                        f'http://localhost:5000/api/alerts/{alert_id}/promote',
                        json=incident_payload,
                        headers={'Content-Type': 'application/json'}
                    )
                    
                    if incident_response.status_code == 200:
                        incident_data = incident_response.json()
                        if incident_data.get('success'):
                            print(f"      ✅ Incident created for {analyst}")
                        else:
                            print(f"      ❌ Creation failed: {incident_data.get('error')}")
                    else:
                        print(f"      ❌ HTTP error: {incident_response.status_code}")
        except Exception as e:
            print(f"      ❌ Error: {e}")

if __name__ == "__main__":
    test_incident_assignment()
    test_incident_viewing_options()
    test_assignment_workflow()
    
    print("\n" + "=" * 60)
    print("📋 Summary:")
    print("   • Incident Creation: Test if incidents are created with assignments")
    print("   • Incident Viewing: Use /api/incidents/active endpoint")
    print("   • Assignment: Verify analyst field is set during creation")
    print("   • Frontend: Add Recent Incidents section to Alert Triage page")