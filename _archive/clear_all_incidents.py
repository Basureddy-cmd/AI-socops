#!/usr/bin/env python3
"""
Clear All Test Incidents
Safely removes all existing incidents, alerts, and related test data from the database
"""

import sqlite3
import os
import json
import glob
from datetime import datetime

def clear_database_incidents():
    """Clear all incidents from SQLite database"""
    
    print("🗑️  Clearing Database Incidents...")
    
    db_path = "backend/soc_intelligence.db"
    
    if not os.path.exists(db_path):
        print("❌ Database not found at backend/soc_intelligence.db")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get count before deletion
        cursor.execute("SELECT COUNT(*) FROM incidents")
        incident_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM alerts")
        alert_count = cursor.fetchone()[0]
        
        print(f"📊 Found {incident_count} incidents and {alert_count} alerts")
        
        if incident_count == 0 and alert_count == 0:
            print("✅ Database is already clean")
            conn.close()
            return True
        
        # Clear all incident-related tables
        tables_to_clear = [
            'incident_notes',
            'incident_tags', 
            'incident_timeline',
            'incident_response_actions',
            'incident_playbook_executions',
            'alert_timeline',
            'alert_notes',
            'alerts',
            'incidents'
        ]
        
        cleared_tables = []
        
        for table in tables_to_clear:
            try:
                cursor.execute(f"DELETE FROM {table}")
                rows_deleted = cursor.rowcount
                if rows_deleted > 0:
                    cleared_tables.append(f"{table}: {rows_deleted} rows")
                    print(f"  ✅ Cleared {table}: {rows_deleted} rows")
            except sqlite3.OperationalError as e:
                if "no such table" not in str(e):
                    print(f"  ⚠️  Error clearing {table}: {str(e)}")
        
        # Reset auto-increment counters
        reset_tables = ['incidents', 'alerts']
        for table in reset_tables:
            try:
                cursor.execute(f"DELETE FROM sqlite_sequence WHERE name='{table}'")
            except sqlite3.OperationalError:
                pass  # Table might not exist in sqlite_sequence
        
        conn.commit()
        conn.close()
        
        print(f"✅ Database cleared successfully!")
        print(f"   Tables cleared: {len(cleared_tables)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error clearing database: {str(e)}")
        return False

def clear_file_based_alerts():
    """Clear file-based alert storage"""
    
    print("\n🗑️  Clearing File-Based Alerts...")
    
    # Clear Wazuh alerts directory
    wazuh_alerts_dir = "backend/wazuh_alerts"
    if os.path.exists(wazuh_alerts_dir):
        alert_files = glob.glob(os.path.join(wazuh_alerts_dir, "*.json"))
        
        if alert_files:
            print(f"📊 Found {len(alert_files)} Wazuh alert files")
            
            for alert_file in alert_files:
                try:
                    os.remove(alert_file)
                    print(f"  ✅ Removed {os.path.basename(alert_file)}")
                except Exception as e:
                    print(f"  ❌ Error removing {alert_file}: {str(e)}")
        else:
            print("✅ No Wazuh alert files to remove")
    else:
        print("✅ Wazuh alerts directory doesn't exist")
    
    # Clear alerts directory if it exists
    alerts_dir = "alerts"
    if os.path.exists(alerts_dir):
        alert_files = glob.glob(os.path.join(alerts_dir, "*.json"))
        
        if alert_files:
            print(f"📊 Found {len(alert_files)} alert files in alerts/")
            
            for alert_file in alert_files:
                try:
                    os.remove(alert_file)
                    print(f"  ✅ Removed {os.path.basename(alert_file)}")
                except Exception as e:
                    print(f"  ❌ Error removing {alert_file}: {str(e)}")
        else:
            print("✅ No alert files to remove from alerts/")
    else:
        print("✅ Alerts directory doesn't exist")

def clear_integration_stats():
    """Clear integration statistics"""
    
    print("\n🗑️  Clearing Integration Statistics...")
    
    stats_files = [
        "backend/wazuh_integration_stats.json",
        "wazuh_integration_stats.json"
    ]
    
    for stats_file in stats_files:
        if os.path.exists(stats_file):
            try:
                # Reset stats instead of deleting
                reset_stats = {
                    'total_alerts': 0,
                    'alerts_by_severity': {'Critical': 0, 'High': 0, 'Medium': 0, 'Low': 0},
                    'alerts_by_rule': {},
                    'last_alert': None,
                    'first_alert': None
                }
                
                with open(stats_file, 'w') as f:
                    json.dump(reset_stats, f, indent=2)
                
                print(f"  ✅ Reset {stats_file}")
                
            except Exception as e:
                print(f"  ❌ Error resetting {stats_file}: {str(e)}")
        else:
            print(f"  ✅ {stats_file} doesn't exist")

def clear_alert_read_status():
    """Clear alert read status tracking"""
    
    print("\n🗑️  Clearing Alert Read Status...")
    
    status_file = "backend/alert_read_status.json"
    
    if os.path.exists(status_file):
        try:
            # Reset to empty status
            with open(status_file, 'w') as f:
                json.dump({}, f, indent=2)
            
            print(f"  ✅ Reset {status_file}")
            
        except Exception as e:
            print(f"  ❌ Error resetting {status_file}: {str(e)}")
    else:
        print(f"  ✅ {status_file} doesn't exist")

def verify_cleanup():
    """Verify that cleanup was successful"""
    
    print("\n🔍 Verifying Cleanup...")
    
    # Check database
    db_path = "backend/soc_intelligence.db"
    if os.path.exists(db_path):
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM incidents")
            incident_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM alerts")  
            alert_count = cursor.fetchone()[0]
            
            conn.close()
            
            if incident_count == 0 and alert_count == 0:
                print("✅ Database is clean")
            else:
                print(f"⚠️  Database still has {incident_count} incidents and {alert_count} alerts")
                
        except Exception as e:
            print(f"❌ Error verifying database: {str(e)}")
    
    # Check file counts
    wazuh_alerts = len(glob.glob("backend/wazuh_alerts/*.json")) if os.path.exists("backend/wazuh_alerts") else 0
    alerts_files = len(glob.glob("alerts/*.json")) if os.path.exists("alerts") else 0
    
    print(f"📊 Remaining files:")
    print(f"   Wazuh alerts: {wazuh_alerts}")
    print(f"   Alert files: {alerts_files}")
    
    if wazuh_alerts == 0 and alerts_files == 0:
        print("✅ All alert files cleared")
    
    return True

def main():
    """Main cleanup function"""
    
    print("🧹 SOC Platform Cleanup - Remove All Test Incidents")
    print("=" * 60)
    
    # Confirm with user
    print("⚠️  This will permanently delete:")
    print("   • All incidents and alerts from database")
    print("   • All Wazuh alert files")
    print("   • All integration statistics")
    print("   • All alert read status tracking")
    
    response = input("\n🤔 Are you sure you want to continue? (yes/no): ").lower().strip()
    
    if response not in ['yes', 'y']:
        print("❌ Cleanup cancelled")
        return
    
    print("\n🚀 Starting cleanup...")
    
    # Perform cleanup
    success = True
    
    success &= clear_database_incidents()
    clear_file_based_alerts()
    clear_integration_stats()
    clear_alert_read_status()
    
    # Verify cleanup
    verify_cleanup()
    
    print("\n" + "=" * 60)
    
    if success:
        print("🎉 Cleanup completed successfully!")
        print("\n📋 Your SOC platform is now clean and ready for:")
        print("   • Real Wazuh alerts")
        print("   • Fresh incident management")
        print("   • Clean dashboard metrics")
        
        print("\n🔄 Next steps:")
        print("   1. Restart your backend if running")
        print("   2. Refresh your frontend")
        print("   3. Wazuh alerts will create new incidents automatically")
    else:
        print("⚠️  Cleanup completed with some errors")
        print("   Check the output above for details")

if __name__ == "__main__":
    main()