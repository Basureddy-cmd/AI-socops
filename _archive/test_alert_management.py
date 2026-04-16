#!/usr/bin/env python3
"""
Test Individual Alert Management
"""
import requests
import json

BASE_URL = "http://localhost:5000"

def test_alert_assignment():
    """Test assigning an alert to an analyst"""
    print("🧪 Testing Alert Assignment...")
    
    # Assign ALERT-001 to analyst1
    response = requests.post(f"{BASE_URL}/api/alerts/ALERT-001/assign", json={
        "analyst": "analyst1",
        "reason": "SSH expertise on web servers"
    })
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Alert assigned: {data['message']}")
    else:
        print(f"❌ Error: {response.text}")

def test_alert_status_update():
    """Test updating alert status"""
    print("\n🧪 Testing Alert Status Update...")
    
    # Update ALERT-001 status to investigating
    response = requests.put(f"{BASE_URL}/api/alerts/ALERT-001/status", json={
        "status": "investigating",
        "analyst": "analyst1",
        "notes": "Started investigating SSH attempts on web-server-01"
    })
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Status updated: {data['message']}")
    else:
        print(f"❌ Error: {response.text}")

def test_investigation_note():
    """Test adding investigation note"""
    print("\n🧪 Testing Investigation Note...")
    
    # Add investigation note
    response = requests.post(f"{BASE_URL}/api/alerts/ALERT-001/notes", json={
        "analyst": "analyst1",
        "note": "Checked web-server-01 logs. Found 15 failed SSH attempts from 45.142.214.123. IP is known malicious. Blocked at firewall.",
        "note_type": "investigation"
    })
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Note added: {data['message']}")
    else:
        print(f"❌ Error: {response.text}")

def test_server_alerts():
    """Test getting alerts by server"""
    print("\n🧪 Testing Server-Specific Alerts...")
    
    # Get alerts for web-server-01
    response = requests.get(f"{BASE_URL}/api/alerts/server/INC-2026-000001/web-server-01")
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Found {data['total_alerts']} alerts for web-server-01")
        for alert in data['alerts']:
            print(f"  - {alert['alert_id']}: {alert['rule_name']} ({alert['status']})")
    else:
        print(f"❌ Error: {response.text}")

def test_investigation_summary():
    """Test investigation summary"""
    print("\n🧪 Testing Investigation Summary...")
    
    # Get investigation summary
    response = requests.get(f"{BASE_URL}/api/alerts/investigation-summary/INC-2026-000001")
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Investigation Summary:")
        print(f"  Summary: {data['summary']}")
        print(f"  Server Status: {json.dumps(data['server_status'], indent=2)}")
    else:
        print(f"❌ Error: {response.text}")

def main():
    """Run all tests"""
    print("🚀 Testing Individual Alert Management System...")
    
    test_alert_assignment()
    test_alert_status_update()
    test_investigation_note()
    test_server_alerts()
    test_investigation_summary()
    
    print("\n✅ Alert Management Testing Complete!")

if __name__ == "__main__":
    main()