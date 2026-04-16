#!/usr/bin/env python3
"""
Check Wazuh archive and rule level endpoints
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from core.wazuh_client import WazuhClient

def check_wazuh_archive_and_rules():
    """Check Wazuh archive and rule level endpoints"""
    print("🔍 Checking Wazuh Archive and Rule Level Endpoints...")
    
    # Create client
    client = WazuhClient()
    
    # Authenticate first
    if not client.authenticate():
        print("❌ Authentication failed!")
        return
    
    print(f"✅ Authentication successful!")
    
    # Test archive endpoints
    archive_endpoints = [
        ("/archive", "Archive root"),
        ("/archive/alerts", "Archive alerts"),
        ("/archive/alerts?limit=10", "Archive alerts with limit"),
        ("/archive/alerts?date=now-24h", "Archive alerts last 24h"),
        ("/archive/alerts?date=now-168h", "Archive alerts last 7 days"),
        ("/archive/alerts?rule.level=5", "Archive high severity alerts"),
        ("/archive/alerts?rule.level=7", "Archive medium severity alerts"),
        ("/archive/alerts?rule.level=12", "Archive low severity alerts"),
        ("/archive/alerts?offset=0&limit=5", "Archive alerts with offset"),
    ]
    
    print("\n📋 Testing Archive Endpoints:")
    for endpoint, description in archive_endpoints:
        print(f"\n🔍 Testing {description}...")
        print(f"📡 URL: {client.manager_url}{endpoint}")
        
        try:
            response = client.api_request(endpoint)
            if response:
                print(f"✅ Success! Response structure: {list(response.keys())}")
                
                # Try to get alerts
                alerts = []
                if 'data' in response:
                    alerts = response['data'].get('affected_items', [])
                elif 'totalItems' in response:
                    alerts = response.get('affected_items', [])
                elif 'items' in response:
                    alerts = response['items']
                
                if alerts:
                    print(f"✅ Found {len(alerts)} alerts")
                    for i, alert in enumerate(alerts[:3]):
                        rule = alert.get('rule', {})
                        print(f"  📄 Alert {i+1}: {rule.get('description', 'Unknown')} (Level: {rule.get('level', 'Unknown')})")
                        print(f"     Timestamp: {alert.get('timestamp', 'Unknown')}")
                else:
                    print(f"❌ No alerts found in response")
                    print(f"📄 Response sample: {str(response)[:300]}...")
            else:
                print(f"❌ No response from endpoint")
                
        except Exception as e:
            print(f"❌ Request error: {e}")
        
        print("-" * 60)
    
    # Test rule endpoints
    rule_endpoints = [
        ("/rules", "Rules list"),
        ("/rules?level=5", "High severity rules"),
        ("/rules?level=7", "Medium severity rules"),
        ("/rules?level=12", "Low severity rules"),
        ("/rules?limit=10", "Rules with limit"),
        ("/rules?offset=0&limit=5", "Rules with offset"),
    ]
    
    print("\n📋 Testing Rule Endpoints:")
    for endpoint, description in rule_endpoints:
        print(f"\n🔍 Testing {description}...")
        print(f"📡 URL: {client.manager_url}{endpoint}")
        
        try:
            response = client.api_request(endpoint)
            if response:
                print(f"✅ Success! Response structure: {list(response.keys())}")
                
                # Try to get rules
                rules = []
                if 'data' in response:
                    rules = response['data'].get('affected_items', [])
                elif 'totalItems' in response:
                    rules = response.get('affected_items', [])
                elif 'items' in response:
                    rules = response['items']
                
                if rules:
                    print(f"✅ Found {len(rules)} rules")
                    for i, rule in enumerate(rules[:3]):
                        print(f"  📄 Rule {i+1}: {rule.get('description', 'Unknown')} (Level: {rule.get('level', 'Unknown')})")
                        print(f"     ID: {rule.get('id', 'Unknown')}")
                else:
                    print(f"❌ No rules found in response")
                    print(f"📄 Response sample: {str(response)[:300]}...")
            else:
                print(f"❌ No response from endpoint")
                
        except Exception as e:
            print(f"❌ Request error: {e}")
        
        print("-" * 60)

if __name__ == "__main__":
    check_wazuh_archive_and_rules()
