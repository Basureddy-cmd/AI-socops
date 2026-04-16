#!/usr/bin/env python3
"""
Check Wazuh API status and agents
"""
import requests
import json
from requests.packages.urllib3.exceptions import InsecureRequestWarning
requests.packages.urllib3.disable_warnings(InsecureRequestWarning)

def check_wazuh_api():
    print("=== Wazuh API Status Check ===")
    
    # Wazuh Manager connection
    manager_url = "https://103.139.59.211:55000"
    api_user = "wazuh"
    api_password = "*.Ge.wkFve7l7PZN?88sK?MHZmHdD5o4"
    
    try:
        # Authenticate
        print("1. Authenticating with Wazuh Manager...")
        auth_response = requests.post(
            f"{manager_url}/security/user/authenticate",
            auth=(api_user, api_password),
            verify=False,
            timeout=10
        )
        
        if auth_response.status_code == 200:
            token = auth_response.json()['data']['token']
            print("   Authentication: SUCCESS")
            
            headers = {"Authorization": f"Bearer {token}"}
            
            # Check agents
            print("\n2. Checking Wazuh Agents...")
            agents_response = requests.get(
                f"{manager_url}/agents",
                headers=headers,
                verify=False,
                timeout=10
            )
            
            if agents_response.status_code == 200:
                agents_data = agents_response.json()
                total_agents = agents_data.get('data', {}).get('total_affected_items', 0)
                agents = agents_data.get('data', {}).get('affected_items', [])
                
                print(f"   Total Agents: {total_agents}")
                
                # Count by status
                status_counts = {}
                active_count = 0
                for agent in agents:
                    status = agent.get('status', 'Unknown')
                    status_counts[status] = status_counts.get(status, 0) + 1
                    if status == 'Active':
                        active_count += 1
                
                print(f"   Active Agents: {active_count}")
                print("   Agent Status Breakdown:")
                for status, count in status_counts.items():
                    print(f"     {status}: {count}")
                
                # Show agent details
                if agents:
                    print("\n   Agent Details:")
                    for i, agent in enumerate(agents[:5]):  # Show first 5
                        print(f"     {i+1}. ID: {agent.get('id', 'N/A')} - Name: {agent.get('name', 'N/A')} - Status: {agent.get('status', 'N/A')} - IP: {agent.get('ip', 'N/A')}")
                    if len(agents) > 5:
                        print(f"     ... and {len(agents) - 5} more")
                
            else:
                print(f"   Agents API Error: {agents_response.status_code}")
                print(f"   Response: {agents_response.text}")
            
            # Check recent alerts
            print("\n3. Checking Recent Alerts...")
            alerts_response = requests.get(
                f"{manager_url}/alerts?limit=10&sort=date_desc",
                headers=headers,
                verify=False,
                timeout=10
            )
            
            if alerts_response.status_code == 200:
                alerts_data = alerts_response.json()
                total_alerts = alerts_data.get('data', {}).get('total_affected_items', 0)
                alerts = alerts_data.get('data', {}).get('affected_items', [])
                
                print(f"   Recent Alerts: {total_alerts}")
                
                if alerts:
                    print("   Sample Alerts:")
                    for i, alert in enumerate(alerts[:3]):
                        rule = alert.get('rule', {})
                        print(f"     {i+1}. Rule: {rule.get('id', 'N/A')} - {rule.get('description', 'N/A')} - Level: {rule.get('level', 'N/A')}")
                else:
                    print("   No recent alerts found")
            else:
                print(f"   Alerts API Error: {alerts_response.status_code}")
                print(f"   Response: {alerts_response.text}")
            
            # Check indexer connection
            print("\n4. Checking Indexer Status...")
            try:
                # Try to get indexer health
                indexer_response = requests.get(
                    f"{manager_url}/cluster/status",
                    headers=headers,
                    verify=False,
                    timeout=10
                )
                
                if indexer_response.status_code == 200:
                    cluster_data = indexer_response.json()
                    print("   Indexer Connection: Available")
                    print(f"   Cluster Status: {cluster_data.get('data', {}).get('status', 'Unknown')}")
                else:
                    print(f"   Indexer Check Error: {indexer_response.status_code}")
            except Exception as e:
                print(f"   Indexer Connection Error: {e}")
            
        else:
            print(f"   Authentication FAILED: {auth_response.status_code}")
            print(f"   Response: {auth_response.text}")
            
    except Exception as e:
        print(f"   Connection Error: {e}")
    
    print("\n=== Summary ===")
    print("If you see 0 active agents, this explains why no alerts are generated.")
    print("To fix this:")
    print("1. Start Wazuh agents on monitored systems")
    print("2. Ensure agents can reach the Wazuh Manager")
    print("3. Verify agent configuration")
    print("4. Check network connectivity")

if __name__ == "__main__":
    check_wazuh_api()
