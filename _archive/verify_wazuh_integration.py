#!/usr/bin/env python3
"""
Verify Wazuh Integration Setup
Check if Wazuh Manager can communicate with SOC Platform
"""
import requests
import json
import time
from datetime import datetime

def verify_wazuh_integration():
    """Comprehensive verification of Wazuh integration"""
    
    print("🔍 Verifying Wazuh Integration Setup")
    print("=" * 60)
    
    soc_platform_url = "http://192.168.3.48:5000"
    
    # 1. Test SOC Platform connectivity
    print("\n1. Testing SOC Platform Connectivity")
    print("-" * 40)
    try:
        response = requests.get(f"{soc_platform_url}/api/wazuh/config", timeout=10)
        if response.status_code == 200:
            config = response.json()
            print("   ✅ SOC Platform is reachable")
            print(f"   📋 Webhook URL: {config['config']['webhook_url']}")
            print(f"   📋 Min Rule Level: {config['config']['min_rule_level']}")
            print(f"   📋 Authentication: {config['config']['authentication']}")
        else:
            print(f"   ❌ SOC Platform error: {response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ Cannot reach SOC Platform: {e}")
        return False
    
    # 2. Test webhook endpoint
    print("\n2. Testing Webhook Endpoint")
    print("-" * 40)
    try:
        test_data = {"test": "connectivity", "timestamp": datetime.utcnow().isoformat()}
        response = requests.post(f"{soc_platform_url}/api/wazuh/webhook/test", 
                               json=test_data, timeout=10)
        if response.status_code == 200:
            result = response.json()
            print("   ✅ Webhook endpoint is working")
            print(f"   📋 Message: {result['message']}")
        else:
            print(f"   ❌ Webhook test failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Webhook test error: {e}")
    
    # 3. Send test alert (simulating Wazuh)
    print("\n3. Sending Test Alert (Simulating Wazuh)")
    print("-" * 40)
    
    test_alert = {
        "rule": {
            "level": 10,
            "description": "Integration Test Alert - SSH Authentication Failure",
            "id": "5716",
            "groups": ["authentication_failure", "sshd"]
        },
        "agent": {
            "id": "001",
            "name": "test-server",
            "ip": "192.168.3.48"
        },
        "data": {
            "srcip": "192.168.1.100",
            "srcport": "45123",
            "dstuser": "root",
            "protocol": "ssh"
        },
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "full_log": f"{datetime.now().strftime('%b %d %H:%M:%S')} test-server sshd[12345]: Failed password for root from 192.168.1.100 port 45123 ssh2",
        "decoder": {"name": "sshd"},
        "location": "/var/log/auth.log",
        "manager": {"name": "wazuh-manager"}
    }
    
    try:
        response = requests.post(f"{soc_platform_url}/api/wazuh/webhook", 
                               json=test_alert, timeout=10)
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                print("   ✅ Test alert processed successfully")
                print(f"   📋 Alert ID: {result.get('alert_id')}")
                print(f"   📋 Severity: {result.get('severity')}")
                print(f"   📋 Message: {result.get('message')}")
                
                # Store alert ID for verification
                test_alert_id = result.get('alert_id')
                
                # 4. Verify alert appears in triage queue
                print("\n4. Verifying Alert in Triage Queue")
                print("-" * 40)
                time.sleep(2)  # Give system time to process
                
                alerts_response = requests.get(f"{soc_platform_url}/api/alerts?page=1&page_size=10")
                if alerts_response.status_code == 200:
                    alerts_data = alerts_response.json()
                    alerts = alerts_data.get('alerts', [])
                    
                    found_alert = None
                    for alert in alerts:
                        if alert.get('alert_id') == test_alert_id:
                            found_alert = alert
                            break
                    
                    if found_alert:
                        print("   ✅ Test alert found in triage queue")
                        print(f"   📋 Rule: {found_alert.get('rule_name')}")
                        print(f"   📋 Severity: {found_alert.get('severity')}")
                        print(f"   📋 Source IP: {found_alert.get('source_ip')}")
                        print(f"   📋 Target Host: {found_alert.get('target_host')}")
                    else:
                        print("   ⚠️  Test alert not found in triage queue")
                        print(f"   📋 Available alerts: {len(alerts)}")
                        if alerts:
                            print("   📋 Recent alerts:")
                            for alert in alerts[:3]:
                                print(f"      - {alert.get('alert_id')} - {alert.get('rule_name', 'N/A')}")
                else:
                    print(f"   ❌ Failed to check triage queue: {alerts_response.status_code}")
                    
            else:
                print(f"   ❌ Test alert processing failed: {result.get('error')}")
        else:
            print(f"   ❌ Test alert failed: {response.status_code}")
            print(f"   📄 Response: {response.text[:200]}")
    except Exception as e:
        print(f"   ❌ Test alert error: {e}")
    
    # 5. Check integration statistics
    print("\n5. Checking Integration Statistics")
    print("-" * 40)
    try:
        response = requests.get(f"{soc_platform_url}/api/wazuh/stats")
        if response.status_code == 200:
            stats = response.json()
            if stats.get('success'):
                stats_data = stats['stats']
                print("   ✅ Integration statistics available")
                print(f"   📊 Total alerts processed: {stats_data.get('total_alerts', 0)}")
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
        print(f"   ❌ Statistics error: {e}")
    
    print("\n" + "=" * 60)
    print("🎯 Integration Verification Complete")
    
    print("\n📋 NEXT STEPS:")
    print("   1. Check Wazuh Manager logs: sudo tail -f /var/ossec/logs/integrations.log")
    print("   2. Monitor SOC Platform for real alerts")
    print("   3. Test with actual security events")
    print("   4. Configure false positive patterns as needed")
    
    print("\n🔧 TROUBLESHOOTING:")
    print("   • If no alerts appear, check Wazuh rule levels (must be ≥ 7)")
    print("   • Verify network connectivity between Wazuh and SOC Platform")
    print("   • Check API key matches in both configurations")
    print("   • Monitor /var/ossec/logs/ossec.log for integration errors")

if __name__ == "__main__":
    verify_wazuh_integration()