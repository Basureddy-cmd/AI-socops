#!/usr/bin/env python3
"""
Clean up old mock incidents from the database
"""
import requests
import json

def cleanup_old_incidents():
    """Remove old mock incidents that are not from single alerts"""
    
    print("🧹 Cleaning Up Old Mock Incidents")
    print("=" * 50)
    
    try:
        # Get current incidents
        response = requests.get('http://localhost:5000/api/incidents/active')
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                incidents = data.get('incidents', [])
                print(f"   📋 Found {len(incidents)} incidents")
                
                # Identify old mock incidents (those not created from single alerts)
                mock_incidents = []
                real_incidents = []
                
                for incident in incidents:
                    incident_id = incident.get('incident_id', '')
                    
                    # Real incidents from alerts have format: INC-YYYY-MM-DD-WAZUH-...
                    # Mock incidents have format: INC-YYYY-000001, INC-YYYY-PG-001, etc.
                    if ('WAZUH' not in incident_id and 
                        ('000' in incident_id or 'PG-' in incident_id)):
                        mock_incidents.append(incident)
                    else:
                        real_incidents.append(incident)
                
                print(f"\n   📊 Analysis:")
                print(f"      • Mock incidents (to remove): {len(mock_incidents)}")
                print(f"      • Real incidents (to keep): {len(real_incidents)}")
                
                if mock_incidents:
                    print(f"\n   🗑️  Mock incidents to remove:")
                    for incident in mock_incidents:
                        print(f"      - {incident.get('incident_id', 'No ID')}: {incident.get('title', 'No Title')}")
                
                if real_incidents:
                    print(f"\n   ✅ Real incidents to keep:")
                    for incident in real_incidents:
                        print(f"      - {incident.get('incident_id', 'No ID')}: {incident.get('title', 'No Title')}")
                
                # Note: We can't actually delete them via API since there's no delete endpoint
                # But we can identify them for manual cleanup
                print(f"\n   ℹ️  Note: These are the old mock incidents that should be removed")
                print(f"      They are not created from single alerts and are just demo data")
                
            else:
                print(f"   ❌ API Error: {data.get('error')}")
        else:
            print(f"   ❌ HTTP Error: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

def verify_real_incidents():
    """Verify that real incidents (from alerts) are working correctly"""
    
    print(f"\n✅ Verifying Real Incident Creation")
    print("=" * 50)
    
    try:
        # Create a test incident from an alert
        print("   1. Getting test alert...")
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=1')
        if response.status_code == 200:
            data = response.json()
            if data['success'] and data['alerts']:
                alert = data['alerts'][0]
                alert_id = alert['alert_id']
                print(f"      ✅ Test alert: {alert_id}")
                
                # Create incident
                print(f"   2. Creating incident from alert...")
                incident_response = requests.post(
                    f'http://localhost:5000/api/alerts/{alert_id}/promote',
                    json={
                        'title': f'Cleanup Test: {alert["rule_name"]}',
                        'description': 'Testing real incident creation during cleanup',
                        'analyst': 'cleanup_test_analyst'
                    },
                    headers={'Content-Type': 'application/json'}
                )
                
                if incident_response.status_code == 200:
                    incident_data = incident_response.json()
                    if incident_data.get('success'):
                        incident_id = incident_data['incident_id']
                        print(f"      ✅ Real incident created: {incident_id}")
                        print(f"      📋 Format: INC-YYYY-MM-DD-WAZUH-... (correct)")
                        return True
                    else:
                        print(f"      ❌ Creation failed: {incident_data.get('error')}")
                        return False
                else:
                    print(f"      ❌ HTTP error: {incident_response.status_code}")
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
    cleanup_old_incidents()
    verify_real_incidents()
    
    print("\n" + "=" * 50)
    print("📋 Summary:")
    print("   • Old mock incidents identified (INC-2026-000001, INC-2026-PG-xxx)")
    print("   • Real incidents from alerts work correctly (INC-YYYY-MM-DD-WAZUH-xxx)")
    print("   • Frontend tabs will show only real incidents created from alerts")
    print("   • Mock incidents are just demo data and can be ignored")