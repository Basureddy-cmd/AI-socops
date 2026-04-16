#!/usr/bin/env python3
"""
Generate Wazuh API token
"""
import requests
import json
import base64

# Wazuh configuration
WAZUH_API = "https://103.139.59.211:55000"
WAZUH_USER = "wazuh"
WAZUH_PASSWORD = "Lm29g9qgX6CPnRDDzVsmcnuS+yxqiVLV"

def generate_wazuh_token():
    """Generate Wazuh API token"""
    try:
        print("🔑 Generating Wazuh API token...")
        
        # Generate token
        url = f"{WAZUH_API}/security/user/authenticate"
        auth_data = {
            "username": WAZUH_USER,
            "password": WAZUH_PASSWORD
        }
        
        print(f"📡 URL: {url}")
        print(f"👤 User: {WAZUH_USER}")
        
        response = requests.post(url, json=auth_data, verify=False, timeout=30)
        
        print(f"📊 Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            token = data.get('data', {}).get('token')
            
            if token:
                print(f"✅ Token Generated Successfully!")
                print(f"🔑 Token: {token}")
                
                # Test the token
                test_token(token)
                
                # Save token info
                print(f"\n📝 Use this token in your RAG server:")
                print(f"WAZUH_TOKEN = '{token}'")
                
            else:
                print(f"❌ No token in response: {data}")
        else:
            print(f"❌ Error generating token: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

def test_token(token):
    """Test the generated token"""
    try:
        print(f"\n🧪 Testing token...")
        
        # Test with token
        headers = {
            "Authorization": f"Bearer {token}"
        }
        
        url = f"{WAZUH_API}/manager/info"
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        
        print(f"📊 Test Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Token works! Manager info retrieved")
        else:
            print(f"❌ Token test failed: {response.text}")
            
    except Exception as e:
        print(f"❌ Token test error: {e}")

if __name__ == "__main__":
    generate_wazuh_token()
