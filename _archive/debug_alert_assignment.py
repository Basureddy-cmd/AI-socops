#!/usr/bin/env python3
"""
Debug Alert Assignment
"""
import requests
import json

BASE_URL = "http://localhost:5000"

def test_assignment_debug():
    """Test assignment with detailed debugging"""
    print("🔍 Debug Alert Assignment...")
    
    # Test assignment
    response = requests.post(f"{BASE_URL}/api/alerts/ALERT-001/assign", json={
        "analyst": "analyst1",
        "reason": "Testing assignment"
    })
    
    print(f"Status Code: {response.status_code}")
    print(f"Response Headers: {dict(response.headers)}")
    print(f"Response Body: {response.text}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Success: {data}")
    else:
        print(f"Error Response: {response.text}")

if __name__ == "__main__":
    test_assignment_debug()