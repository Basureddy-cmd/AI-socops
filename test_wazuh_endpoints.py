#!/usr/bin/env python3
"""
Test Wazuh API Endpoints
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

print(f"Testing endpoints on: {manager_url}")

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
        
        # Test various endpoints
        endpoints = [
            "/manager/info",
            "/agents", 
            "/decoders",
            "/rules",
            "/groups",
            "/syscheck",
            "/rootcheck",
            "/sca",
            "/experimental/syscollector/hardware"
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
                        if isinstance(data['data'], list):
                            print(f"  Found {len(data['data'])} items")
                        elif isinstance(data['data'], dict):
                            print(f"  Found {len(data['data'])} keys")
                else:
                    print(f"  Error: {response.text[:100]}")
            except Exception as e:
                print(f"  Exception: {e}")
                
    else:
        print(f"Authentication failed: {response.text}")
        
except Exception as e:
    print(f"Error: {e}")
