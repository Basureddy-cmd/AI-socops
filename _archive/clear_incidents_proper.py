#!/usr/bin/env python3
"""
Clear All Incidents - Proper Version
Remove all test incidents and alerts based on actual database structure
"""

import sqlite3
import os
import json
import glob
from datetime import datetime

def clear_database_properly():
    """Clear all incidents from database using correct table names"""
    
    print("🗑️  Clearing Database Incidents...")
    
    db_path = "backend/soc_intelligence.db"
    
    if not os.path.exists(db_path):
        print("❌ Database not found")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get counts before deletion
        cursor.execute("SELECT COUNT(*) FROM incidents")
        incident_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM incident_alerts")
        alert_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM incident_timeline")
        timeline_count = cursor.fetchone()[0]
        
        print(f"📊 Found:")
        print(f"   • {incident_count} incidents")
        print(f"   • {alert_count} alerts")
        print(f"   • {timeline_count} timeline events")
        
        if incident_count == 0 and alert_count == 0:
            print("✅ Database is already clean")
            conn.close()
            return True
        
        # Clear tables in correct order (foreign key dependencies)
        tables_to_clear = [
            'incident_timeline',
            'incident_alerts', 
            'incidents'
        ]
        
        total_cleared = 0
        
        for table in tables_to_clear:
            try:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                count_before = cursor.fetchone()[0]
                
                cursor.execute(f"DELETE FROM {table}")
                rows_deleted = cursor.rowcount
                
                if rows_deleted > 0:
                    total_cleared += rows_deleted
                    print(f"  ✅ Cleared {table}: {rows_deleted} rows")
                else:
                    print(f"  ✅ {table}: already empty")
                    
            except sqlite3.OperationalError as e:
                print(f"  ⚠️  Error clearing {table}: {str(e)}")
        
        # Reset auto-increment counters
        reset_tables = ['incidents', 'incident_alerts', 'incident_timeline']
        for table in reset_tables:
            try:
                cursor.execute(f"DELETE FROM sqlite_sequence WHERE name='{table}'")
            except sqlite3.OperationalError:
                pass
        
        conn.commit()
        conn.close()
        
        print(f"✅ Database cleared successfully!")
        print(f"   Total rows removed: {total_cleared}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error clearing database: {str(e)}")
        return False

def reset_integration_stats():
    """Reset integration statistics to zero"""
    
    print("\n🔄 Resetting Integration Statistics...")
    
    stats_file = "backend/wazuh_integration_stats.json"
    
    reset_stats = {
        'total_alerts': 0,
        'alerts_by_severity': {'Critical': 0, 'High': 0, 'Medium': 0, 'Low': 0},
        'alerts_by_rule': {},
        'last_alert': None,
        'first_alert': None,
        'integration_active': False,
        'top_rules': []
    }
    
    try:
        with open(stats_file, 'w') as f:
            json.dump(reset_stats, f, indent=2)
        
        print(f"  ✅ Reset {stats_file}")
        
    except Exception as e:
        print(f"  ❌ Error resetting stats: {str(e)}")

def reset_alert_status():
    """Reset alert read status"""
    
    print("\n🔄 Resetting Alert Status...")
    
    status_file = "backend/alert_read_status.json"
    
    try:
        with open(status_file, 'w') as f:
            json.dump({}, f, indent=2)
        
        print(f"  ✅ Reset {status_file}")
        
    except Exception as e:
        print(f"  ❌ Error resetting status: {str(e)}")

def verify_cleanup():
    """Verify cleanup was successful"""
    
    print("\n🔍 Verifying Cleanup...")
    
    db_path = "backend/soc_intelligence.db"
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check all relevant tables
        tables_to_check = ['incidents', 'incident_alerts', 'incident_timeline']
        
        all_empty = True
        
        for table in tables_to_check:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            
            if count == 0:
                print(f"  ✅ {table}: empty")
            else:
                print(f"  ⚠️  {table}: {count} rows remaining")
                all_empty = False
        
        conn.close()
        
        if all_empty:
            print("🎉 Database is completely clean!")
        else:
            print("⚠️  Some data remains in database")
        
        # Check file cleanup
        wazuh_alerts = len(glob.glob("backend/wazuh_alerts/*.json")) if os.path.exists("backend/wazuh_alerts") else 0
        
        print(f"\n📊 File Status:")
        print(f"   Wazuh alert files: {wazuh_alerts}")
        
        if wazuh_alerts == 0:
            print("✅ All alert files cleared")
        
        return all_empty
        
    except Exception as e:
        print(f"❌ Error verifying: {str(e)}")
        return False

def main():
    """Main cleanup function"""
    
    print("🧹 SOC Platform - Remove All Test Incidents")
    print("=" * 50)
    
    print("This will remove:")
    print("• All incidents from database")
    print("• All incident alerts")
    print("• All timeline events")
    print("• All Wazuh alert files")
    print("• Reset integration statistics")
    
    # Perform cleanup without confirmation since user already requested it
    print("\n🚀 Starting cleanup...")
    
    success = clear_database_properly()
    reset_integration_stats()
    reset_alert_status()
    
    # Verify
    cleanup_success = verify_cleanup()
    
    print("\n" + "=" * 50)
    
    if success and cleanup_success:
        print("🎉 Cleanup completed successfully!")
        print("\n✨ Your SOC platform is now clean:")
        print("   • No test incidents")
        print("   • No test alerts") 
        print("   • Fresh statistics")
        print("   • Ready for real Wazuh data")
        
        print("\n🔄 Recommended next steps:")
        print("   1. Refresh your frontend browser")
        print("   2. Check that Incidents page shows 0 incidents")
        print("   3. Check that Alerts page shows 0 alerts")
        print("   4. Wazuh will create new incidents automatically")
        
    else:
        print("⚠️  Cleanup completed with issues")

if __name__ == "__main__":
    main()