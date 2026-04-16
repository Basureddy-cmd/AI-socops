#!/usr/bin/env python3
"""
Quick test script for Wazuh webhook integration
"""
import requests
import json
from datetime import datetime

# Configuration - Update these
WEBHOOK_URL = "http://localhost:5000/api/wazuh/webhook"
API_KEY = "my-secure-api-key-2024"  # Must match your webhook API

def test_webhook():
    """Test the webhook with a sample alert"""
    print("🧪 Testing Wazuh Webhook Integration")
    print("=" * 50)
    
    # Sample Wazuh alert (similar to what Wazuh sends)
    test_alert = {
        "rule": {
            "id": 5716,
            "level": 12,
            "description": "SSH brute force attack detected",
            "groups": ["authentication_failed", "sshd"],
            "mitre": {
                "tactic": ["Credential Access"],
                "id": ["T1110"]
            }
        },
        "agent": {
            "id": "001",
            "name": "web-server-01"
        },
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "data": {
            "srcip": "192.168.1.100",
            "dstip": "192.168.1.50",
            "srcport": "45123",
            "dstport": "22"
        },
        "full_log": "Mar 12 13:00:00 web-server-01 sshd[1234]: Failed password for root from 192.168.1.100 port 45123 ssh2",
        "location": "/var/log/auth.log",
        "decoder": {
            "name": "sshd"
        }
    }
    
    headers = {
        "X-API-Key": API_KEY,
        "Content-Type": "application/json"
    }
    
    try:
        print(f"📡 Sending test alert to: {WEBHOOK_URL}")
        print(f"🔑 Using API Key: {API_KEY}")
        
        response = requests.post(WEBHOOK_URL, json=test_alert, headers=headers, timeout=10)
        
        print(f"\n📊 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Test PASSED!")
            print(f"   Alert ID: {result.get('alert_id')}")
            print(f"   Severity: {result.get('severity')}")
            print(f"   Rule Level: {result.get('rule_level')}")
            print(f"   Message: {result.get('message')}")
        else:
            print("❌ Test FAILED!")
            print(f"   Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection Error!")
        print("   Make sure the webhook API is running:")
        print("   python3 minimal_wazuh_webhook.py")
    except Exception as e:
        print(f"❌ Test Error: {e}")

def test_health_check():
    """Test the health check endpoint"""
    try:
        health_url = WEBHOOK_URL.replace('/api/wazuh/webhook', '/health')
        response = requests.get(health_url, timeout=5)
        
        if response.status_code == 200:
            print("✅ Health Check: PASSED")
        else:
            print(f"❌ Health Check: FAILED ({response.status_code})")
            
    except Exception as e:
        print(f"❌ Health Check Error: {e}")

def test_stats():
    """Test the stats endpoint"""
    try:
        stats_url = WEBHOOK_URL.replace('/webhook', '/stats')
        response = requests.get(stats_url, timeout=5)
        
        if response.status_code == 200:
            stats = response.json().get('stats', {})
            print("📊 Integration Stats:")
            print(f"   Total Alerts: {stats.get('total_alerts', 0)}")
            print(f"   Integration Active: {stats.get('integration_active', False)}")
            print(f"   Storage Directory: {stats.get('storage_directory', 'Unknown')}")
        else:
            print(f"❌ Stats Error: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Stats Error: {e}")

def main():
    """Run all tests"""
    print("🚀 Wazuh Integration Test Suite")
    print("=" * 60)
    
    # Test 1: Health Check
    print("\n1. Health Check Test")
    test_health_check()
    
    # Test 2: Stats Check
    print("\n2. Stats Check")
    test_stats()
    
    # Test 3: Webhook Test
    print("\n3. Webhook Test")
    test_webhook()
    
    print("\n" + "=" * 60)
    print("🏁 Test Complete!")
    print("\nNext Steps:")
    print("1. If tests pass, update Wazuh ossec.conf with your webhook URL")
    print("2. Restart Wazuh Manager: sudo systemctl restart wazuh-manager")
    print("3. Monitor real alerts: python3 alert_reader.py")

if __name__ == "__main__":
    main()