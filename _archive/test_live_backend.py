#!/usr/bin/env python3
"""
Test the live backend server to see what's actually running
"""
import requests
import json

print("=" * 80)
print("TESTING LIVE BACKEND SERVER")
print("=" * 80)

base_url = "http://localhost:5000"

# Test endpoints
endpoints_to_test = [
    "/",
    "/health", 
    "/api/incidents/active",
    "/api/incidents/overview?time_range=24h",
    "/api/dashboard/overview"
]

for endpoint in endpoints_to_test:
    url = base_url + endpoint
    print(f"\nTesting: {url}")
    
    try:
        response = requests.get(url, timeout=5)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            try:
                data = response.json()
                print(f"✓ Success - Response keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
            except:
                print(f"✓ Success - Response length: {len(response.text)} chars")
        else:
            print(f"✗ Failed - Response: {response.text[:200]}")
            
    except requests.exceptions.ConnectionError:
        print("✗ Connection failed - Backend not running?")
    except requests.exceptions.Timeout:
        print("✗ Timeout - Backend not responding")
    except Exception as e:
        print(f"✗ Error: {e}")

print("\n" + "=" * 80)
print("LIVE BACKEND TEST COMPLETE")
print("=" * 80)