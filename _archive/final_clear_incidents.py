#!/usr/bin/env python3
"""
Final Clear Incidents
Simple, reliable approach to clear all incident data
"""

import psycopg2
import psycopg2.extensions

def clear_incidents_simple():
    """Simple approach - clear each table individually with proper transaction handling"""
    
    print("🗑️  Final Incident Cleanup...")
    
    connection_params = {
        'host': 'localhost',
        'database': 'soc_platform_enhanced',
        'user': 'soc_analyst',
        'password': 'soc_secure_2026'
    }
    
    # Tables to clear in dependency order
    tables_to_clear = [
        'response_actions',
        'incident_timeline_pg',
        'alert_timeline',
        'incident_alerts_pg',
        'incidents_pg'
    ]
    
    total_cleared = 0
    
    for table in tables_to_clear:
        try:
            # Use separate connection for each table to avoid transaction issues
            conn = psycopg2.connect(**connection_params)
            conn.set_isolation_level(psycopg2.extensions.ISOLATION_LEVEL_AUTOCOMMIT)
            cursor = conn.cursor()
            
            # Check if table exists and get count
            cursor.execute(f"""
                SELECT COUNT(*) 
                FROM information_schema.tables 
                WHERE table_name = '{table}' AND table_schema = 'public'
            """)
            
            if cursor.fetchone()[0] == 0:
                print(f"  ⏭️  {table}: table doesn't exist")
                cursor.close()
                conn.close()
                continue
            
            # Get row count
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            
            if count == 0:
                print(f"  ✅ {table}: already empty")
            else:
                # Clear the table
                cursor.execute(f"DELETE FROM {table}")
                rows_deleted = cursor.rowcount
                total_cleared += rows_deleted
                print(f"  ✅ Cleared {table}: {rows_deleted} rows")
            
            cursor.close()
            conn.close()
            
        except Exception as e:
            print(f"  ❌ Error with {table}: {str(e)}")
            try:
                cursor.close()
                conn.close()
            except:
                pass
    
    print(f"\n✅ Cleanup completed! Total rows removed: {total_cleared}")
    return total_cleared > 0

def test_incidents_api_after_cleanup():
    """Test the incidents API to see if it's clean"""
    
    print("\n🧪 Testing Incidents API...")
    
    try:
        import requests
        
        response = requests.get("http://192.168.3.48:5000/api/incidents/active", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            incidents = data.get('incidents', [])
            print(f"   API returned {len(incidents)} incidents")
            
            if len(incidents) == 0:
                print("   ✅ API shows 0 incidents - SUCCESS!")
                return True
            else:
                print("   ⚠️  API still shows incidents:")
                for i, incident in enumerate(incidents[:3]):
                    print(f"      {i+1}. {incident.get('incident_id')} - {incident.get('title', 'No title')}")
                return False
        else:
            print(f"   ❌ API error: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"   ❌ API test failed: {str(e)}")
        return False

def main():
    """Main function"""
    
    print("🧹 Final SOC Platform Cleanup")
    print("=" * 40)
    
    # Clear incidents
    cleared = clear_incidents_simple()
    
    # Test API
    api_clean = test_incidents_api_after_cleanup()
    
    print("\n" + "=" * 40)
    
    if api_clean:
        print("🎉 SUCCESS! All incidents removed!")
        print("\n📋 Your SOC platform is now clean:")
        print("   • 0 incidents in database")
        print("   • 0 incidents in API")
        print("   • Ready for real Wazuh data")
        
        print("\n🔄 Next steps:")
        print("   1. Refresh your browser (Ctrl+F5)")
        print("   2. Check Incidents page - should show 0")
        print("   3. Wazuh will create new incidents automatically")
        
    else:
        print("⚠️  Cleanup completed but incidents may still be visible")
        print("   Try refreshing your browser or restarting the backend")

if __name__ == "__main__":
    main()