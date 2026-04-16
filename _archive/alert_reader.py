#!/usr/bin/env python3
"""
Simple Alert Reader for New SOC Platform
Read and display alerts received from Wazuh
"""
import json
import os
from datetime import datetime
import glob

ALERT_STORAGE_DIR = "alerts"

def list_alerts(limit=10):
    """List recent alerts"""
    try:
        # Get all alert files
        alert_files = glob.glob(os.path.join(ALERT_STORAGE_DIR, "*.json"))
        
        if not alert_files:
            print("No alerts found")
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
        print(f"Error listing alerts: {e}")
        return []

def display_alerts(alerts):
    """Display alerts in a readable format"""
    if not alerts:
        print("No alerts to display")
        return
    
    print(f"\n📋 Recent Alerts ({len(alerts)} found)")
    print("=" * 80)
    
    for i, alert in enumerate(alerts, 1):
        print(f"\n{i}. Alert ID: {alert.get('alert_id', 'Unknown')}")
        print(f"   🕐 Time: {alert.get('timestamp', 'Unknown')}")
        print(f"   🎯 Severity: {alert.get('severity', 'Unknown')}")
        print(f"   📊 Rule Level: {alert.get('rule_level', 'Unknown')}")
        print(f"   📝 Rule: {alert.get('rule_name', 'Unknown')}")
        print(f"   🖥️  Agent: {alert.get('agent_name', 'Unknown')}")
        
        if alert.get('source_ip'):
            print(f"   🌐 Source IP: {alert.get('source_ip')}")
        
        if alert.get('mitre_tactics'):
            tactics = alert.get('mitre_tactics', [])
            if tactics:
                print(f"   🎯 MITRE Tactics: {', '.join(tactics)}")

def get_alert_stats():
    """Get basic statistics"""
    try:
        alert_files = glob.glob(os.path.join(ALERT_STORAGE_DIR, "*.json"))
        
        if not alert_files:
            return {
                'total_alerts': 0,
                'latest_alert': None,
                'severity_counts': {}
            }
        
        # Count by severity
        severity_counts = {'critical': 0, 'high': 0, 'medium': 0, 'low': 0}
        latest_time = None
        
        for filepath in alert_files:
            try:
                with open(filepath, 'r') as f:
                    alert = json.load(f)
                    
                    # Count severity
                    severity = alert.get('severity', 'unknown')
                    if severity in severity_counts:
                        severity_counts[severity] += 1
                    
                    # Track latest
                    alert_time = alert.get('timestamp')
                    if alert_time and (not latest_time or alert_time > latest_time):
                        latest_time = alert_time
                        
            except Exception:
                continue
        
        return {
            'total_alerts': len(alert_files),
            'latest_alert': latest_time,
            'severity_counts': severity_counts
        }
        
    except Exception as e:
        print(f"Error getting stats: {e}")
        return {}

def main():
    """Main function"""
    print("🔍 SOC Platform - Alert Reader")
    print("=" * 50)
    
    # Check if alerts directory exists
    if not os.path.exists(ALERT_STORAGE_DIR):
        print(f"❌ Alert directory not found: {ALERT_STORAGE_DIR}")
        print("Make sure the webhook API has been running and receiving alerts.")
        return
    
    # Get statistics
    stats = get_alert_stats()
    print(f"\n📊 Alert Statistics:")
    print(f"   Total Alerts: {stats.get('total_alerts', 0)}")
    print(f"   Latest Alert: {stats.get('latest_alert', 'None')}")
    
    severity_counts = stats.get('severity_counts', {})
    if any(severity_counts.values()):
        print(f"   Severity Breakdown:")
        for severity, count in severity_counts.items():
            if count > 0:
                print(f"     {severity.title()}: {count}")
    
    # List recent alerts
    alerts = list_alerts(10)
    display_alerts(alerts)
    
    print(f"\n💾 Alert files stored in: {os.path.abspath(ALERT_STORAGE_DIR)}/")

if __name__ == "__main__":
    main()