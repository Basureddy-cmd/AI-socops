#!/usr/bin/env python3
"""
Debug Wazuh alerts retrieval
"""
import requests
import json

# Wazuh configuration
WAZUH_MANAGER = "https://103.139.59.211:55000"
WAZUH_USER = "wazuh"
WAZUH_PASSWORD = "Lm29g9qgX6CPnRDDzVsmcnuS+yxqiVLV"

def get_wazuh_token():
    """Get Wazuh token"""
    try:
        url = f"{WAZUH_MANAGER}/security/user/authenticate"
        data = {
            "username": WAZUH_USER,
            "password": WAZUH_PASSWORD
        }
        
        response = requests.post(url, json=data, verify=False, timeout=30)
        
        if response.status_code == 200:
            return response.json().get('data', {}).get('token')
        else:
            print(f"❌ Token generation failed: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"❌ Token error: {e}")
        return None

def test_alert_endpoints():
    """Test different alert endpoints"""
    token = get_wazuh_token()
    
    if not token:
        print("❌ Cannot get token")
        return
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # Test different alert endpoints
    endpoints = [
        ("/manager/alerts", "Manager alerts"),
        ("/alerts", "Direct alerts"),
        ("/manager/alerts?limit=10", "Manager alerts with limit"),
        ("/alerts?limit=10", "Direct alerts with limit"),
        ("/manager/alerts?date=now-24h", "Manager alerts last 24h"),
        ("/alerts?date=now-24h", "Direct alerts last 24h"),
        ("/manager/alerts?offset=0&limit=5", "Manager alerts with offset"),
        ("/alerts?offset=0&limit=5", "Direct alerts with offset"),
    ]
    
    for endpoint, description in endpoints:
        print(f"\n🔍 Testing {description}...")
        print(f"📡 URL: {WAZUH_MANAGER}{endpoint}")
        
        try:
            response = requests.get(f"{WAZUH_MANAGER}{endpoint}", headers=headers, verify=False, timeout=30)
            
            print(f"📊 Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                
                # Check response structure
                print(f"📋 Response structure: {list(data.keys())}")
                
                # Try to get alerts
                alerts = None
                if 'data' in data:
                    alerts = data['data'].get('affected_items', [])
                elif 'totalItems' in data:
                    alerts = data.get('affected_items', [])
                elif 'items' in data:
                    alerts = data['items']
                
                if alerts:
                    print(f"✅ Found {len(alerts)} alerts")
                    for i, alert in enumerate(alerts[:2]):
                        rule = alert.get('rule', {})
                        print(f"  📄 Alert {i+1}: {rule.get('description', 'Unknown')} (Level: {rule.get('level', 'Unknown')})")
                else:
                    print(f"❌ No alerts found in response")
                    print(f"📄 Response sample: {str(data)[:200]}...")
            else:
                print(f"❌ Error: {response.text}")
                
        except Exception as e:
            print(f"❌ Request error: {e}")
        
        print("-" * 60)

def check_wazuh_version():
    """Check Wazuh version and API info"""
    token = get_wazuh_token()
    
    if not token:
        return
    
    headers = {"Authorization": f"Bearer {token}"}
    
    try:
        response = requests.get(f"{WAZUH_MANAGER}/manager/info", headers=headers, verify=False, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            print(f"\n📋 Wazuh Info:")
            print(f"  Version: {data.get('data', {}).get('version', 'Unknown')}")
            print(f"  Build: {data.get('data', {}).get('build', 'Unknown')}")
            print(f"  Type: {data.get('data', {}).get('type', 'Unknown')}")
            print(f"  Cluster: {data.get('data', {}).get('cluster', 'Unknown')}")
        else:
            print(f"❌ Cannot get Wazuh info: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Info error: {e}")

if __name__ == "__main__":
    print("🚀 Debugging Wazuh Alerts...")
    
    # Check Wazuh version first
    check_wazuh_version()
    
    # Test alert endpoints
    test_alert_endpoints()
    
    print("\n💡 Recommendations:")
    print("1. If no alerts found, check if Wazuh agents are reporting")
    print("2. Verify agent connectivity to Wazuh manager")
    print("3. Check Wazuh rules are enabled")
    print("4. Verify time range for alerts")
