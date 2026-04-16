#!/usr/bin/env python3
"""
Test Alert Generation and System Status
"""
import requests
import json
from datetime import datetime, timedelta

def test_system_status():
    """Test overall system status"""
    print("=== SOC Platform System Status ===")
    print(f"Timestamp: {datetime.utcnow().isoformat()}")
    print()
    
    # Test backend health
    try:
        response = requests.get("http://192.168.3.48:5000/api/health", timeout=5)
        if response.status_code == 200:
            print("Backend Health: OK")
        else:
            print(f"Backend Health: ERROR - {response.status_code}")
    except Exception as e:
        print(f"Backend Health: ERROR - {e}")
    
    # Test alerts API
    try:
        response = requests.get("http://192.168.3.48:5000/api/unified/alerts/triage?page=1&page_size=5&timeRange=24h", timeout=10)
        if response.status_code == 200:
            data = response.json()
            total_alerts = data.get('data', {}).get('pagination', {}).get('total_count', 0)
            print(f"Alerts API: OK - {total_alerts} alerts found")
            
            if total_alerts == 0:
                print("  No alerts found - checking different time ranges...")
                
                # Check 7 days
                response_7d = requests.get("http://192.168.3.48:5000/api/unified/alerts/triage?page=1&page_size=5&timeRange=7d", timeout=10)
                if response_7d.status_code == 200:
                    data_7d = response_7d.json()
                    total_7d = data_7d.get('data', {}).get('pagination', {}).get('total_count', 0)
                    print(f"  7 days: {total_7d} alerts")
                    
                    # Check 30 days
                    response_30d = requests.get("http://192.168.3.48:5000/api/unified/alerts/triage?page=1&page_size=5&timeRange=30d", timeout=10)
                    if response_30d.status_code == 200:
                        data_30d = response_30d.json()
                        total_30d = data_30d.get('data', {}).get('pagination', {}).get('total_count', 0)
                        print(f"  30 days: {total_30d} alerts")
        else:
            print(f"Alerts API: ERROR - {response.status_code}")
    except Exception as e:
        print(f"Alerts API: ERROR - {e}")
    
    # Test saved queries
    try:
        response = requests.get("http://192.168.3.48:5000/api/saved-queries/", timeout=5)
        if response.status_code == 200:
            data = response.json()
            queries = data.get('data', {}).get('queries', [])
            print(f"Saved Queries: OK - {len(queries)} queries available")
        else:
            print(f"Saved Queries: ERROR - {response.status_code}")
    except Exception as e:
        print(f"Saved Queries: ERROR - {e}")
    
    print()

def check_wazuh_status():
    """Check Wazuh connection status"""
    print("=== Wazuh Connection Status ===")
    
    # Test Wazuh Manager API
    try:
        import requests
        from dotenv import load_dotenv
        import os
        import base64
        
        load_dotenv()
        
        manager_url = os.getenv("WAZUH_MANAGER_URL", "https://103.139.59.211:55000")
        api_user = os.getenv("WAZUH_API_USER", "wazuh")
        api_password = os.getenv("WAZUH_API_PASSWORD", "*.Ge.wkFve7l7PZN?88sK?MHZmHdD5o4")
        
        # Test authentication
        response = requests.post(
            f"{manager_url}/security/user/authenticate",
            auth=(api_user, api_password),
            verify=False,
            timeout=10
        )
        
        if response.status_code == 200:
            token = response.json()['data']['token']
            print("Wazuh Manager: OK - Authentication successful")
            
            # Test agents
            headers = {"Authorization": f"Bearer {token}"}
            agents_response = requests.get(f"{manager_url}/agents", headers=headers, verify=False, timeout=10)
            if agents_response.status_code == 200:
                agents_data = agents_response.json()
                total_agents = agents_data.get('data', {}).get('total_affected_items', 0)
                active_agents = len([a for a in agents_data.get('data', {}).get('affected_items', []) if a.get('status') == 'Active'])
                print(f"  Agents: {active_agents} active / {total_agents} total")
                
                if active_agents == 0:
                    print("  WARNING: No active agents found - this explains why no alerts are generated")
            else:
                print(f"  Agents: ERROR - {agents_response.status_code}")
        else:
            print(f"Wazuh Manager: ERROR - {response.status_code}")
            
    except Exception as e:
        print(f"Wazuh Manager: ERROR - {e}")
    
    print()

def create_sample_alert():
    """Create a sample alert for testing"""
    print("=== Creating Sample Alert ===")
    
    # This would typically be done by Wazuh agents, but we can test the system
    # by creating a mock alert through the API if available
    try:
        # Check if there's an endpoint to create test alerts
        response = requests.post(
            "http://192.168.3.48:5000/api/test/create-alert",
            json={
                "rule_id": "1001",
                "rule_name": "Test Alert - System Monitoring",
                "severity": "Medium",
                "description": "This is a test alert generated by the system",
                "agent_id": "000",
                "agent_name": "test-agent",
                "source_ip": "192.168.1.100",
                "target_host": "test-server",
                "timestamp": datetime.utcnow().isoformat()
            },
            timeout=5
        )
        
        if response.status_code == 200:
            print("Sample alert created successfully")
        else:
            print(f"Sample alert creation not available: {response.status_code}")
            
    except Exception as e:
        print(f"Sample alert creation failed: {e}")
    
    print()

if __name__ == "__main__":
    test_system_status()
    check_wazuh_status()
    create_sample_alert()
    
    print("=== Summary ===")
    print("If no alerts are being received, the most likely causes are:")
    print("1. No active Wazuh agents generating alerts")
    print("2. Wazuh Indexer not receiving alerts from agents")
    print("3. Time range filters are too narrow")
    print("4. Wazuh rules not configured to generate alerts")
    print()
    print("Recommendations:")
    print("- Check Wazuh agent status in the Wazuh Manager")
    print("- Verify Wazuh rules are generating alerts")
    print("- Check if agents are reporting to the Wazuh Manager")
    print("- Verify Wazuh Indexer is receiving and indexing alerts")
