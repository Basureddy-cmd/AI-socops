#!/usr/bin/env python3
"""
Test playbook execution endpoint
"""
import requests
import json

print("=" * 80)
print("TESTING PLAYBOOK EXECUTION")
print("=" * 80)

base_url = "http://localhost:5000"
incident_id = "INC-2026-000001"

# Test 1: Get available playbooks
print(f"\n1. GETTING AVAILABLE PLAYBOOKS FOR {incident_id}...")
try:
    response = requests.get(f"{base_url}/api/incidents/{incident_id}/playbooks")
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Found {len(data.get('playbooks', []))} playbooks")
        
        playbooks = data.get('playbooks', [])
        if playbooks:
            playbook = playbooks[0]
            print(f"First playbook: {playbook.get('playbook_id')} - {playbook.get('name')}")
            
            # Test 2: Execute the first playbook
            print(f"\n2. EXECUTING PLAYBOOK {playbook.get('playbook_id')}...")
            
            payload = {
                "playbook_id": playbook.get('playbook_id'),
                "actor": "test_user"
            }
            
            response = requests.post(
                f"{base_url}/api/incidents/{incident_id}/playbooks/execute",
                headers={'Content-Type': 'application/json'},
                data=json.dumps(payload)
            )
            
            print(f"Status: {response.status_code}")
            print(f"Response: {response.text}")
            
            if response.status_code == 200:
                print("✅ Playbook execution successful!")
            else:
                print(f"❌ Playbook execution failed: {response.status_code}")
        else:
            print("No playbooks available to test")
    else:
        print(f"❌ Failed to get playbooks: {response.text}")
        
except Exception as e:
    print(f"❌ Error: {e}")

print("\n" + "=" * 80)
print("PLAYBOOK TEST COMPLETE")
print("=" * 80)