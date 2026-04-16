#!/usr/bin/env python3
"""
Test specific endpoints that the frontend needs
"""
import requests
import json

BASE_URL = "http://localhost:5000"

def test_endpoint(endpoint, description):
    """Test a single endpoint and show results"""
    try:
        response = requests.get(f"{BASE_URL}{endpoint}", timeout=5)
        print(f"\n{description}")
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            if 'incidents' in data:
                print(f"Found {len(data['incidents'])} incidents")
                if data['incidents']:
                    incident = data['incidents'][0]
                    print(f"First incident: {incident['incident_id']} - {incident['title']}")
            elif 'incident' in data:
                incident = data['incident']
                print(f"Incident: {incident['incident_id']} - {incident['title']}")
                print(f"Status: {incident['status']}, Severity: {incident['severity']}")
                print(f"Alert Count: {incident['alert_count']}")
            elif 'alerts' in data:
                print(f"Found {len(data['alerts'])} alerts")
            else:
                print("Response:", json.dumps(data, indent=2)[:200] + "...")
        else:
            print(f"Error: {response.text[:200]}")
            
    except Exception as e:
        print(f"Error: {e}")

def main():
    """Test the key endpoints"""
    print("🧪 Testing Key Frontend Endpoints...")
    
    test_endpoint("/api/incidents/active", "1. Active Incidents")
    test_endpoint("/api/incidents/INC-2026-000001", "2. Specific Incident")
    test_endpoint("/api/alerts/incident/INC-2026-000001", "3. Incident Alerts")
    test_endpoint("/api/threat-intelligence/45.142.214.123", "4. Threat Intelligence")
    test_endpoint("/api/incidents/INC-2026-000001/attack-timeline", "5. Attack Timeline")
    
    print("\n✅ Testing complete!")

if __name__ == "__main__":
    main()