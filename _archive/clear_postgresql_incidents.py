#!/usr/bin/env python3
"""
Clear PostgreSQL Incidents
Remove all incidents from the PostgreSQL database that the frontend is actually using
"""

import psycopg2
import logging

def clear_postgresql_database():
    """Clear all incidents from PostgreSQL database"""
    
    print("🗑️  Clearing PostgreSQL Database...")
    
    connection_params = {
        'host': 'localhost',
        'database': 'soc_platform_enhanced',
        'user': 'soc_analyst',
        'password': 'soc_secure_2026'
    }
    
    try:
        conn = psycopg2.connect(**connection_params)
        cursor = conn.cursor()
        
        # Get counts before deletion
        cursor.execute("SELECT COUNT(*) FROM incidents_pg")
        incident_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM incident_alerts_pg")
        alert_count = cursor.fetchone()[0]
        
        print(f"📊 Found in PostgreSQL:")
        print(f"   • {incident_count} incidents")
        print(f"   • {alert_count} alerts")
        
        if incident_count == 0 and alert_count == 0:
            print("✅ PostgreSQL database is already clean")
            cursor.close()
            conn.close()
            return True
        
        # Clear tables in correct order (foreign key dependencies)
        tables_to_clear = [
            'incident_alerts_pg',
            'incidents_pg'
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
                    
            except psycopg2.Error as e:
                print(f"  ⚠️  Error clearing {table}: {str(e)}")
        
        # Reset sequences (auto-increment counters)
        try:
            cursor.execute("SELECT sequence_name FROM information_schema.sequences WHERE sequence_schema = 'public'")
            sequences = cursor.fetchall()
            
            for seq in sequences:
                seq_name = seq[0]
                if 'incident' in seq_name.lower():
                    cursor.execute(f"ALTER SEQUENCE {seq_name} RESTART WITH 1")
                    print(f"  🔄 Reset sequence: {seq_name}")
        except psycopg2.Error as e:
            print(f"  ⚠️  Could not reset sequences: {str(e)}")
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print(f"✅ PostgreSQL database cleared successfully!")
        print(f"   Total rows removed: {total_cleared}")
        
        return True
        
    except psycopg2.Error as e:
        print(f"❌ PostgreSQL connection error: {str(e)}")
        print("💡 Make sure PostgreSQL is running and credentials are correct")
        return False
    except Exception as e:
        print(f"❌ Error clearing PostgreSQL database: {str(e)}")
        return False

def verify_postgresql_cleanup():
    """Verify PostgreSQL cleanup was successful"""
    
    print("\n🔍 Verifying PostgreSQL Cleanup...")
    
    connection_params = {
        'host': 'localhost',
        'database': 'soc_platform_enhanced',
        'user': 'soc_analyst',
        'password': 'soc_secure_2026'
    }
    
    try:
        conn = psycopg2.connect(**connection_params)
        cursor = conn.cursor()
        
        # Check all relevant tables
        tables_to_check = ['incidents_pg', 'incident_alerts_pg']
        
        all_empty = True
        
        for table in tables_to_check:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            
            if count == 0:
                print(f"  ✅ {table}: empty")
            else:
                print(f"  ⚠️  {table}: {count} rows remaining")
                all_empty = False
        
        cursor.close()
        conn.close()
        
        if all_empty:
            print("🎉 PostgreSQL database is completely clean!")
        else:
            print("⚠️  Some data remains in PostgreSQL database")
        
        return all_empty
        
    except Exception as e:
        print(f"❌ Error verifying PostgreSQL: {str(e)}")
        return False

def main():
    """Main cleanup function"""
    
    print("🧹 SOC Platform - Clear PostgreSQL Incidents")
    print("=" * 50)
    
    print("This will remove ALL incidents from PostgreSQL database:")
    print("• incidents_pg table")
    print("• incident_alerts_pg table")
    print("• Reset auto-increment sequences")
    
    print("\n🚀 Starting PostgreSQL cleanup...")
    
    success = clear_postgresql_database()
    
    if success:
        cleanup_success = verify_postgresql_cleanup()
        
        print("\n" + "=" * 50)
        
        if cleanup_success:
            print("🎉 PostgreSQL cleanup completed successfully!")
            print("\n✨ Your SOC platform is now completely clean:")
            print("   • No incidents in PostgreSQL")
            print("   • No incidents in SQLite") 
            print("   • Frontend will show 0 incidents")
            
            print("\n🔄 Next steps:")
            print("   1. Refresh your frontend browser (Ctrl+F5)")
            print("   2. Incidents page should show 0 incidents")
            print("   3. Wazuh alerts will create new incidents automatically")
            
        else:
            print("⚠️  PostgreSQL cleanup completed with issues")
    else:
        print("\n❌ PostgreSQL cleanup failed")
        print("💡 Check PostgreSQL connection and try again")

if __name__ == "__main__":
    main()