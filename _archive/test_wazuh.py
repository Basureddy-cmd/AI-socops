#!/usr/bin/env python3
"""
Test Wazuh API connection
"""
import requests
import json

# Wazuh configuration
WAZUH_API = "https://103.139.59.211:55000"
WAZUH_AUTH = ("wazuh", "Lm29g9qgX6CPnRDDzVsmcnuS+yxqiVLV")

def test_wazuh_connection():
    """Test Wazuh API connection"""
    try:
        print("🔍 Testing Wazuh API connection...")
        
        # Test basic connection
        url = f"{WAZUH_API}/alerts?limit=5"
        print(f"📡 URL: {url}")
        
        response = requests.get(url, auth=WAZUH_AUTH, verify=False, timeout=30)
        
        print(f"📊 Status Code: {response.status_code}")
        print(f"📋 Response Headers: {dict(response.headers)}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Success! Found {len(data.get('data', {}).get('affected_items', []))} alerts")
            
            # Show first alert details
            alerts = data.get('data', {}).get('affected_items', [])
            if alerts:
                print(f"📄 First alert: {json.dumps(alerts[0], indent=2)}")
        else:
            print(f"❌ Error: {response.text}")
            
    except Exception as e:
        print(f"❌ Connection Error: {e}")

if __name__ == "__main__":
    test_wazuh_connection()
