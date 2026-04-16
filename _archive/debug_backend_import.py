#!/usr/bin/env python3
"""
Debug script to find why incident_api is not being registered
"""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

print("=" * 80)
print("DEBUGGING BACKEND IMPORT ISSUES")
print("=" * 80)

print("\n1. Testing basic Flask import...")
try:
    from flask import Flask
    print("   ✓ Flask imported successfully")
except Exception as e:
    print(f"   ✗ Flask import failed: {e}")
    sys.exit(1)

print("\n2. Testing incident_manager import...")
try:
    from services.incident_manager import IncidentManager, IncidentData
    print("   ✓ IncidentManager imported successfully")
except Exception as e:
    print(f"   ✗ IncidentManager import failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n3. Testing incident_api import...")
try:
    from routes.incident_api import incident_api
    print("   ✓ incident_api imported successfully")
    print(f"   Blueprint name: {incident_api.name}")
    print(f"   URL prefix: {incident_api.url_prefix}")
    print(f"   Number of routes: {len(incident_api.deferred_functions)}")
except Exception as e:
    print(f"   ✗ incident_api import failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n4. Testing app creation with debug...")
try:
    import logging
    logging.basicConfig(level=logging.DEBUG)
    
    from app import create_app
    print("   Creating app...")
    app = create_app()
    print("   ✓ App created successfully")
    
    # List all registered routes
    print("\n   Registered routes:")
    for rule in app.url_map.iter_rules():
        print(f"     {rule.methods} {rule.rule}")
    
    # Check if incident routes are there
    incident_routes = [rule for rule in app.url_map.iter_rules() if '/incidents' in rule.rule]
    print(f"\n   Incident routes found: {len(incident_routes)}")
    for route in incident_routes:
        print(f"     {route.methods} {route.rule}")
    
except Exception as e:
    print(f"   ✗ App creation failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n5. Testing direct API call...")
try:
    client = app.test_client()
    response = client.get('/api/incidents/active')
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        print("   ✓ API endpoint working!")
        data = response.get_json()
        print(f"   Response: {data}")
    else:
        print(f"   ✗ API returned {response.status_code}")
        print(f"   Response: {response.get_data(as_text=True)}")
except Exception as e:
    print(f"   ✗ API test failed: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
print("DEBUG COMPLETE")
print("=" * 80)