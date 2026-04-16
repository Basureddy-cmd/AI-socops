#!/usr/bin/env python3
"""
Test Incidents API
Check what the incidents API is actually returning
"""

import requests
import json

def test_incidents_api():
    """Test what the incidents API returns"""
    
    print("🔍 Testing Incidents API")
    print("=" * 40)
    
    backend_url = "http://192.168.3.48:5000"
    
    endpoints_to_test = [
        "/api/incidents/active",
        "/api/incidents/search",
        "/api/incidents/overview"
    ]
    
    for endpoint in endpoints_to_test:
        print(f"\n📡 Testing: {endpoint}")
        
        try:
            response = requests.get(f"{backend_url}{endpoint}", timeout=10)
            
            print(f"   Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"   Success: {data.get('success', 'N/A')}")
                
                if 'incidents' in data:
                    incidents = data['incidents']
                    print(f"   Incidents count: {len(incidents)}")
                    
                    if incidents:
                        print("   📋 Found incidents:")
                        for i, incident in enumerate(incidents[:3]):  # Show first 3
                            print(f"      {i+1}. {incident.get('incident_id', 'No ID')} - {incident.get('title', 'No title')}")
                    else:
                        print("   ✅ No incidents returned")
                
                elif 'total_incidents' in data:
                    print(f"   Total incidents: {data['total_incidents']}")
                
                else:
                    print(f"   Response keys: {list(data.keys())}")
            
            else:
                print(f"   Error: {response.text[:200]}")
                
        except Exception as e:
            print(f"   ❌ Error: {str(e)}")

def main():
    """Main function"""
    test_incidents_api()

if __name__ == "__main__":
    main()