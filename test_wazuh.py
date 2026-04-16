#!/usr/bin/env python3
"""
Test Wazuh API Connection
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

print(f"Testing connection to: {manager_url}")
print(f"API User: {api_user}")

# Test authentication
try:
    response = requests.post(
        f"{manager_url}/security/user/authenticate",
        auth=(api_user, api_password),
        verify=False,
        timeout=10
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        token = response.json()['data']['token']
        print("Authentication successful!")
        print(f"Token length: {len(token)}")
        
        # Test getting alerts
        headers = {"Authorization": f"Bearer {token}"}
        alerts_response = requests.get(
            f"{manager_url}/alerts?limit=10",
            headers=headers,
            verify=False,
            timeout=10
        )
        
        print(f"Alerts Status Code: {alerts_response.status_code}")
        if alerts_response.status_code == 200:
            alerts_data = alerts_response.json()
            print(f"Found {len(alerts_data.get('data', {}).get('affected_items', []))} alerts")
        else:
            print(f"Alerts error: {alerts_response.text}")
    else:
        print(f"Authentication failed: {response.text}")
        
except Exception as e:
    print(f"Error: {e}")
