#!/usr/bin/env python3
"""
Monitor Wazuh alerts in real-time
Shows alerts as they arrive from Wazuh
"""
import json
import os
import time
from datetime import datetime
import glob

ALERT_DIR = "backend/wazuh_alerts"

def get_latest_alerts(limit=5):
    """Get the most recent alerts"""
    try:
        alert_files = glob.glob(os.path.join(ALERT_DIR, "*.json"))
        if not alert_files:
            return []
        
        # Sort by modification time (newest first)
        alert_files.sort(key=os.path.getmtime, reverse=True)
        
        alerts = []
        for filepath in alert_files[:limit]:
            try:
                with open(filepath, 'r') as f:
                    alert = json.load(f)
                    alerts.append(alert)
            except Exception as e:
                print(f"Error reading {filepath}: {e}")
        
        return alerts
    except Exception as e:
        print(f"Error getting alerts: {e}")
        return []

def display_alert_summary(alert):
    """Display a concise alert summary"""
    alert_id = alert.get('alert_id', 'Unknown')
    timestamp = alert.get('timestamp', 'Unknown')
    severity = alert.get('severity', 'Unknown')
    rule_name = alert.get('rule_name', 'Unknown')
    source_ip = alert.get('source_ip', 'Unknown')
    target_host = alert.get('target_host', 'Unknown')
    
    print(f"🚨 {alert_id}")
    print(f"   ⏰ {timestamp}")
    print(f"   🎯 {severity} - {rule_name}")
    print(f"   🌐 {source_ip} → {target_host}")

def monitor_alerts():
    """Monitor alerts in real-time"""
    print("🔍 Monitoring Wazuh Alerts - Real-time")
    print("=" * 60)
    print("Press Ctrl+C to stop monitoring\n")
    
    last_count = 0
    
    try:
        while True:
            # Check current alert count
            alert_files = glob.glob(os.path.join(ALERT_DIR, "*.json"))
            current_count = len(alert_files)
            
            if current_count > last_count:
                # New alerts arrived
                new_alerts = current_count - last_count
                print(f"\n🆕 {new_alerts} new alert(s) detected!")
                
                # Show latest alerts
                latest_alerts = get_latest_alerts(new_alerts)
                for alert in latest_alerts:
                    display_alert_summary(alert)
                
                last_count = current_count
            
            # Show current status
            print(f"\r📊 Total alerts: {current_count} | Last check: {datetime.now().strftime('%H:%M:%S')}", end="", flush=True)
            
            time.sleep(2)  # Check every 2 seconds
            
    except KeyboardInterrupt:
        print(f"\n\n🛑 Monitoring stopped")
        print(f"📊 Final count: {last_count} alerts received")

def show_current_status():
    """Show current alert status"""
    print("📊 Current Wazuh Integration Status")
    print("=" * 50)
    
    alerts = get_latest_alerts(10)
    
    if not alerts:
        print("❌ No alerts found")
        print(f"📁 Check directory: {os.path.abspath(ALERT_DIR)}")
        return
    
    print(f"✅ {len(alerts)} recent alerts found")
    print(f"📁 Storage: {os.path.abspath(ALERT_DIR)}")
    
    # Show severity breakdown
    severity_count = {}
    for alert in alerts:
        severity = alert.get('severity', 'Unknown')
        severity_count[severity] = severity_count.get(severity, 0) + 1
    
    print(f"\n🎯 Severity Breakdown:")
    for severity, count in severity_count.items():
        print(f"   {severity}: {count}")
    
    print(f"\n📋 Recent Alerts:")
    for i, alert in enumerate(alerts[:5], 1):
        print(f"\n{i}. {alert.get('alert_id', 'Unknown')}")
        print(f"   🕐 {alert.get('timestamp', 'Unknown')}")
        print(f"   🎯 {alert.get('severity', 'Unknown')} - {alert.get('rule_name', 'Unknown')}")
        if alert.get('source_ip'):
            print(f"   🌐 {alert.get('source_ip')} → {alert.get('target_host', 'Unknown')}")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "monitor":
        monitor_alerts()
    else:
        show_current_status()
        print(f"\n💡 To monitor in real-time: python {sys.argv[0]} monitor")