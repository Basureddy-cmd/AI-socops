#!/usr/bin/env python3
"""
Debug Wazuh alert retrieval with working authentication
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from core.wazuh_client import WazuhClient

def debug_wazuh_endpoints():
    """Debug Wazuh alert endpoints with working auth"""
    print("🔍 Debugging Wazuh Alert Endpoints...")
    
    # Create client
    client = WazuhClient()
    
    # Authenticate first
    if not client.authenticate():
        print("❌ Authentication failed!")
        return
    
    print(f"✅ Authentication successful!")
    print(f"🔑 Token: {client.token[:30]}...")
    
    # Test different alert endpoints
    endpoints = [
        ("/manager/alerts", "Manager alerts"),
        ("/alerts", "Direct alerts"),
        ("/manager/alerts?limit=10", "Manager alerts with limit"),
        ("/alerts?limit=10", "Direct alerts with limit"),
        ("/manager/alerts?date=now-24h", "Manager alerts last 24h"),
        ("/alerts?date=now-24h", "Direct alerts last 24h"),
        ("/manager/alerts?date=now-168h", "Manager alerts last 7 days"),
        ("/alerts?date=now-168h", "Direct alerts last 7 days"),
        ("/manager/alerts?offset=0&limit=5", "Manager alerts with offset"),
        ("/alerts?offset=0&limit=5", "Direct alerts with offset"),
        ("/manager/alerts?rule.level=5", "High severity alerts"),
        ("/alerts?rule.level=5", "High severity direct"),
        ("/manager/alerts?rule.level=7", "Medium severity alerts"),
        ("/alerts?rule.level=7", "Medium severity direct"),
    ]
    
    for endpoint, description in endpoints:
        print(f"\n🔍 Testing {description}...")
        print(f"📡 URL: {client.manager_url}{endpoint}")
        
        try:
            response = client.api_request(endpoint)
            print(f"📊 Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response
                print(f"✅ Success! Response structure: {list(data.keys())}")
                
                # Try to get alerts
                alerts = []
                if 'data' in data:
                    alerts = data['data'].get('affected_items', [])
                elif 'totalItems' in data:
                    alerts = data.get('affected_items', [])
                elif 'items' in data:
                    alerts = data['items']
                
                if alerts:
                    print(f"✅ Found {len(alerts)} alerts")
                    for i, alert in enumerate(alerts[:3]):
                        rule = alert.get('rule', {})
                        print(f"  📄 Alert {i+1}: {rule.get('description', 'Unknown')} (Level: {rule.get('level', 'Unknown')})")
                        print(f"     Timestamp: {alert.get('timestamp', 'Unknown')}")
                else:
                    print(f"❌ No alerts found in response")
                    print(f"📄 Response sample: {str(data)[:300]}...")
            else:
                print(f"❌ Error: {response.text}")
                
        except Exception as e:
            print(f"❌ Request error: {e}")
        
        print("-" * 60)

if __name__ == "__main__":
    debug_wazuh_endpoints()
