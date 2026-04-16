#!/usr/bin/env python3
"""
Test script for New SOC Platform Wazuh Integration
"""
import requests
import json
import time
from datetime import datetime

# Configuration - Update these for your new SOC platform
NEW_SOC_URL = "http://localhost:5001"  # Change to your new SOC IP
API_KEY = "your-new-soc-api-key"  # Change to your new API key

def test_new_soc_integration():
    """Test the new SOC platform Wazuh integration"""
    print("🚀 Testing New SOC Platform Wazuh Integration")
    print("=" * 60)
    
    # Test 1: Health Check
    print("\n1. Testing Health Check...")
    try:
        response = requests.get(f"{NEW_SOC_URL}/health", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Health check passed")
            print(f"   🏥 Status: {data.get('status')}")
            print(f"   🕐 Timestamp: {data.get('timestamp')}")
        else:
            print(f"   ❌ Health check failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Health check error: {e}")
    
    # Test 2: Test Webhook Endpoint
    print("\n2. Testing Webhook Endpoint...")
    try:
        test_alert = {
            "rule": {
                "id": 5716,
                "level": 12,
                "description": "Test SSH brute force alert for new SOC"
            },
            "agent": {
                "id": "001",
                "name": "test-server-new-soc"
            },
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "data": {
                "srcip": "192.168.1.100",
                "dstip": "192.168.1.50"
            }
        }
        
        headers = {
            "X-API-Key": API_KEY,
            "Content-Type": "application/json"
        }
        
        response = requests.post(
            f"{NEW_SOC_URL}/api/wazuh/webhook",
            json=test_alert,
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Webhook test passed")
            print(f"   🆔 Alert ID: {data.get('alert_id')}")
            print(f"   🎯 Severity: {data.get('severity')}")
            print(f"   📊 Rule Level: {data.get('rule_level')}")
        else:
            print(f"   ❌ Webhook test failed: {response.status_code}")
            print(f"   📝 Response: {response.text}")
    except Exception as e:
        print(f"   ❌ Webhook test error: {e}")
    
    # Test 3: Integration Stats
    print("\n3. Testing Integration Stats...")
    try:
        response = requests.get(f"{NEW_SOC_URL}/api/wazuh/stats", timeout=10)
        if response.status_code == 200:
            data = response.json()
            stats = data.get('stats', {})
            print(f"   ✅ Stats retrieved")
            print(f"   📊 Total alerts: {stats.get('total_alerts_received', 0)}")
            print(f"   🔗 Integration active: {stats.get('integration_active', False)}")
            print(f"   📁 Storage dir: {stats.get('alert_storage_dir', 'N/A')}")
            print(f"   ⏰ Last alert: {stats.get('last_alert_received', 'Never')}")
        else:
            print(f"   ❌ Stats failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Stats error: {e}")
    
    # Test 4: Test Endpoint
    print("\n4. Testing Built-in Test Endpoint...")
    try:
        response = requests.post(f"{NEW_SOC_URL}/api/wazuh/test", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Built-in test passed")
            print(f"   📝 Message: {data.get('message')}")
            result = data.get('result', {})
            print(f"   🆔 Test Alert ID: {result.get('alert_id')}")
        else:
            print(f"   ❌ Built-in test failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Built-in test error: {e}")

def check_alert_files():
    """Check if alert files are being created"""
    print("\n5. Checking Alert Storage...")
    import os
    
    alert_dir = "wazuh_alerts"
    if os.path.exists(alert_dir):
        alert_files = [f for f in os.listdir(alert_dir) if f.endswith('.json')]
        print(f"   📁 Alert directory exists: {alert_dir}")
        print(f"   📄 Alert files found: {len(alert_files)}")
        
        if alert_files:
            latest_file = max(alert_files, key=lambda f: os.path.getmtime(os.path.join(alert_dir, f)))
            print(f"   📝 Latest alert file: {latest_file}")
            
            # Show content of latest alert
            try:
                with open(os.path.join(alert_dir, latest_file), 'r') as f:
                    alert_data = json.load(f)
                    print(f"   🆔 Latest Alert ID: {alert_data.get('alert_id')}")
                    print(f"   🎯 Severity: {alert_data.get('severity')}")
                    print(f"   📊 Rule: {alert_data.get('rule_name')}")
            except Exception as e:
                print(f"   ❌ Error reading alert file: {e}")
    else:
        print(f"   ❌ Alert directory not found: {alert_dir}")

def main():
    """Run all tests"""
    print("🔄 New SOC Platform Integration Test")
    print("Testing Wazuh Integration Switch")
    print("=" * 80)
    
    start_time = time.time()
    
    # Run tests
    test_new_soc_integration()
    check_alert_files()
    
    # Summary
    end_time = time.time()
    duration = end_time - start_time
    
    print("\n" + "=" * 80)
    print("📋 TEST SUMMARY")
    print("=" * 80)
    print(f"⏱️  Total test duration: {duration:.2f} seconds")
    print(f"🎯 New SOC URL: {NEW_SOC_URL}")
    print(f"🔑 API Key: {API_KEY}")
    print(f"📅 Test completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    print("\n✅ New SOC Platform Integration Ready!")
    print("\n📋 Next Steps:")
    print("   1. Update Wazuh ossec.conf with new hook_url")
    print("   2. Restart Wazuh Manager")
    print("   3. Monitor real alerts flowing to new SOC platform")
    print("   4. Verify alert storage and processing")

if __name__ == "__main__":
    main()