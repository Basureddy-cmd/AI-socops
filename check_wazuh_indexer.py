#!/usr/bin/env python3
"""
Check Wazuh Indexer (Elasticsearch) for alerts
"""
import requests
import json
from datetime import datetime, timedelta
from requests.packages.urllib3.exceptions import InsecureRequestWarning
requests.packages.urllib3.disable_warnings(InsecureRequestWarning)

def check_wazuh_indexer():
    print("=== Wazuh Indexer (Elasticsearch) Check ===")
    
    # Wazuh Indexer connection
    indexer_url = "https://103.139.59.211:9200"
    
    try:
        # Check indexer health
        print("1. Checking Indexer Health...")
        health_response = requests.get(
            f"{indexer_url}/_cluster/health",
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
                else:
                    print(f"   Week search error: {week_response.status_code}")
        
        else:
            print(f"   Search Error: {search_response.status_code}")
            print(f"   Response: {search_response.text}")
        
    except Exception as e:
        print(f"   Connection Error: {e}")
    
    print("\n=== Diagnosis ===")
    print("If no alerts are found in the indexer:")
    print("1. Wazuh agents may not be generating alerts")
    print("2. Rules may not be configured to trigger")
    print("3. Agent connectivity issues")
    print("4. Indexer may not be receiving data from agents")
    print("\nNext steps:")
    print("1. Check Wazuh Manager logs")
    print("2. Verify agent connectivity")
    print("3. Test with some security events on monitored systems")

if __name__ == "__main__":
    check_wazuh_indexer()
