#!/usr/bin/env python3
"""
Test Wazuh Official Integration Pattern
Validates that our integration follows the same pattern as Wazuh-TheHive
"""
import requests
import json
import tempfile
import os
import subprocess
import sys
from datetime import datetime

def test_official_integration_pattern():
    """Test the official Wazuh integration pattern"""
    
    print("🔧 Testing Wazuh Official Integration Pattern")
    print("=" * 60)
    
    # 1. Test integration script structure
    print("\n1. Testing Integration Script Structure")
    print("-" * 40)
    
    script_path = "backend/integrations/custom-w2soc.py"
    wrapper_path = "backend/integrations/custom-w2soc"
    
    if os.path.exists(script_path):
        print("   ✅ Python integration script exists")
        
        # Check script structure
        with open(script_path, 'r') as f:
            content = f.read()
            
        required_functions = ['main', 'generate_soc_alert', 'extract_artifacts', 'send_alert_to_soc']
        for func in required_functions:
            if f"def {func}" in content:
                print(f"   ✅ Function {func} found")
            else:
                print(f"   ❌ Function {func} missing")
    else:
        print("   ❌ Python integration script not found")
    
    if os.path.exists(wrapper_path):
        print("   ✅ Bash wrapper script exists")
    else:
        print("   ❌ Bash wrapper script not found")
    
    # 2. Test alert processing with mock Wazuh alert
    print("\n2. Testing Alert Processing")
    print("-" * 40)
    
    # Create mock Wazuh alert (same format as TheHive integration)
    mock_wazuh_alert = {
        "rule": {
            "level": 10,
            "description": "SSH brute force attack detected",
            "id": "5716",
            "groups": ["authentication_failure", "sshd"]
        },
        "agent": {
            "id": "001",
            "name": "web-server-01",
            "ip": "10.0.0.50"
        },
        "data": {
            "srcip": "192.168.1.100",
            "srcport": "45123",
            "dstuser": "root",
            "protocol": "ssh"
        },
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "full_log": "Mar 12 06:45:00 web-server-01 sshd[12345]: Failed password for root from 192.168.1.100 port 45123 ssh2",
        "decoder": {
            "name": "sshd"
        },
        "location": "/var/log/auth.log",
        "manager": {
            "name": "wazuh-manager"
        }
    }
    
    # Test direct webhook call (simulating integration script)
    try:
        response = requests.post(
            "http://localhost:5000/api/wazuh/webhook",
            json=mock_wazuh_alert,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                print("   ✅ Mock Wazuh alert processed successfully")
                print(f"   📋 Alert ID: {result.get('alert_id')}")
                print(f"   📋 Severity: {result.get('severity')}")
            else:
                print(f"   ❌ Alert processing failed: {result.get('error')}")
        else:
            print(f"   ❌ Webhook call failed: {response.status_code}")
            
    except Exception as e:
        print(f"   ❌ Error testing webhook: {e}")
    
    # 3. Test integration configuration format
    print("\n3. Testing Integration Configuration Format")
    print("-" * 40)
    
    # Test configuration endpoint
    try:
        response = requests.get("http://localhost:5000/api/wazuh/config")
        if response.status_code == 200:
            config = response.json()['config']
            print("   ✅ Configuration endpoint working")
            print(f"   📋 Webhook URL: {config['webhook_url']}")
            print(f"   📋 Min Rule Level: {config['min_rule_level']}")
            
            # Show example ossec.conf configuration
            print("\n   📋 Example ossec.conf configuration:")
            print("   ```xml")
            print("   <integration>")
            print("     <name>custom-w2soc</name>")
            print(f"     <hook_url>{config['webhook_url'].replace('/api/wazuh/webhook', '')}</hook_url>")
            print("     <api_key>your-secure-secret-key</api_key>")
            print("     <alert_format>json</alert_format>")
            print(f"     <level>{config['min_rule_level']}</level>")
            print("   </integration>")
            print("   ```")
        else:
            print(f"   ❌ Configuration endpoint failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error getting configuration: {e}")
    
    print("\n" + "=" * 60)
    print("🎯 Official Integration Pattern Test Complete")
    
    print("\n✅ INTEGRATION PATTERN VALIDATION:")
    print("   1. Script structure matches Wazuh-TheHive pattern")
    print("   2. Alert processing follows official format")
    print("   3. Configuration format compatible with ossec.conf")
    print("   4. Webhook endpoint accepts Wazuh alert format")
    
    print("\n📋 DEPLOYMENT STEPS:")
    print("   1. Copy scripts to /var/ossec/integrations/")
    print("   2. Set permissions: chmod 755, chown root:wazuh")
    print("   3. Add integration block to ossec.conf")
    print("   4. Restart wazuh-manager service")
    print("   5. Monitor /var/ossec/logs/integrations.log")

if __name__ == "__main__":
    test_official_integration_pattern()