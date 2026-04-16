#!/usr/bin/env python3
"""
Test Alert Triage Functionality
"""
import requests
import json

BASE_URL = "http://localhost:5000"

def test_list_alerts():
    """Test listing alerts for triage"""
    print("🧪 Testing Alert List API...")
    
    response = requests.get(f"{BASE_URL}/api/alerts")
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Found {len(data['alerts'])} alerts")
        print(f"Pagination: {data['pagination']}")
        
        # Show first few alerts
        for alert in data['alerts'][:3]:
            print(f"  - {alert['alert_id']}: {alert['rule_name']} ({alert['severity']}) - {alert['status']}")
    else:
        print(f"❌ Error: {response.text}")

def test_alert_filtering():
    """Test alert filtering"""
    print("\n🧪 Testing Alert Filtering...")
    
    # Test status filter
    response = requests.get(f"{BASE_URL}/api/alerts?status=new")
    print(f"New alerts: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Found {len(data['alerts'])} new alerts")
    
    # Test severity filter
    response = requests.get(f"{BASE_URL}/api/alerts?severity=Critical")
    print(f"Critical alerts: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Found {len(data['alerts'])} critical alerts")

def test_promote_alert():
    """Test promoting alert to incident"""
    print("\n🧪 Testing Alert Promotion...")
    
    # Get first alert
    response = requests.get(f"{BASE_URL}/api/alerts")
    if response.status_code == 200:
        alerts = response.json()['alerts']
        if alerts:
            alert_id = alerts[0]['alert_id']
            
            # Promote to incident
            response = requests.post(f"{BASE_URL}/api/alerts/{alert_id}/promote", json={
                "title": "Test Incident from Triage",
                "description": "Created during alert triage testing",
                "analyst": "test_analyst"
            })
            
            print(f"Promotion status: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Alert {alert_id} promoted to incident {data['incident_id']}")
            else:
                print(f"❌ Error: {response.text}")

def test_alert_assignment():
    """Test alert assignment"""
    print("\n🧪 Testing Alert Assignment...")
    
    # Get first alert
    response = requests.get(f"{BASE_URL}/api/alerts")
    if response.status_code == 200:
        alerts = response.json()['alerts']
        if alerts:
            alert_id = alerts[0]['alert_id']
            
            # Assign alert
            response = requests.post(f"{BASE_URL}/api/alerts/{alert_id}/assign", json={
                "analyst": "triage_analyst",
                "reason": "Assigned during triage testing"
            })
            
            print(f"Assignment status: {response.status_code}")
            if response.status_code == 200:
                print(f"✅ Alert {alert_id} assigned to triage_analyst")
            else:
                print(f"❌ Error: {response.text}")

def test_false_positive():
    """Test marking alert as false positive"""
    print("\n🧪 Testing False Positive Marking...")
    
    # Get first alert
    response = requests.get(f"{BASE_URL}/api/alerts")
    if response.status_code == 200:
        alerts = response.json()['alerts']
        if alerts:
            alert_id = alerts[0]['alert_id']
            
            # Mark as false positive
            response = requests.post(f"{BASE_URL}/api/alerts/{alert_id}/false-positive", json={
                "analyst": "triage_analyst",
                "reason": "False positive identified during triage",
                "learn_pattern": True
            })
            
            print(f"False positive status: {response.status_code}")
            if response.status_code == 200:
                print(f"✅ Alert {alert_id} marked as false positive")
            else:
                print(f"❌ Error: {response.text}")

def main():
    """Run all triage tests"""
    print("🚀 Testing Alert Triage System...")
    
    test_list_alerts()
    test_alert_filtering()
    test_promote_alert()
    test_alert_assignment()
    test_false_positive()
    
    print("\n✅ Alert Triage Testing Complete!")
    print("\n📋 SOC Workflow Now Complete:")
    print("   1. Wazuh generates alerts")
    print("   2. Alerts appear in Triage Queue (/alerts)")
    print("   3. Analysts review and triage alerts")
    print("   4. Promote important alerts to incidents")
    print("   5. Assign alerts to analysts")
    print("   6. Mark false positives for learning")
    print("   7. Investigate incidents (/incidents)")

if __name__ == "__main__":
    main()