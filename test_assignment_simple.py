#!/usr/bin/env python3
"""
Simple test to verify alert assignment is working
"""
import requests
import json

def test_assignment():
    """Test alert assignment functionality"""
    
    API_BASE = "http://192.168.3.48:5000"
    
    print("=== Testing Alert Assignment ===")
    
    # Get alerts
    try:
        response = requests.get(f"{API_BASE}/api/unified/alerts/triage?page=1&page_size=3", timeout=10)
        if response.status_code != 200:
            print(f"Failed to fetch alerts: HTTP {response.status_code}")
            return False
        
        data = response.json()
        alerts = data.get('data', {}).get('alerts', [])
        
        if not alerts:
            print("No alerts found")
            return False
        
        # Get first alert
        test_alert = alerts[0]
        alert_id = test_alert.get('alert_id')
        current_assigned = test_alert.get('assigned_to')
        
        print(f"Testing with alert: {alert_id}")
        print(f"Current assigned_to: {current_assigned}")
        
    except Exception as e:
        print(f"Error fetching alerts: {e}")
        return False
    
    # Assign alert
    test_analyst = "test_user_simple"
    print(f"\n--- Assigning to {test_analyst} ---")
    
    try:
        response = requests.post(
            f"{API_BASE}/api/alerts/{alert_id}/assign",
            json={
                "analyst": test_analyst,
                "reason": "Simple test assignment"
            },
            timeout=10
        )
        
        print(f"Assignment response status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"Assignment result: {result}")
            
            if result.get('success'):
                print("PASS: Assignment successful")
            else:
                print(f"FAIL: Assignment failed - {result.get('error')}")
                return False
        else:
            print(f"FAIL: HTTP {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"FAIL: Assignment request failed - {e}")
        return False
    
    # Verify assignment
    print("\n--- Verifying Assignment ---")
    
    try:
        response = requests.get(f"{API_BASE}/api/unified/alerts/triage?page=1&page_size=3", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            alerts = data.get('data', {}).get('alerts', [])
            
            # Find our alert
            updated_alert = None
            for alert in alerts:
                if alert.get('alert_id') == alert_id:
                    updated_alert = alert
                    break
            
            if updated_alert:
                new_assigned = updated_alert.get('assigned_to')
                new_status = updated_alert.get('status')
                
                print(f"Updated assigned_to: {new_assigned}")
                print(f"Updated status: {new_status}")
                
                if new_assigned == test_analyst:
                    print("PASS: Assignment reflected in alert data")
                    
                    if new_status == 'assigned':
                        print("PASS: Status updated to 'assigned'")
                    else:
                        print(f"INFO: Status is '{new_status}' (may be expected)")
                    
                    return True
                else:
                    print(f"FAIL: Expected assigned_to={test_analyst}, got {new_assigned}")
                    return False
            else:
                print("FAIL: Could not find updated alert")
                return False
        else:
            print(f"FAIL: HTTP {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"FAIL: Verification request failed - {e}")
        return False

if __name__ == "__main__":
    if test_assignment():
        print("\n=== ASSIGNMENT TEST PASSED! ===")
        print("The 'Assign to me' button should now work correctly!")
    else:
        print("\n=== ASSIGNMENT TEST FAILED ===")
        print("Please check the assignment functionality")
