#!/usr/bin/env python3
"""
Test CORS Fix
Verify that the backend is accessible from the frontend IP
"""

import requests
import json

def test_backend_from_frontend_ip():
    """Test backend accessibility from frontend perspective"""
    
    print("🧪 Testing CORS Fix")
    print("=" * 50)
    
    # Test the exact request that was failing
    frontend_origin = "http://192.168.3.48:3000"
    backend_url = "http://192.168.3.48:5000"
    
    print(f"Frontend Origin: {frontend_origin}")
    print(f"Backend URL: {backend_url}")
    
    # Test 1: Health check
    print("\n1️⃣ Testing Health Check...")
    try:
        response = requests.get(
            f"{backend_url}/api/health",
            headers={'Origin': frontend_origin},
            timeout=5
        )
        
        if response.status_code == 200:
            print("✅ Health check passed")
            data = response.json()
            print(f"   Status: {data.get('status')}")
        else:
            print(f"❌ Health check failed: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Health check error: {str(e)}")
        return False
    
    # Test 2: CORS preflight for alerts endpoint
    print("\n2️⃣ Testing CORS Preflight...")
    try:
        response = requests.options(
            f"{backend_url}/api/alerts/",
            headers={
                'Origin': frontend_origin,
                'Access-Control-Request-Method': 'GET',
                'Access-Control-Request-Headers': 'Content-Type'
            },
            timeout=5
        )
        
        print(f"   Preflight Status: {response.status_code}")
        
        # Check CORS headers
        cors_headers = {
            'Access-Control-Allow-Origin': response.headers.get('Access-Control-Allow-Origin'),
            'Access-Control-Allow-Methods': response.headers.get('Access-Control-Allow-Methods'),
            'Access-Control-Allow-Headers': response.headers.get('Access-Control-Allow-Headers')
        }
        
        for header, value in cors_headers.items():
            if value:
                print(f"   ✅ {header}: {value}")
            else:
                print(f"   ❌ {header}: Missing")
                
    except Exception as e:
        print(f"❌ CORS preflight error: {str(e)}")
    
    # Test 3: Actual alerts request
    print("\n3️⃣ Testing Alerts Endpoint...")
    try:
        response = requests.get(
            f"{backend_url}/api/alerts/?page=1&page_size=50",
            headers={'Origin': frontend_origin},
            timeout=10
        )
        
        if response.status_code == 200:
            print("✅ Alerts endpoint working!")
            data = response.json()
            print(f"   Success: {data.get('success')}")
            print(f"   Total alerts: {data.get('total', 0)}")
        else:
            print(f"❌ Alerts endpoint failed: {response.status_code}")
            print(f"   Response: {response.text[:200]}...")
            
    except Exception as e:
        print(f"❌ Alerts endpoint error: {str(e)}")
    
    print("\n" + "=" * 50)
    print("🎯 Test Results:")
    print("   If all tests pass, your frontend should now work!")
    print("   If tests fail, check that backend is running on 192.168.3.48:5000")
    
    return True

def main():
    """Main function"""
    test_backend_from_frontend_ip()

if __name__ == "__main__":
    main()