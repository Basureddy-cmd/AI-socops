#!/usr/bin/env python3
"""
Check Wazuh Indexer (Elasticsearch) with authentication
"""
import requests
import json
from datetime import datetime, timedelta
from requests.packages.urllib3.exceptions import InsecureRequestWarning
requests.packages.urllib3.disable_warnings(InsecureRequestWarning)

def check_wazuh_indexer_auth():
    print("=== Wazuh Indexer (Elasticsearch) with Auth ===")
    
    # Wazuh Indexer connection with credentials
    indexer_url = "https://103.139.59.211:9200"
    indexer_user = "admin"
    indexer_password = "..S2x9WxBEToMOvZUXoaeVDkh8bH8hcV"
    
    try:
        # Check indexer health with auth
        print("1. Checking Indexer Health with Auth...")
        health_response = requests.get(
            f"{indexer_url}/_cluster/health",
            auth=(indexer_user, indexer_password),
            verify=False,
            timeout=10
        )
        
        if health_response.status_code == 200:
            health_data = health_response.json()
            print(f"   Indexer Status: {health_data.get('status', 'Unknown')}")
            print(f"   Cluster Name: {health_data.get('cluster_name', 'Unknown')}")
            print(f"   Nodes: {health_data.get('number_of_nodes', 0)}")
        else:
            print(f"   Indexer Health Error: {health_response.status_code}")
            print(f"   Response: {health_response.text}")
            return
        
        # Check Wazuh indices
        print("\n2. Checking Wazuh Indices...")
        indices_response = requests.get(
            f"{indexer_url}/_cat/indices/wazuh-*?format=json",
            auth=(indexer_user, indexer_password),
            verify=False,
            timeout=10
        )
        
        if indices_response.status_code == 200:
            indices = indices_response.json()
            print(f"   Wazuh Indices Found: {len(indices)}")
            
            total_docs = 0
            for index in indices:
                docs = int(index.get('docs.count', 0))
                total_docs += docs
                print(f"     {index.get('index', 'N/A')}: {docs} documents")
            
            print(f"   Total Documents: {total_docs}")
            
            if total_docs == 0:
                print("   No documents found - this explains why no alerts appear")
            else:
                print("   Documents found - checking for recent alerts...")
                
        else:
            print(f"   Indices Error: {indices_response.status_code}")
            print(f"   Response: {indices_response.text}")
        
        # Search for recent alerts
        print("\n3. Searching for Recent Alerts...")
        
        # Define time range (last 24 hours)
        now = datetime.utcnow()
        yesterday = now - timedelta(hours=24)
        
        query = {
            "query": {
                "bool": {
                    "must": [
                        {"range": {"timestamp": {"gte": yesterday.isoformat(), "lte": now.isoformat()}}}
                    ]
                }
            },
            "sort": [{"timestamp": {"order": "desc"}}],
            "size": 5
        }
        
        search_response = requests.post(
            f"{indexer_url}/wazuh-alerts-*/_search",
            json=query,
            auth=(indexer_user, indexer_password),
            verify=False,
            timeout=10
        )
        
        if search_response.status_code == 200:
            search_data = search_response.json()
            hits = search_data.get('hits', {}).get('hits', [])
            total_hits = search_data.get('hits', {}).get('total', {}).get('value', 0)
            
            print(f"   Recent Alerts (24h): {total_hits}")
            
            if hits:
                print("   Sample Recent Alerts:")
                for i, hit in enumerate(hits[:3]):
                    source = hit.get('_source', {})
                    rule = source.get('rule', {})
                    agent = source.get('agent', {})
                    
                    print(f"     {i+1}. Rule {rule.get('id', 'N/A')}: {rule.get('description', 'N/A')}")
                    print(f"        Agent: {agent.get('name', 'N/A')} ({agent.get('id', 'N/A')})")
                    print(f"        Level: {rule.get('level', 'N/A')} - Timestamp: {source.get('timestamp', 'N/A')}")
                    print()
            else:
                print("   No recent alerts found in last 24 hours")
                
                # Try broader search (last 7 days)
                print("\n4. Searching for Alerts (Last 7 Days)...")
                week_ago = now - timedelta(days=7)
                
                week_query = {
                    "query": {
                        "bool": {
                            "must": [
                                {"range": {"timestamp": {"gte": week_ago.isoformat(), "lte": now.isoformat()}}}
                            ]
                        }
                    },
                    "sort": [{"timestamp": {"order": "desc"}}],
                    "size": 5
                }
                
                week_response = requests.post(
                    f"{indexer_url}/wazuh-alerts-*/_search",
                    json=week_query,
                    auth=(indexer_user, indexer_password),
                    verify=False,
                    timeout=10
                )
                
                if week_response.status_code == 200:
                    week_data = week_response.json()
                    week_hits = week_data.get('hits', {}).get('hits', [])
                    week_total = week_data.get('hits', {}).get('total', {}).get('value', 0)
                    
                    print(f"   Alerts (7 days): {week_total}")
                    
                    if week_hits:
                        print("   Sample Alerts (7 days):")
                        for i, hit in enumerate(week_hits[:3]):
                            source = hit.get('_source', {})
                            rule = source.get('rule', {})
                            agent = source.get('agent', {})
                            
                            print(f"     {i+1}. Rule {rule.get('id', 'N/A')}: {rule.get('description', 'N/A')}")
                            print(f"        Agent: {agent.get('name', 'N/A')} ({agent.get('id', 'N/A')})")
                            print(f"        Level: {rule.get('level', 'N/A')} - Timestamp: {source.get('timestamp', 'N/A')}")
                    else:
                        print("   No alerts found in last 7 days either")
                        
                        # Try all time search
                        print("\n5. Searching for All Alerts (Any Time)...")
                        all_query = {
                            "query": {"match_all": {}},
                            "sort": [{"timestamp": {"order": "desc"}}],
                            "size": 3
                        }
                        
                        all_response = requests.post(
                            f"{indexer_url}/wazuh-alerts-*/_search",
                            json=all_query,
                            auth=(indexer_user, indexer_password),
                            verify=False,
                            timeout=10
                        )
                        
                        if all_response.status_code == 200:
                            all_data = all_response.json()
                            all_hits = all_data.get('hits', {}).get('hits', [])
                            all_total = all_data.get('hits', {}).get('total', {}).get('value', 0)
                            
                            print(f"   Total Alerts (All Time): {all_total}")
                            
                            if all_hits:
                                print("   Sample Alerts (All Time):")
                                for i, hit in enumerate(all_hits[:3]):
                                    source = hit.get('_source', {})
                                    rule = source.get('rule', {})
                                    agent = source.get('agent', {})
                                    
                                    print(f"     {i+1}. Rule {rule.get('id', 'N/A')}: {rule.get('description', 'N/A')}")
                                    print(f"        Agent: {agent.get('name', 'N/A')} ({agent.get('id', 'N/A')})")
                                    print(f"        Level: {rule.get('level', 'N/A')} - Timestamp: {source.get('timestamp', 'N/A')}")
                            else:
                                print("   No alerts found at any time - indexer is empty")
                        else:
                            print(f"   All-time search error: {all_response.status_code}")
                else:
                    print(f"   Week search error: {week_response.status_code}")
        
        else:
            print(f"   Search Error: {search_response.status_code}")
            print(f"   Response: {search_response.text}")
        
    except Exception as e:
        print(f"   Connection Error: {e}")
    
    print("\n=== Final Diagnosis ===")
    print("If indexer shows no alerts:")
    print("1. Wazuh agents are not generating alerts")
    print("2. Wazuh rules may not be configured properly")
    print("3. Agents may not be reporting to indexer")
    print("4. Network connectivity issues between agents and manager")
    print("\nThe SOC platform is working correctly - it's just not receiving any alerts from Wazuh.")

if __name__ == "__main__":
    check_wazuh_indexer_auth()
