#!/usr/bin/env python3
"""
Test script to debug incident_api import issues
"""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

print("=" * 80)
print("Testing incident_api import")
print("=" * 80)

print("\n1. Testing basic imports...")
try:
    from services.incident_manager import IncidentManager, IncidentData
    print("   ✓ IncidentManager imported")
except Exception as e:
    print(f"   ✗ Error importing IncidentManager: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n2. Testing incident_api import...")
try:
    from routes.incident_api import incident_api
    print("   ✓ incident_api imported")
    print(f"   Blueprint name: {incident_api.name}")
    print(f"   URL prefix: {incident_api.url_prefix}")
except Exception as e:
    print(f"   ✗ Error importing incident_api: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n3. Testing app creation...")
try:
    from app import create_app
    app = create_app()
    print("   ✓ App created successfully")
except Exception as e:
    print(f"   ✗ Error creating app: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n4. Testing API endpoint...")
try:
    client = app.test_client()
    response = client.get('/api/incidents/active?page=1&page_size=20')
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        print("   ✓ API endpoint working!")
        data = response.get_json()
        print(f"   Incidents: {len(data.get('incidents', []))}")
    else:
        print(f"   ✗ API returned {response.status_code}")
        print(f"   Response: {response.get_json()}")
except Exception as e:
    print(f"   ✗ Error testing API: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 80)
print("All tests passed!")
print("=" * 80)
