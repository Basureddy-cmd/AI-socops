#!/usr/bin/env python3
"""
Test Wazuh Integration API
Verify that the Wazuh webhook integration is working correctly
"""
import requests
import json
import time
from datetime import datetime

def test_wazuh_integration():
    """Test the complete Wazuh integration workflow"""
    
    print("🔧 Testing Wazuh Integration API")
    print("=" * 60)
    
    base_url = "http://localhost:5000/api/wazuh"
    
    # 1. Test configuration endpoint
    print("\n1. Testing Configuration Endpoint")
    print("-" * 40)
    try:
        response = requests.get(f"{base_url}/config")
        if response.status_code == 200:
            config = response.json()
            print("   ✅ Configuration endpoint working")
            print(f"   📋 Webhook URL: {config['config']['webhook_url']}")
            print(f"   📋 Min Rule Level: {config['config']['min_rule_level']}")
            print(f"   📋 Authentication: {config['config']['authentication']}")
        else:
            print(f"   ❌ Configuration endpoint failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 2. Test webhook connectivity
    print("\n2. Testing Webhook Connectivity")
    print("-" * 40)
    try:
        test_data = {
            "test": "webhook connectivity",
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
        
        response = requests.post(f"{base_url}/webhook/test", json=test_data)
        if response.status_code == 200:
            result = response.json()
            print("   ✅ Webhook test successful")
            print(f"   📋 Message: {result['message']}")
            print(f"   📋 Data received: {result['received_data']['alert_received']}")
        else:
            print(f"   ❌ Webhook test failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 3. Test alert processing with low-priority alert (should be skipped)
    print("\n3. Testing Low-Priority Alert (Should Skip)")
    print("-" * 40)
    try:
        low_priority_alert = {
            "rule": {
                "level": 3,
                "description": "Low priority test alert",
                "id": "100001",
                "groups": ["test"]
            },
            "agent": {
                "id": "001",
                "name": "test-agent"
            },
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "full_log": "Test log entry - low priority"
        }
        
        response = requests.post(f"{base_url}/webhook", json=low_priority_alert)
        if response.status_code == 200:
            result = response.json()
            if result.get('skipped'):
                print("   ✅ Low-priority alert correctly skipped")
                print(f"   📋 Reason: {result['reason']}")
            else:
                print("   ⚠️  Low-priority alert was not skipped")
        else:
            print(f"   ❌ Low-priority alert test failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 4. Test alert processing with high-priority alert
    print("\n4. Testing High-Priority Alert Processing")
    print("-" * 40)
    try:
        high_priority_alert = {
            "rule": {
                "level": 10,
                "description": "SSH brute force attack detected",
                "id": "5716",
                "groups": ["authentication_failure", "sshd"],
                "mitre": {
                    "tactic": ["Credential Access"],
                    "id": ["T1110"]
                }
            },
            "agent": {
                "id": "001",
                "name": "web-server-01",
                "ip": "10.0.0.50"
            },
            "data": {
                "srcip": "192.168.1.100",
                "srcport": "45123",
                "dstuser": "root",
                "protocol": "ssh"
            },
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "full_log": "Mar 12 06:45:00 web-server-01 sshd[12345]: Failed password for root from 192.168.1.100 port 45123 ssh2",
            "decoder": {
                "name": "sshd"
            },
            "location": "/var/log/auth.log",
            "manager": {
                "name": "wazuh-manager"
            }
        }
        
        response = requests.post(f"{base_url}/webhook", json=high_priority_alert)
        if response.status_code == 200:
            result = response.json()
            if result.get('success') and not result.get('skipped'):
                print("   ✅ High-priority alert processed successfully")
                print(f"   📋 Alert ID: {result['alert_id']}")
                print(f"   📋 Severity: {result['severity']}")
                print(f"   📋 Rule Level: {result['rule_level']}")
                print(f"   📋 Message: {result['message']}")
                
                # Store alert ID for later verification
                alert_id = result['alert_id']
                
                # 5. Verify alert appears in triage queue
                print("\n5. Verifying Alert in Triage Queue")
                print("-" * 40)
                time.sleep(1)  # Give system time to process
                
                alerts_response = requests.get("http://localhost:5000/api/alerts?page=1&page_size=10")
                if alerts_response.status_code == 200:
                    alerts_data = alerts_response.json()
                    alerts = alerts_data.get('alerts', [])
                    
                    found_alert = None
                    for alert in alerts:
                        if alert.get('alert_id') == alert_id:
                            found_alert = alert
                            break
                    
                    if found_alert:
                        print("   ✅ Alert found in triage queue")
                        print(f"   📋 Rule: {found_alert.get('rule_name')}")
                        print(f"   📋 Severity: {found_alert.get('severity')}")
                        print(f"   📋 Source IP: {found_alert.get('source_ip')}")
                    else:
                        print("   ⚠️  Alert not found in triage queue")
                        print(f"   📋 Available alerts: {len(alerts)}")
                else:
                    print(f"   ❌ Failed to check triage queue: {alerts_response.status_code}")
                
            else:
                print("   ❌ High-priority alert processing failed")
                print(f"   📋 Response: {result}")
        else:
            print(f"   ❌ High-priority alert test failed: {response.status_code}")
            print(f"   📋 Response: {response.text}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 6. Test integration statistics
    print("\n6. Testing Integration Statistics")
    print("-" * 40)
    try:
        response = requests.get(f"{base_url}/stats")
        if response.status_code == 200:
            stats = response.json()
            if stats.get('success'):
                stats_data = stats['stats']
                print("   ✅ Integration statistics available")
                print(f"   📊 Total alerts: {stats_data.get('total_alerts', 0)}")
                print(f"   📊 Integration active: {stats_data.get('integration_active', False)}")
                
                severity_stats = stats_data.get('alerts_by_severity', {})
                print(f"   📊 By severity: Critical={severity_stats.get('Critical', 0)}, High={severity_stats.get('High', 0)}")
                
                if stats_data.get('last_alert'):
                    last_alert = stats_data['last_alert']
                    print(f"   📊 Last alert: {last_alert.get('alert_id')} ({last_alert.get('severity')})")
            else:
                print("   ❌ Statistics retrieval failed")
        else:
            print(f"   ❌ Statistics endpoint failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # 7. Test malformed alert handling
    print("\n7. Testing Malformed Alert Handling")
    print("-" * 40)
    try:
        malformed_alert = {
            "invalid": "alert structure",
            "missing": "required fields"
        }
        
        response = requests.post(f"{base_url}/webhook", json=malformed_alert)
        if response.status_code == 400:
            print("   ✅ Malformed alert correctly rejected")
        else:
            print(f"   ⚠️  Unexpected response for malformed alert: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n" + "=" * 60)
    print("🎯 Wazuh Integration Test Complete")
    
    print("\n✅ INTEGRATION FEATURES TESTED:")
    print("   1. Configuration endpoint - provides setup information")
    print("   2. Webhook connectivity - accepts incoming alerts")
    print("   3. Alert filtering - skips low-priority alerts")
    print("   4. Alert processing - converts Wazuh format to SOC format")
    print("   5. Triage integration - alerts appear in SOC queue")
    print("   6. Statistics tracking - monitors integration health")
    print("   7. Error handling - rejects malformed requests")
    
    print("\n📋 NEXT STEPS:")
    print("   1. Configure Wazuh Manager with integration script")
    print("   2. Set up webhook secret for production security")
    print("   3. Adjust MIN_RULE_LEVEL based on alert volume")
    print("   4. Monitor integration statistics regularly")
    print("   5. Train false positive patterns to reduce noise")

if __name__ == "__main__":
    test_wazuh_integration()