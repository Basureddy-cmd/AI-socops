#!/usr/bin/env python3
"""
Test Wazuh Indexer Connection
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
indexer_url = os.getenv("WAZUH_INDEXER_URL", "https://103.139.59.211:9200")
indexer_user = os.getenv("WAZUH_INDEXER_USER", "admin")
indexer_password = os.getenv("WAZUH_INDEXER_PASSWORD", "")

print(f"Testing connection to: {indexer_url}")
print(f"Indexer User: {indexer_user}")

# Test basic connection
try:
    response = requests.get(
        f"{indexer_url}/",
        auth=(indexer_user, indexer_password),
        verify=False,
        timeout=10
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text[:200]}")
    
    if response.status_code == 200:
        print("Indexer connection successful!")
        
        # Test searching for alerts
        query = {
            "query": {
                "bool": {
                    "must": [
                        {"range": {"timestamp": {"gte": "now-24h"}}}
                    ]
                }
            },
            "size": 5,
            "sort": [{"timestamp": {"order": "desc"}}]
        }
        
        alerts_response = requests.post(
            f"{indexer_url}/wazuh-alerts-*/_search",
            auth=(indexer_user, indexer_password),
            json=query,
            verify=False,
            timeout=10
        )
        
        print(f"Alerts Search Status Code: {alerts_response.status_code}")
        if alerts_response.status_code == 200:
            alerts_data = alerts_response.json()
            hits = alerts_data.get('hits', {}).get('hits', [])
            print(f"Found {len(hits)} alerts")
        else:
            print(f"Alerts search error: {alerts_response.text}")
    else:
        print(f"Connection failed: {response.text}")
        
except Exception as e:
    print(f"Error: {e}")
