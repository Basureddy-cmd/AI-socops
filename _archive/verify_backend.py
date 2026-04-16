#!/usr/bin/env python3
"""
Script to verify the correct Flask backend is running
"""
import requests
import json

print("=" * 80)
print("VERIFYING CORRECT BACKEND IS RUNNING")
print("=" * 80)

base_url = "http://localhost:5000"

# Test 1: Root endpoint should return JSON with service info
print("\n1. TESTING ROOT ENDPOINT...")
try:
    response = requests.get(f"{base_url}/", timeout=5)
    print(f"Status: {response.status_code}")
    print(f"Content-Type: {response.headers.get('content-type', 'unknown')}")
    
    if response.headers.get('content-type', '').startswith('application/json'):
        data = response.json()
        if 'service' in data and 'SOC Intelligence Platform' in data.get('service', ''):
            print("✅ CORRECT: Flask backend is running!")
            print(f"   Service: {data.get('service')}")
            print(f"   Version: {data.get('version')}")
        else:
            print("❌ WRONG: Different Flask app running")
    else:
        print("❌ WRONG: Not Flask backend (serving HTML/static files)")
        print(f"   Response preview: {response.text[:100]}...")
        
except requests.exceptions.ConnectionError:
    print("❌ ERROR: No server running on port 5000")
except Exception as e:
    print(f"❌ ERROR: {e}")

# Test 2: Health endpoint
print("\n2. TESTING HEALTH ENDPOINT...")
try:
    response = requests.get(f"{base_url}/health", timeout=5)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Health check passed: {data}")
    else:
        print(f"❌ Health check failed: {response.text}")
        
except Exception as e:
    print(f"❌ Health check error: {e}")

# Test 3: Incident endpoints
print("\n3. TESTING INCIDENT ENDPOINTS...")
endpoints = [
    "/api/incidents/active",
    "/api/incidents/overview?time_range=24h"
]

for endpoint in endpoints:
    try:
        response = requests.get(f"{base_url}{endpoint}", timeout=5)
        print(f"   {endpoint}: Status {response.status_code}")
        
        if response.status_code == 200:
            print(f"   ✅ Working!")
        else:
            print(f"   ❌ Failed: {response.text[:100]}")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")

print("\n" + "=" * 80)
print("VERIFICATION COMPLETE")
print("=" * 80)

print("\nSUMMARY:")
print("If you see '✅ CORRECT: Flask backend is running!' above,")
print("then your incident management system is working correctly!")
print()
print("If you see errors, you need to:")
print("1. Stop the current server (Ctrl+C)")
print("2. Run: python start_correct_backend.py")
print("3. Or manually: cd backend && python app.py")