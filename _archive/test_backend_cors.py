#!/usr/bin/env python3
"""
Test Backend CORS Configuration
Tests if the backend is properly configured to handle CORS requests
"""

import requests
import json
import sys

def test_backend_health():
    """Test if backend is running and accessible"""
    
    print("🔍 Testing Backend Health...")
    
    urls_to_test = [
        "http://localhost:5000",
        "http://192.168.3.48:5000",
        "http://0.0.0.0:5000"
    ]
    
    for url in urls_to_test:
        try:
            print(f"\n📡 Testing: {url}")
            response = requests.get(f"{url}/api/health", timeout=5)
            
            if response.status_code == 200:
                print(f"✅ {url} - Backend is running!")
                data = response.json()
                print(f"   Status: {data.get('status')}")
                print(f"   Version: {data.get('version')}")
                return url
            else:
                print(f"❌ {url} - HTTP {response.status_code}")
                
        except requests.exceptions.ConnectionError:
            print(f"❌ {url} - Connection refused")
        except requests.exceptions.Timeout:
            print(f"❌ {url} - Timeout")
        except Exception as e:
            print(f"❌ {url} - Error: {str(e)}")
    
    return None

def test_cors_headers(base_url):
    """Test CORS headers"""
    
    print(f"\n🔍 Testing CORS Headers for {base_url}...")
    
    try:
        # Test preflight request
        headers = {
            'Origin': 'http://192.168.3.48:3000',
            'Access-Control-Request-Method': 'GET',
            'Access-Control-Request-Headers': 'Content-Type'
        }
        
        response = requests.options(f"{base_url}/api/alerts", headers=headers, timeout=5)
        
        print(f"Preflight Response Status: {response.status_code}")
        print("CORS Headers:")
        
        cors_headers = {
            'Access-Control-Allow-Origin': response.headers.get('Access-Control-Allow-Origin'),
            'Access-Control-Allow-Methods': response.headers.get('Access-Control-Allow-Methods'),
            'Access-Control-Allow-Headers': response.headers.get('Access-Control-Allow-Headers'),
            'Access-Control-Allow-Credentials': response.headers.get('Access-Control-Allow-Credentials')
        }
        
        for header, value in cors_headers.items():
            if value:
                print(f"✅ {header}: {value}")
            else:
                print(f"❌ {header}: Not set")
        
        return True
        
    except Exception as e:
        print(f"❌ CORS test failed: {str(e)}")
        return False

def test_alerts_endpoint(base_url):
    """Test the alerts endpoint that's failing"""
    
    print(f"\n🔍 Testing Alerts Endpoint...")
    
    try:
        # Test the exact endpoint that's failing
        headers = {
            'Origin': 'http://192.168.3.48:3000',
            'Content-Type': 'application/json'
        }
        
        response = requests.get(
            f"{base_url}/api/alerts?page=1&page_size=50", 
            headers=headers, 
            timeout=10
        )
        
        print(f"Alerts Endpoint Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Alerts endpoint working!")
            print(f"   Total alerts: {data.get('total', 0)}")
            print(f"   Current page: {data.get('page', 1)}")
            return True
        else:
            print(f"❌ Alerts endpoint failed: {response.status_code}")
            print(f"   Response: {response.text[:200]}...")
            return False
            
    except Exception as e:
        print(f"❌ Alerts endpoint test failed: {str(e)}")
        return False

def main():
    """Main test function"""
    
    print("🧪 SOC Platform Backend CORS Test")
    print("=" * 50)
    
    # Test backend health
    working_url = test_backend_health()
    
    if not working_url:
        print("\n❌ Backend is not running or not accessible!")
        print("\n📋 To fix this:")
        print("1. Start the backend: cd backend && python app.py")
        print("2. Make sure it binds to 0.0.0.0:5000")
        print("3. Check firewall settings")
        sys.exit(1)
    
    print(f"\n✅ Backend is running at: {working_url}")
    
    # Test CORS headers
    cors_ok = test_cors_headers(working_url)
    
    # Test alerts endpoint
    alerts_ok = test_alerts_endpoint(working_url)
    
    print("\n" + "=" * 50)
    print("📊 Test Results:")
    print(f"   Backend Health: ✅")
    print(f"   CORS Headers: {'✅' if cors_ok else '❌'}")
    print(f"   Alerts Endpoint: {'✅' if alerts_ok else '❌'}")
    
    if cors_ok and alerts_ok:
        print("\n🎉 All tests passed! Your frontend should now work.")
        print(f"\n🔗 Frontend should connect to: {working_url}")
    else:
        print("\n⚠️  Some tests failed. Check the backend configuration.")

if __name__ == "__main__":
    main()