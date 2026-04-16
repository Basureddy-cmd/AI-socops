#!/usr/bin/env python3
"""
Test API Endpoints
Quick test to identify 500 error causes
"""
import requests
import json

def test_endpoints():
    """Test problematic endpoints"""
    base_url = "http://localhost:5000"
    
    endpoints = [
        "/api/dashboard/threat-detection?hours=24",
        "/api/assets/inventory",
        "/api/incidents/INC-2026-000001/attack-timeline",
        "/api/threat-intelligence/45.142.212.61",
        "/api/assets/web-server-01"
    ]
    
    for endpoint in endpoints:
        try:
            print(f"\nTesting: {endpoint}")
            response = requests.get(f"{base_url}{endpoint}", timeout=10)
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Success - {len(str(data))} bytes")
            else:
                print(f"❌ Error: {response.text[:200]}")
                
        except Exception as e:
            print(f"❌ Exception: {e}")

if __name__ == '__main__':
    test_endpoints()