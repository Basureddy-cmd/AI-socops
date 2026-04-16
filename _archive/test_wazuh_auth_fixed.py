#!/usr/bin/env python3
"""
Test Wazuh authentication with current configuration
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from core.wazuh_client import WazuhClient

def test_wazuh_auth():
    """Test Wazuh authentication"""
    print("🔑 Testing Wazuh Authentication...")
    
    # Create client
    client = WazuhClient()
    
    print(f"📡 Manager URL: {client.manager_url}")
    print(f"👤 API User: {client.api_user}")
    print(f"🔑 API Password: {'*' * len(client.api_password)}")
    
    # Test authentication
    if client.authenticate():
        print("✅ Authentication successful!")
        print(f"🔑 Token: {client.token[:20]}...")
        
        # Test API request with token
        headers = client.get_headers()
        print(f"📋 Headers: {headers}")
        
        # Test getting alerts
        alerts = client.api_request("/manager/alerts?limit=5")
        if alerts:
            print(f"✅ Alerts retrieved: {len(alerts)}")
            for i, alert in enumerate(alerts[:2]):
                print(f"📄 Alert {i+1}: {alert.get('rule', {}).get('description', 'Unknown')}")
        else:
            print("❌ No alerts retrieved")
    else:
        print("❌ Authentication failed!")
        
        # Try alternative authentication method
        print("\n🔄 Trying alternative authentication...")
        try_alternative_auth()

def try_alternative_auth():
    """Try alternative Wazuh authentication methods"""
    import requests
    
    # Method 1: Direct token generation
    print("\n🔑 Method 1: Direct token generation...")
    try:
        url = "https://103.139.59.211:55000/security/user/authenticate"
        data = {
            "username": "wazuh",
            "password": "Lm29g9qgX6CPnRDDzVsmcnuS+yxqiVLV"
        }
        
        response = requests.post(url, json=data, verify=False, timeout=30)
        print(f"📊 Status: {response.status_code}")
        print(f"📄 Response: {response.text[:200]}...")
        
        if response.status_code == 200:
            token = response.json().get('data', {}).get('token')
            if token:
                print(f"✅ Token generated: {token[:20]}...")
                
                # Test with this token
                test_token_direct(token)
        
    except Exception as e:
        print(f"❌ Method 1 failed: {e}")
    
    # Method 2: Check if user/password are correct
    print("\n🔍 Method 2: Verify credentials...")
    print("Current credentials:")
    print(f"  User: wazuh")
    print(f"  Password: Lm29g9qgX6CPnRDDzVsmcnuS+yxqiVLV")
    print("\n💡 Possible issues:")
    print("1. Password might be expired")
    print("2. User might be disabled")
    print("3. API endpoint might be different")
    print("4. Wazuh version compatibility")

def test_token_direct(token):
    """Test token directly"""
    import requests
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # Test different endpoints
    endpoints = [
        "/manager/info",
        "/manager/alerts?limit=3",
        "/manager/agents"
    ]
    
    for endpoint in endpoints:
        try:
            url = f"https://103.139.59.211:55000{endpoint}"
            response = requests.get(url, headers=headers, verify=False, timeout=30)
            print(f"📊 {endpoint}: {response.status_code}")
            if response.status_code == 200:
                print(f"✅ {endpoint} - Success")
            else:
                print(f"❌ {endpoint} - Failed")
        except Exception as e:
            print(f"❌ {endpoint} - Error: {e}")

if __name__ == "__main__":
    test_wazuh_auth()
