#!/usr/bin/env python3
"""
Test Frontend-Backend Connection
"""
import requests
import json

def test_backend_connection():
    """Test if backend is accessible from frontend perspective"""
    base_url = "http://192.168.3.48:5000"
    
    print("🔍 Testing Backend Connection...")
    
    # Test health endpoint
    try:
        response = requests.get(f"{base_url}/api/health", timeout=5)
        print(f"✅ Health endpoint: {response.status_code}")
        print(f"   Response: {response.json()}")
    except Exception as e:
        print(f"❌ Health endpoint failed: {e}")
        return False
    
    # Test alerts endpoint
    try:
        response = requests.get(f"{base_url}/api/alerts/", timeout=5)
        print(f"✅ Alerts endpoint: {response.status_code}")
        data = response.json()
        print(f"   Found {len(data.get('alerts', []))} alerts")
    except Exception as e:
        print(f"❌ Alerts endpoint failed: {e}")
    
    # Test incidents endpoint
    try:
        response = requests.get(f"{base_url}/api/incidents/active?limit=5", timeout=5)
        print(f"✅ Incidents endpoint: {response.status_code}")
        data = response.json()
        print(f"   Found {len(data.get('incidents', []))} incidents")
    except Exception as e:
        print(f"❌ Incidents endpoint failed: {e}")
    
    # Test CORS headers
    try:
        response = requests.options(f"{base_url}/api/alerts/", 
                                  headers={'Origin': 'http://192.168.3.48:3000'}, 
                                  timeout=5)
        print(f"✅ CORS preflight: {response.status_code}")
        cors_headers = {k: v for k, v in response.headers.items() if 'access-control' in k.lower()}
        print(f"   CORS headers: {cors_headers}")
    except Exception as e:
        print(f"❌ CORS preflight failed: {e}")
    
    return True

if __name__ == "__main__":
    test_backend_connection()