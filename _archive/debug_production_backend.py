#!/usr/bin/env python3
"""
Debug script to test backend exactly as it runs in production
"""
import sys
import os
import logging

# Set up logging exactly like production
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Add backend to path exactly like production
backend_path = os.path.join(os.path.dirname(__file__), 'backend')
sys.path.insert(0, backend_path)

print("=" * 80)
print("PRODUCTION BACKEND DEBUG")
print("=" * 80)

print(f"\nPython path: {sys.path[:3]}")
print(f"Backend path: {backend_path}")
print(f"Current working directory: {os.getcwd()}")

# Test imports in the exact order they happen in production
print("\n1. Testing Flask app creation...")
try:
    # Change to backend directory like production
    os.chdir('backend')
    print(f"Changed to: {os.getcwd()}")
    
    # Import and create app
    from app import create_app
    app = create_app()
    
    print("   ✓ App created successfully")
    
    # Test the specific endpoints that are failing
    with app.test_client() as client:
        print("\n2. Testing /api/incidents/active endpoint...")
        response = client.get('/api/incidents/active')
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            print("   ✓ /api/incidents/active works!")
        else:
            print(f"   ✗ /api/incidents/active failed: {response.get_data(as_text=True)}")
        
        print("\n3. Testing /api/incidents/overview endpoint...")
        response = client.get('/api/incidents/overview?time_range=24h')
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            print("   ✓ /api/incidents/overview works!")
        else:
            print(f"   ✗ /api/incidents/overview failed: {response.get_data(as_text=True)}")
        
        print("\n4. Testing root endpoint...")
        response = client.get('/')
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            data = response.get_json()
            if 'endpoints' in data:
                print("   ✓ Root endpoint works and shows endpoints")
                print(f"   Available endpoints: {len(data['endpoints'])}")
            else:
                print("   ✗ Root endpoint missing endpoints")
        
        print("\n5. Listing all registered routes...")
        for rule in app.url_map.iter_rules():
            if '/incidents' in rule.rule:
                print(f"   {rule.methods} {rule.rule}")
    
except Exception as e:
    print(f"   ✗ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
print("PRODUCTION DEBUG COMPLETE")
print("=" * 80)