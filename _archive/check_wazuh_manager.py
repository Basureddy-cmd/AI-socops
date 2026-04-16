#!/usr/bin/env python3
"""
Check Wazuh manager info and available endpoints
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from core.wazuh_client import WazuhClient

def check_wazuh_manager():
    """Check Wazuh manager capabilities"""
    print("🔍 Checking Wazuh Manager Capabilities...")
    
    # Create client
    client = WazuhClient()
    
    # Authenticate first
    if not client.authenticate():
        print("❌ Authentication failed!")
        return
    
    print(f"✅ Authentication successful!")
    
    # Check manager info
    try:
        manager_info = client.api_request("/manager/info")
        if manager_info:
            print(f"📋 Wazuh Manager Info:")
            print(f"  Version: {manager_info.get('data', {}).get('version', 'Unknown')}")
            print(f"  Build: {manager_info.get('data', {}).get('build', 'Unknown')}")
            print(f"  Type: {manager_info.get('data', {}).get('type', 'Unknown')}")
            print(f"  Cluster: {manager_info.get('data', {}).get('cluster', 'Unknown')}")
            
            # Check if specific endpoints are available
            print(f"\n🔍 Checking available endpoints...")
            
            # Test root endpoint
            root_response = client.api_request("/")
            if root_response:
                print(f"✅ Root endpoint available")
                print(f"  Response keys: {list(root_response.keys())}")
            
            # Test API info endpoint
            api_info = client.api_request("/api/info")
            if api_info:
                print(f"✅ API info endpoint available")
                print(f"  Response keys: {list(api_info.keys())}")
            
            # Test specific endpoints that might work
            test_endpoints = [
                "/agents",
                "/agents/summary", 
                "/groups",
                "/groups/summary",
                "/rules",
                "/decoders",
                "/decoders/summary",
                "/syscheck",
                "/syscheck/summary",
                "/security/assessment",
                "/security/assessment/summary"
            ]
            
            for endpoint in test_endpoints:
                response = client.api_request(endpoint)
                if response:
                    print(f"✅ {endpoint}: Available")
                else:
                    print(f"❌ {endpoint}: Not available")
            
        else:
            print(f"❌ Failed to get manager info")
            
    except Exception as e:
        print(f"❌ Error checking manager: {e}")

if __name__ == "__main__":
    check_wazuh_manager()
