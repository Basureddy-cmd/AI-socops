#!/usr/bin/env python3
"""
Check if we're getting LIVE real-time data from Wazuh
"""
import requests
import json
from datetime import datetime, timedelta

def check_alert_timestamps():
    """Check if alerts are recent/live"""
    try:
        print("🔍 Checking Alert Timestamps for Live Data...")
        
        # Get recent alerts
        response = requests.get("http://localhost:5000/api/alerts?page=1&page_size=20", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            alerts = data.get('alerts', [])
            
            if not alerts:
                print("❌ No alerts found")
                return
            
            print(f"📊 Found {len(alerts)} alerts")
            
            # Check timestamps
            now = datetime.utcnow()
            recent_alerts = []
            
            for alert in alerts[:10]:  # Check first 10
                timestamp_str = alert.get('timestamp', '')
                alert_id = alert.get('alert_id', 'Unknown')
                rule_name = alert.get('rule_name', 'Unknown')
                
                try:
                    # Parse timestamp
                    if 'T' in timestamp_str:
                        timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00')).replace(tzinfo=None)
                    else:
                        continue
                    
                    # Calculate age
                    age = now - timestamp
                    age_minutes = age.total_seconds() / 60
                    age_hours = age_minutes / 60
                    
                    if age_minutes < 60:
                        age_str = f"{age_minutes:.1f} minutes ago"
                        is_recent = True
                    elif age_hours < 24:
                        age_str = f"{age_hours:.1f} hours ago"
                        is_recent = age_hours < 2  # Consider < 2 hours as recent
                    else:
                        age_str = f"{age.days} days ago"
                        is_recent = False
                    
                    status = "🟢 LIVE" if is_recent else "🔴 OLD"
                    
                    print(f"   {status} {alert_id}")
                    print(f"      📅 {timestamp_str}")
                    print(f"      ⏰ {age_str}")
                    print(f"      📝 {rule_name[:50]}...")
                    
                    if is_recent:
                        recent_alerts.append(alert)
                        
                except Exception as e:
                    print(f"   ❌ Error parsing timestamp for {alert_id}: {e}")
            
            # Summary
            print(f"\n📊 SUMMARY:")
            print(f"   Total alerts checked: {len(alerts)}")
            print(f"   Recent alerts (< 2 hours): {len(recent_alerts)}")
            
            if recent_alerts:
                print(f"   ✅ YOU HAVE LIVE DATA! {len(recent_alerts)} recent alerts")
            else:
                print(f"   ❌ NO LIVE DATA - All alerts are old")
                
        else:
            print(f"❌ API Error: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

def check_wazuh_connection():
    """Check if Wazuh connection is live"""
    try:
        print(f"\n🔍 Checking Wazuh Connection Status...")
        
        # Check ingestion service
        response = requests.get("http://localhost:5000/api/dashboard/overview?hours=1", timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            dashboard_data = data.get('data', {})
            
            total_alerts = dashboard_data.get('total_alerts', 0)
            print(f"📊 Alerts in last 1 hour: {total_alerts}")
            
            if total_alerts > 0:
                print(f"✅ LIVE CONNECTION - Getting alerts in real-time")
            else:
                print(f"⚠️  NO NEW ALERTS in last hour (could be normal)")
                
            # Check data sources
            data_sources = dashboard_data.get('data_sources', [])
            print(f"📡 Data sources: {data_sources}")
            
        else:
            print(f"❌ Dashboard API Error: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error checking Wazuh connection: {e}")

def test_live_alert_generation():
    """Test if we can generate a live alert"""
    try:
        print(f"\n🧪 Testing Live Alert Generation...")
        print("This will send a test alert to see if the system responds in real-time")
        
        # Send test alert via webhook
        test_alert = {
            "rule": {
                "id": 9999,
                "level": 10,
                "description": "LIVE TEST - Real-time connectivity check"
            },
            "agent": {
                "id": "999",
                "name": "live-test-agent"
            },
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "data": {
                "srcip": "127.0.0.1",
                "test": "live_connectivity"
            }
        }
        
        headers = {
            "X-API-Key": "my-secure-api-key-2024",
            "Content-Type": "application/json"
        }
        
        print("📡 Sending live test alert...")
        response = requests.post(
            "http://localhost:5000/api/wazuh/webhook",
            json=test_alert,
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Live test alert sent successfully!")
            print(f"   Alert ID: {result.get('alert_id')}")
            print(f"   This proves the webhook is LIVE and working")
        else:
            print(f"❌ Test alert failed: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error testing live alert: {e}")

def main():
    """Main check function"""
    print("🔍 SOC Platform - LIVE DATA CHECK")
    print("=" * 60)
    print("Checking if you're getting real-time/live data from Wazuh...")
    
    check_alert_timestamps()
    check_wazuh_connection()
    test_live_alert_generation()
    
    print(f"\n" + "=" * 60)
    print("📋 CONCLUSION:")
    print("If you see recent alerts (< 2 hours old) and the test alert works,")
    print("then you ARE getting LIVE real-time data from Wazuh!")
    print("If all alerts are old (days/weeks), then it's historical data only.")

if __name__ == "__main__":
    main()