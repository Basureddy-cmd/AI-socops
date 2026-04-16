#!/usr/bin/env python3
"""
Test Wazuh authentication and API access
"""
import requests
import urllib3
import json

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

print('🔍 Testing Wazuh Authentication')
print('=' * 50)

# Wazuh configuration from wazuh_client.py
manager_url = "https://103.139.59.211:55000"
indexer_url = "https://103.139.59.211:9200"
api_user = "wazuh"
api_password = "Lm29g9qgX6CPnRDDzVsmcnuS+yxqiVLV"
indexer_user = "admin"
indexer_password = "B?jFHGQ1zU.ZeKI.t6R6G7jOP3Gpll1u"

# Test 1: Wazuh Manager Authentication
print('\n🔐 Testing Wazuh Manager Authentication...')
try:
    auth_response = requests.post(
        f"{manager_url}/security/user/authenticate",
        auth=(api_user, api_password),
        verify=False,
        timeout=10
    )
    
    print(f'Status Code: {auth_response.status_code}')
    
    if auth_response.status_code == 200:
        token = auth_response.json()['data']['token']
        print('✅ Wazuh Manager authentication successful')
        print(f'Token length: {len(token)} characters')
        
        # Test API call with token
        headers = {"Authorization": f"Bearer {token}"}
        agents_response = requests.get(
            f"{manager_url}/agents",
            headers=headers,
            verify=False,
            timeout=10
        )
        
        print(f'Agents API Status: {agents_response.status_code}')
        if agents_response.status_code == 200:
            agents_data = agents_response.json()
            total_agents = agents_data.get('data', {}).get('total_affected_items', 0)
            print(f'✅ Agents API working: {total_agents} agents found')
        else:
            print(f'❌ Agents API failed: {agents_response.text[:100]}')
            
    else:
        print(f'❌ Authentication failed: {auth_response.text[:200]}')
        
except Exception as e:
    print(f'❌ Authentication error: {e}')

# Test 2: Wazuh Indexer Authentication
print('\n🔍 Testing Wazuh Indexer...')
try:
    indexer_response = requests.get(
        f"{indexer_url}/_cluster/health",
        auth=(indexer_user, indexer_password),
        verify=False,
        timeout=10
    )
    
    print(f'Indexer Status Code: {indexer_response.status_code}')
    
    if indexer_response.status_code == 200:
        health_data = indexer_response.json()
        cluster_status = health_data.get('status', 'unknown')
        print(f'✅ Wazuh Indexer healthy: {cluster_status}')
        
        # Test indices
        indices_response = requests.get(
            f"{indexer_url}/_cat/indices",
            auth=(indexer_user, indexer_password),
            verify=False,
            timeout=10
        )
        
        if indices_response.status_code == 200:
            indices = indices_response.text.strip().split('\n')
            wazuh_indices = [idx for idx in indices if 'wazuh' in idx.lower()]
            print(f'✅ Found {len(wazuh_indices)} Wazuh indices')
        else:
            print(f'❌ Indices API failed: {indices_response.status_code}')
    else:
        print(f'❌ Indexer authentication failed: {indexer_response.text[:200]}')
        
except Exception as e:
    print(f'❌ Indexer error: {e}')

# Test 3: Alternative endpoints
print('\n🔍 Testing Alternative Endpoints...')

# Test health endpoint
try:
    health_response = requests.get(
        f"{manager_url}/health",
        verify=False,
        timeout=5
    )
    print(f'Health endpoint: {health_response.status_code}')
except:
    print('Health endpoint: Not available')

# Test version endpoint  
try:
    version_response = requests.get(
        f"{manager_url}/version",
        verify=False,
        timeout=5
    )
    print(f'Version endpoint: {version_response.status_code}')
except:
    print('Version endpoint: Not available')

print('\n💡 Recommendations:')
if 'authentication successful' in locals():
    print('✅ Wazuh credentials are correct')
    print('✅ Update backend services to use proper authentication')
else:
    print('❌ Check Wazuh credentials in wazuh_client.py')
    print('❌ Verify Wazuh manager is running and accessible')
    print('❌ Check network connectivity to 103.139.59.211:55000')
