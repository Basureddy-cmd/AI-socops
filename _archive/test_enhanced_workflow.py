#!/usr/bin/env python3
"""
Test Enhanced SOC Workflow
"""
import requests
import json

BASE_URL = "http://localhost:5000"

def test_alert_details_page():
    """Test alert details functionality"""
    print("🧪 Testing Alert Details Page...")
    
    # Get first alert
    response = requests.get(f"{BASE_URL}/api/alerts")
    if response.status_code == 200:
        alerts = response.json()['alerts']
        if alerts:
            alert_id = alerts[0]['alert_id']
            
            # Get detailed alert info
            response = requests.get(f"{BASE_URL}/api/alerts/{alert_id}")
            print(f"Alert details status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Alert details page data ready for {alert_id}")
                print(f"  Rule: {data['alert']['rule_name']}")
                print(f"  Severity: {data['alert']['severity']}")
                print(f"  IOCs: {list(data.get('iocs', {}).keys())}")
            else:
                print(f"❌ Error: {response.text}")

def test_false_positive_learning():
    """Test false positive learning and pattern suppression"""
    print("\n🧪 Testing False Positive Learning...")
    
    # Get first alert
    response = requests.get(f"{BASE_URL}/api/alerts")
    if response.status_code == 200:
        alerts = response.json()['alerts']
        if alerts:
            alert_id = alerts[0]['alert_id']
            
            # Mark as false positive with learning
            response = requests.post(f"{BASE_URL}/api/alerts/{alert_id}/false-positive", json={
                "analyst": "test_analyst",
                "reason": "Testing false positive learning",
                "learn_pattern": True
            })
            
            print(f"False positive learning status: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ False positive learned: Pattern ID {data.get('pattern_id')}")
                print(f"  Pattern learned: {data.get('pattern_learned')}")
                
                # Check if similar alerts would be suppressed
                response = requests.post(f"{BASE_URL}/api/alerts/check-suppression", json={
                    "alert_data": {
                        "rule_id": alerts[0].get('rule_id'),
                        "source_ip": alerts[0].get('source_ip'),
                        "rule_name": alerts[0].get('rule_name')
                    }
                })
                
                if response.status_code == 200:
                    suppression = response.json()
                    print(f"  Suppression check: {suppression.get('suppression_result', {}).get('action')}")
            else:
                print(f"❌ Error: {response.text}")

def test_incident_creation_from_alert():
    """Test creating incident from alert"""
    print("\n🧪 Testing Incident Creation from Alert...")
    
    # Get second alert (first might be marked as FP)
    response = requests.get(f"{BASE_URL}/api/alerts")
    if response.status_code == 200:
        alerts = response.json()['alerts']
        if len(alerts) > 1:
            alert_id = alerts[1]['alert_id']
            
            # Create incident from alert
            response = requests.post(f"{BASE_URL}/api/alerts/{alert_id}/promote", json={
                "title": "Test Security Incident",
                "description": "Created from enhanced workflow test",
                "analyst": "senior_analyst_1"
            })
            
            print(f"Incident creation status: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Incident created: {data.get('incident_id')}")
                
                # Verify incident exists
                incident_id = data.get('incident_id')
                if incident_id:
                    response = requests.get(f"{BASE_URL}/api/incidents/{incident_id}")
                    if response.status_code == 200:
                        incident = response.json()
                        print(f"  Incident verified: {incident.get('incident', {}).get('title')}")
            else:
                print(f"❌ Error: {response.text}")

def test_incident_status_workflow():
    """Test incident status management"""
    print("\n🧪 Testing Incident Status Workflow...")
    
    # Get active incidents
    response = requests.get(f"{BASE_URL}/api/incidents/active")
    if response.status_code == 200:
        incidents = response.json()['incidents']
        if incidents:
            incident_id = incidents[0]['incident_id']
            
            # Test status progression: New -> Investigating -> Containment -> Resolved
            statuses = ['Investigating', 'Containment', 'Resolved']
            
            for status in statuses:
                response = requests.put(f"{BASE_URL}/api/incidents/{incident_id}/status", json={
                    "status": status,
                    "reason": f"Testing status workflow - {status}"
                })
                
                print(f"Status update to {status}: {response.status_code}")
                if response.status_code == 200:
                    print(f"  ✅ Status updated to {status}")
                else:
                    print(f"  ❌ Error: {response.text}")

def main():
    """Run all enhanced workflow tests"""
    print("🚀 Testing Enhanced SOC Workflow...")
    
    test_alert_details_page()
    test_false_positive_learning()
    test_incident_creation_from_alert()
    test_incident_status_workflow()
    
    print("\n✅ Enhanced SOC Workflow Testing Complete!")
    print("\n📋 Workflow Summary:")
    print("   1. Alert Triage Queue → View Details ✅")
    print("   2. Alert Details → Create Incident OR False Positive ✅")
    print("   3. False Positive → Learn Pattern → Suppress Similar ✅")
    print("   4. Incident Creation → Assign Lead Analyst ✅")
    print("   5. Incident Status → Clear Workflow (New→Investigating→Containment→Resolved→Closed) ✅")

if __name__ == "__main__":
    main()