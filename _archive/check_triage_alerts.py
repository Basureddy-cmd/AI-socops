#!/usr/bin/env python3
"""
Check why Wazuh alerts aren't appearing in triage queue
"""
import requests
import json

def check_triage_api():
    """Check the triage API response"""
    try:
        print("🔍 Checking Alert Triage API...")
        
        # Check alerts API
        response = requests.get("http://localhost:5000/api/alerts?page=1&page_size=10", timeout=10)
        
        print(f"📊 API Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            alerts = data.get('alerts', [])
            pagination = data.get('pagination', {})
            
            print(f"✅ API Response Success")
            print(f"📋 Alerts returned: {len(alerts)}")
            print(f"📊 Total count: {pagination.get('total_count', 0)}")
            print(f"📄 Total pages: {pagination.get('total_pages', 0)}")
            
            if alerts:
                print(f"\n📝 Sample Alert:")
                sample = alerts[0]
                print(f"   ID: {sample.get('alert_id', 'Unknown')}")
                print(f"   Rule: {sample.get('rule_name', 'Unknown')}")
                print(f"   Severity: {sample.get('severity', 'Unknown')}")
                print(f"   Status: {sample.get('status', 'Unknown')}")
            else:
                print(f"\n❌ No alerts in triage queue")
                print(f"   This means alerts are not being added to the triage system")
        else:
            print(f"❌ API Error: {response.status_code}")
            print(f"   Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error checking API: {e}")

def check_wazuh_webhook_logs():
    """Check if webhook is receiving alerts"""
    try:
        print(f"\n🔍 Checking Wazuh Integration Stats...")
        
        response = requests.get("http://localhost:5000/api/wazuh/stats", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            stats = data.get('stats', {})
            
            print(f"✅ Wazuh Integration Active: {stats.get('integration_active', False)}")
            print(f"📨 Total alerts received: {stats.get('total_alerts_received', 0)}")
            print(f"✅ Alerts processed: {stats.get('alerts_processed_successfully', 0)}")
            print(f"⏰ Last alert: {stats.get('last_alert_received', 'Never')}")
        else:
            print(f"❌ Wazuh stats error: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error checking Wazuh stats: {e}")

def main():
    """Main check function"""
    print("🔍 SOC Platform - Alert Triage Diagnostic")
    print("=" * 60)
    
    check_triage_api()
    check_wazuh_webhook_logs()
    
    print(f"\n" + "=" * 60)
    print("📋 DIAGNOSIS:")
    print("If Wazuh stats show alerts received but triage API shows 0 alerts,")
    print("then the webhook alerts are not being integrated into the triage system.")
    print("The alerts are stored as files but not in the main alert database.")

if __name__ == "__main__":
    main()