#!/usr/bin/env python3
"""
Test getting alerts through Wazuh Manager API
"""
import requests
import urllib3
from dotenv import load_dotenv
import os

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Load environment variables
load_dotenv()

# Get credentials
manager_url = os.getenv("WAZUH_MANAGER_URL", "https://103.139.59.211:55000")
api_user = os.getenv("WAZUH_API_USER", "wazuh")
api_password = os.getenv("WAZUH_API_PASSWORD", "")

print(f"Testing Wazuh Manager API for alerts on: {manager_url}")

# Authenticate
try:
    response = requests.post(
        f"{manager_url}/security/user/authenticate",
        auth=(api_user, api_password),
        verify=False,
        timeout=10
    )
    
    if response.status_code == 200:
        token = response.json()['data']['token']
        headers = {"Authorization": f"Bearer {token}"}
        
        # Try different alert-related endpoints
        endpoints = [
            "/events?limit=10",
            "/events?limit=10&sort=timestamp",
            "/events?limit=10&search=rule.id:5710",
            "/syscheck?limit=10",
            "/rootcheck?limit=10",
            "/sca?limit=10",
            "/experimental/syscollector/hardware?limit=10"
        ]
        
        for endpoint in endpoints:
            try:
                response = requests.get(
                    f"{manager_url}{endpoint}",
                    headers=headers,
                    verify=False,
                    timeout=10
                )
                print(f"{endpoint}: {response.status_code}")
                if response.status_code == 200:
                    data = response.json()
                    if 'data' in data:
                        items = data['data']
                        if isinstance(items, list):
                            print(f"  Found {len(items)} items")
                            if items and len(items) > 0:
                                print(f"  Sample item keys: {list(items[0].keys())}")
                        elif isinstance(items, dict):
                            print(f"  Found dict with {len(items)} keys")
                else:
                    print(f"  Error: {response.text[:100]}")
            except Exception as e:
                print(f"  Exception: {e}")
                
    else:
        print(f"Authentication failed: {response.text}")
        
except Exception as e:
    print(f"Error: {e}")
