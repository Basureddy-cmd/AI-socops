#!/usr/bin/env python3
"""
Test different Wazuh API endpoints
"""
import requests
import json

# Wazuh configuration
WAZUH_API = "https://103.139.59.211:55000"
WAZUH_AUTH = ("wazuh", "Lm29g9qgX6CPnRDDzVsmcnuS+yxqiVLV")

def test_endpoint(endpoint, description):
    """Test a specific Wazuh endpoint"""
    try:
        print(f"🔍 Testing {description}...")
        url = f"{WAZUH_API}/{endpoint}"
        print(f"📡 URL: {url}")
        
        response = requests.get(url, auth=WAZUH_AUTH, verify=False, timeout=30)
        
        print(f"📊 Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Success! Response length: {len(str(data))}")
            return True
        else:
            print(f"❌ Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Connection Error: {e}")
        return False

def test_wazuh_endpoints():
    """Test multiple Wazuh endpoints"""
    print("🚀 Testing Wazuh API Endpoints...")
    
    endpoints = [
        ("alerts", "Alerts endpoint"),
        ("alerts?limit=5", "Alerts with limit"),
        ("manager/alerts", "Manager alerts"),
        ("manager/alerts?limit=5", "Manager alerts with limit"),
        ("security/summary", "Security summary"),
        ("manager/info", "Manager info"),
        ("", "Root endpoint"),
    ]
    
    working_endpoints = []
    
    for endpoint, description in endpoints:
        if test_endpoint(endpoint, description):
            working_endpoints.append((endpoint, description))
        print("-" * 50)
    
    print(f"\n🎯 Working Endpoints:")
    for endpoint, description in working_endpoints:
        print(f"✅ {endpoint} - {description}")
    
    if not working_endpoints:
        print("❌ No working endpoints found")
        print("\n💡 Suggestions:")
        print("1. Check Wazuh server status")
        print("2. Verify API credentials")
        print("3. Check network connectivity")
        print("4. Check Wazuh API version")

if __name__ == "__main__":
    test_wazuh_endpoints()
