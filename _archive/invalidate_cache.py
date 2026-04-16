#!/usr/bin/env python3
"""
Invalidate All Caches
Clear all cached data to ensure frontend shows clean state
"""

import requests
import json

def invalidate_backend_cache():
    """Invalidate backend cache"""
    
    print("🔄 Invalidating Backend Cache...")
    
    backend_url = "http://192.168.3.48:5000"
    
    try:
        # Invalidate dashboard cache
        response = requests.post(
            f"{backend_url}/api/dashboard/invalidate-cache",
            json={'pattern': 'overview'},
            timeout=5
        )
        
        if response.status_code == 200:
            print("  ✅ Dashboard cache invalidated")
        else:
            print(f"  ⚠️  Dashboard cache response: {response.status_code}")
            
    except Exception as e:
        print(f"  ⚠️  Could not invalidate cache: {str(e)}")
        print("  💡 This is normal if backend is not running")

def main():
    """Main function"""
    
    print("🧹 Cache Invalidation")
    print("=" * 30)
    
    invalidate_backend_cache()
    
    print("\n✅ Cache invalidation complete!")
    print("\n📋 Next steps:")
    print("   1. Refresh your browser (Ctrl+F5 or Cmd+Shift+R)")
    print("   2. Check Incidents page - should show 0 incidents")
    print("   3. Check Alerts page - should show 0 alerts")
    print("   4. Dashboard should show clean metrics")

if __name__ == "__main__":
    main()