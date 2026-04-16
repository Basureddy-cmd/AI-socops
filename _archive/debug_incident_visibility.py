#!/usr/bin/env python3
"""
Debug Incident Visibility Issue
Check why created incidents don't appear in the Incidents tab
"""
import requests
import json

def debug_incident_visibility():
    """Debug the incident creation and retrieval process"""
    
    print("🔍 Debugging Incident Visibility Issue")
    print("=" * 50)
    
    # 1. Check current incidents
    print("\n1. Checking current incidents in Incidents tab...")
    try:
        response = requests.get('http://localhost:5000/api/incidents/active?limit=10')
        if response.status_code == 200:
            data = response.json()
            incidents = data.get('incidents', [])
            print(f"   📋 Found {len(incidents)} incidents")
            for inc in incidents:
                print(f"   🎯 {inc.get('incident_id', 'N/A')} - {inc.get('title', 'N/A')}")
                print(f"      Status: {inc.get('status', 'N/A')} | Created: {inc.get('created_at', 'N/A')}")
        else:
            print(f"   ❌ Error: {response.status_code}")
            print(f"   📄 Response: {response.text[:200]}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 2. Create a test incident
    print("\n2. Creating a test incident...")
    try:
        # Get an alert first
        alert_response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=1')
        if alert_response.status_code == 200:
            alert_data = alert_response.json()
            alerts = alert_data.get('alerts', [])
            if alerts:
                alert = alerts[0]
                alert_id = alert['alert_id']
                print(f"   🚨 Using alert: {alert_id}")
                
                # Promote to incident
                promote_data = {
                    'title': 'Test Incident for Debugging',
                    'description': 'Testing incident visibility in Incidents tab',
                    'analyst': 'debug_analyst'
                }
                
                promote_response = requests.post(
                    f'http://localhost:5000/api/alerts/{alert_id}/promote',
                    json=promote_data
                )
                
                if promote_response.status_code == 200:
                    result = promote_response.json()
                    incident_id = result.get('incident_id')
                    print(f"   ✅ Incident created: {incident_id}")
                    
                    # 3. Try to get the specific incident
                    print(f"\n3. Trying to get specific incident {incident_id}...")
                    try:
                        inc_response = requests.get(f'http://localhost:5000/api/incidents/{incident_id}')
                        if inc_response.status_code == 200:
                            inc_data = inc_response.json()
                            print(f"   ✅ Incident found via direct API call")
                            print(f"   📋 Title: {inc_data.get('incident', {}).get('title', 'N/A')}")
                            print(f"   📋 Status: {inc_data.get('incident', {}).get('status', 'N/A')}")
                        else:
                            print(f"   ❌ Incident not found via direct API: {inc_response.status_code}")
                            print(f"   📄 Response: {inc_response.text[:200]}")
                    except Exception as e:
                        print(f"   ❌ Error getting specific incident: {e}")
                    
                else:
                    print(f"   ❌ Failed to create incident: {promote_response.status_code}")
                    print(f"   📄 Response: {promote_response.text[:200]}")
            else:
                print("   ⚠️  No alerts available for testing")
        else:
            print(f"   ❌ Failed to get alerts: {alert_response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 4. Check incidents again
    print("\n4. Checking incidents after creation...")
    try:
        response = requests.get('http://localhost:5000/api/incidents/active?limit=10')
        if response.status_code == 200:
            data = response.json()
            incidents = data.get('incidents', [])
            print(f"   📋 Found {len(incidents)} incidents")
            if incidents:
                for inc in incidents:
                    print(f"   🎯 {inc.get('incident_id', 'N/A')} - {inc.get('title', 'N/A')}")
                    print(f"      Status: {inc.get('status', 'N/A')} | Created: {inc.get('created_at', 'N/A')}")
            else:
                print("   ⚠️  No incidents found - this is the problem!")
        else:
            print(f"   ❌ Error: {response.status_code}")
            print(f"   📄 Response: {response.text[:200]}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 5. Check PostgreSQL directly
    print("\n5. Checking PostgreSQL database directly...")
    try:
        import psycopg2
        conn = psycopg2.connect(
            host="localhost",
            database="soc_platform_enhanced",
            user="soc_analyst",
            password="soc_secure_2026"
        )
        cursor = conn.cursor()
        
        # Check incidents_pg table
        cursor.execute("SELECT incident_id, title, status, created_at FROM incidents_pg ORDER BY created_at DESC LIMIT 5")
        rows = cursor.fetchall()
        
        print(f"   📊 Found {len(rows)} incidents in PostgreSQL:")
        for row in rows:
            print(f"   🎯 {row[0]} - {row[1]}")
            print(f"      Status: {row[2]} | Created: {row[3]}")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"   ❌ PostgreSQL error: {e}")
    
    print("\n" + "=" * 50)
    print("🎯 Diagnosis Complete")
    print("\nPossible Issues:")
    print("   1. Incident creation not saving to database")
    print("   2. Incident retrieval filtering out new incidents")
    print("   3. Frontend not refreshing incident list")
    print("   4. Database connection issues")

if __name__ == "__main__":
    debug_incident_visibility()