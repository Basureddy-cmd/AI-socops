#!/usr/bin/env python3
"""
Test the complete Alert Triage → AlertDetail → False Positive workflow
"""
import requests
import json

def test_complete_workflow():
    """Test the complete workflow"""
    
    print("🔍 Testing Complete Alert Triage Workflow")
    print("=" * 60)
    
    # Step 1: Get alerts from triage queue
    print("1. Fetching alerts from triage queue...")
    try:
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=3')
        if response.status_code == 200:
            data = response.json()
            if data['success'] and data['alerts']:
                alert = data['alerts'][0]
                alert_id = alert['alert_id']
                print(f"   ✅ Found alert: {alert_id}")
                print(f"   📋 Rule: {alert['rule_name']}")
                print(f"   🚨 Severity: {alert['severity']}")
                print(f"   📍 Source IP: {alert.get('source_ip', 'N/A')}")
                
                # Step 2: Get alert details (simulate clicking "Investigate")
                print(f"\n2. Getting detailed alert information...")
                detail_response = requests.get(f'http://localhost:5000/api/alerts/{alert_id}')
                if detail_response.status_code == 200:
                    detail_data = detail_response.json()
                    if detail_data['success']:
                        print(f"   ✅ Alert details retrieved")
                        print(f"   📝 Description: {detail_data['alert']['description']}")
                        
                        # Check IOCs
                        iocs = detail_data.get('iocs', {})
                        if iocs:
                            print(f"   🔍 IOCs found:")
                            for ioc_type, values in iocs.items():
                                if values:
                                    print(f"      - {ioc_type}: {len(values)} items")
                        else:
                            print(f"   ℹ️  No IOCs extracted")
                        
                        # Step 3: Test false positive marking
                        print(f"\n3. Testing false positive marking...")
                        fp_response = requests.post(f'http://localhost:5000/api/alerts/{alert_id}/false-positive', 
                            json={
                                'analyst': 'workflow_test_user',
                                'reason': 'Testing complete workflow - false positive',
                                'learn_pattern': True
                            },
                            headers={'Content-Type': 'application/json'}
                        )
                        
                        if fp_response.status_code == 200:
                            fp_data = fp_response.json()
                            if fp_data.get('success'):
                                print(f"   ✅ False positive marked successfully!")
                                print(f"   🧠 Pattern learned: {fp_data.get('pattern_learned', False)}")
                                if fp_data.get('pattern_id'):
                                    print(f"   🆔 Pattern ID: {fp_data['pattern_id']}")
                                
                                # Step 4: Test incident creation
                                print(f"\n4. Testing incident creation...")
                                incident_response = requests.post(f'http://localhost:5000/api/alerts/{alert_id}/promote', 
                                    json={
                                        'title': f'Test Incident from {alert["rule_name"]}',
                                        'description': 'Testing workflow incident creation',
                                        'analyst': 'workflow_test_user'
                                    },
                                    headers={'Content-Type': 'application/json'}
                                )
                                
                                if incident_response.status_code == 200:
                                    incident_data = incident_response.json()
                                    if incident_data.get('success'):
                                        print(f"   ✅ Incident created successfully!")
                                        print(f"   🎫 Incident ID: {incident_data['incident_id']}")
                                    else:
                                        print(f"   ⚠️  Incident creation failed: {incident_data.get('error')}")
                                else:
                                    print(f"   ❌ Incident creation HTTP error: {incident_response.status_code}")
                                
                            else:
                                print(f"   ❌ False positive failed: {fp_data.get('error')}")
                        else:
                            print(f"   ❌ False positive HTTP error: {fp_response.status_code}")
                            print(f"   📄 Response: {fp_response.text}")
                    else:
                        print(f"   ❌ Alert details failed: {detail_data.get('error')}")
                else:
                    print(f"   ❌ Alert details HTTP error: {detail_response.status_code}")
            else:
                print("   ❌ No alerts found in triage queue")
        else:
            print(f"   ❌ Triage queue HTTP error: {response.status_code}")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")

def test_pattern_suppression():
    """Test if patterns are actually suppressing similar alerts"""
    print(f"\n5. Testing pattern suppression...")
    try:
        # Get current patterns
        response = requests.get('http://localhost:5000/api/alerts/false-positive/patterns')
        if response.status_code == 200:
            data = response.json()
            if data['success'] and data['patterns']:
                pattern = data['patterns'][0]  # Get first pattern
                print(f"   📋 Testing with pattern: {pattern['pattern_id']}")
                print(f"   🔧 Rule ID: {pattern['rule_id']}")
                
                # Test suppression check
                test_alert = {
                    'alert_id': 'TEST-SUPPRESSION-001',
                    'rule_id': pattern['rule_id'],
                    'source_ip': pattern.get('source_ip'),
                    'username': pattern.get('username')
                }
                
                suppression_response = requests.post('http://localhost:5000/api/alerts/check-suppression',
                    json={'alert_data': test_alert},
                    headers={'Content-Type': 'application/json'}
                )
                
                if suppression_response.status_code == 200:
                    suppression_data = suppression_response.json()
                    if suppression_data['success']:
                        result = suppression_data['suppression_result']
                        print(f"   ✅ Suppression check completed")
                        print(f"   🎯 Action: {result['action']}")
                        print(f"   📊 Confidence: {result['confidence']}")
                        print(f"   💭 Reason: {result['reason']}")
                    else:
                        print(f"   ❌ Suppression check failed: {suppression_data.get('error')}")
                else:
                    print(f"   ❌ Suppression check HTTP error: {suppression_response.status_code}")
            else:
                print("   ℹ️  No patterns available for testing")
        else:
            print(f"   ❌ Pattern fetch HTTP error: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

if __name__ == "__main__":
    test_complete_workflow()
    test_pattern_suppression()
    
    print("\n" + "=" * 60)
    print("🎉 Workflow test completed!")
    print("\n📋 Summary:")
    print("   • Alert Triage Queue: Lists alerts for investigation")
    print("   • Alert Detail Page: Shows comprehensive alert information")
    print("   • False Positive: Marks alerts and learns patterns")
    print("   • Incident Creation: Promotes alerts to incidents")
    print("   • Pattern Suppression: Automatically suppresses similar alerts")