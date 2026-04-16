#!/usr/bin/env python3
"""
Test getting alerts/events using Wazuh Manager API with correct array format
"""
import json
from base64 import b64encode
import requests
import urllib3
from dotenv import load_dotenv
import os

# Disable insecure https warnings (for self-signed SSL certificates)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Load environment variables
load_dotenv()

# Configuration following Wazuh docs pattern
protocol = 'https'
host = '103.139.59.211'
port = '55000'
user = os.getenv("WAZUH_API_USER", "wazuh")
password = os.getenv("WAZUH_API_PASSWORD", "*.Ge.wkFve7l7PZN?88sK?MHZmHdD5o4")

print(f"Testing Wazuh Events API on: {protocol}://{host}:{port}")

# Functions
def get_response(request_method, url, headers, verify=False, body=None):
    """Get API result"""
    if body is None:
        body = {}
    request_result = getattr(requests, request_method.lower())(url, headers=headers, verify=verify, json=body)
    if request_result.status_code == 200:
        return json.loads(request_result.content.decode())
    else:
        print(f"Status: {request_result.status_code}")
        print(f"Response: {request_result.text[:200]}")
        raise Exception(f"Error obtaining response: {request_result.text}")

# Variables
base_url = f"{protocol}://{host}:{port}"
login_url = f"{base_url}/security/user/authenticate"
basic_auth = f"{user}:{password}".encode()
headers = {
           'Authorization': f'Basic {b64encode(basic_auth).decode()}',
           'Content-Type': 'application/json'
           }

try:
    # Authenticate
    auth_response = get_response("POST", login_url, headers)
    headers['Authorization'] = f'Bearer {auth_response["data"]["token"]}'
    print("Authentication successful!")

    # Try POST request for events with correct array format
    event_request = {
        "events": [
            {
                "limit": 10,
                "sort": "timestamp",
                "order": "desc"
            }
        ]
    }
    
    response = get_response("POST", url=base_url + "/events", headers=headers, body=event_request)
    
    # WORK WITH THE RESPONSE AS YOU LIKE
    events = response.get('data', [])
    print(f"Found {len(events)} events")
    
    if events:
        print("\nSample event structure:")
        print(json.dumps(events[0], indent=2, default=str)[:500])
        
        # Check for rule information
        if 'rule' in events[0]:
            print(f"\nRule ID: {events[0]['rule'].get('id', 'N/A')}")
            print(f"Rule Level: {events[0]['rule'].get('level', 'N/A')}")
            print(f"Rule Description: {events[0]['rule'].get('description', 'N/A')}")
        
        # Check for timestamp
        if 'timestamp' in events[0]:
            print(f"Timestamp: {events[0]['timestamp']}")
            
    else:
        print("No events found in the response.")

except Exception as e:
    print(f"Error: {e}")
    
    # Try empty events array
    print("\nTrying empty events array...")
    try:
        empty_request = {
            "events": []
        }
        
        response = get_response("POST", url=base_url + "/events", headers=headers, body=empty_request)
        events = response.get('data', [])
        print(f"Empty array format: Found {len(events)} events")
        
    except Exception as e2:
        print(f"Empty array format failed: {e2}")
        
        # Try with query parameters in the events array
        print("\nTrying with query parameters...")
        try:
            query_request = {
                "events": [
                    {
                        "query": {
                            "limit": 10,
                            "sort": "timestamp",
                            "order": "desc"
                        }
                    }
                ]
            }
            
            response = get_response("POST", url=base_url + "/events", headers=headers, body=query_request)
            events = response.get('data', [])
            print(f"Query format: Found {len(events)} events")
            
        except Exception as e3:
            print(f"Query format failed: {e3}")
