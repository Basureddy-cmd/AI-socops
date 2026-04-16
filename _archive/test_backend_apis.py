#!/usr/bin/env python3
"""
Test Backend APIs
Quick test to verify all endpoints are working
"""
import requests
import json
import sys

BASE_URL = "http://localhost:5000"

def test_endpoint(endpoint, method="GET", data=None):
    """Test a single endpoint"""
    url = f"{BASE_URL}{endpoint}"
    try:
        if method == "GET":
            response = requests.get(url, timeout=5)
        elif method == "POST":
            response = requests.post(url, json=data, timeout=5)
        
        print(f"✓ {method} {endpoint} - {response.status_code}")
        if response.status_code >= 400:
            print(f"  Error: {response.text[:200]}")
        return response.status_code < 400
        
    except requests.exceptions.RequestException as e:
        print(f"❌ {method} {endpoint} - Connection Error: {e}")
        return False

def main():
    """Test all critical endpoints"""
    print("🧪 Testing Backend APIs...")
    print()
    
    # Test basic health
    print("1. Health Check:")
    test_endpoint("/api/health")
    print()
    
    # Test incident endpoints
    print("2. Incident Management:")
    test_endpoint("/api/incidents/active")
    test_endpoint("/api/incidents/INC-2026-000001")
    test_endpoint("/api/incidents/INC-2026-000001/playbooks")
    print()
    
    # Test SOC investigation endpoints
    print("3. SOC Investigation:")
    test_endpoint("/api/threat-intelligence/45.142.214.123")
    test_endpoint("/api/assets/web-server-01")
    test_endpoint("/api/incidents/INC-2026-000001/attack-timeline")
    test_endpoint("/api/alerts/incident/INC-2026-000001")
    print()
    
    # Test alert endpoints
    print("4. Alert Management:")
    test_endpoint("/api/alerts/ALERT-001/details")
    print()
    
    # Test response action (POST)
    print("5. Response Actions:")
    test_endpoint("/api/incidents/INC-2026-000001/response", "POST", {
        "action": "block_ip",
        "target": "45.142.214.123"
    })
    print()
    
    print("✅ Backend API testing complete!")

if __name__ == "__main__":
    main()