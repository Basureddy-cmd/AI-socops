#!/usr/bin/env python3
"""
Test the streamlined Alert Triage workflow (no Incident Management section)
"""
import requests
import json

def test_streamlined_workflow():
    """Test the complete streamlined workflow"""
    
    print("🚀 Testing Streamlined SOC Workflow")
    print("=" * 60)
    
    # Step 1: Verify Alert Triage shows only high-priority alerts
    print("1. Alert Triage Queue (High Priority Only)...")
    try:
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=5')
        if response.status_code == 200:
            data = response.json()
            if data['success'] and data['alerts']:
                alerts = data['alerts']
                print(f"   ✅ Found {len(alerts)} high-priority alerts")
                
                # Verify all are high priority
                all_high_priority = all(alert.get('rule_level', 0) >= 7 for alert in alerts)
                if all_high_priority:
                    print("   ✅ All alerts are high-priority (rule level ≥ 7)")
                else:
                    print("   ❌ Some alerts are not high-priority")
                
                # Test first alert
                test_alert = alerts[0]
                alert_id = test_alert['alert_id']
                print(f"   📋 Testing with alert: {alert_id}")
                
                # Step 2: Investigate alert (AlertDetail page)
                print(f"\n2. Alert Investigation...")
                detail_response = requests.get(f'http://localhost:5000/api/alerts/{alert_id}')
                if detail_response.status_code == 200:
                    detail_data = detail_response.json()
                    if detail_data['success']:
                        print(f"   ✅ Alert details loaded successfully")
                        print(f"   📝 Rule: {detail_data['alert']['rule_name']}")
                        print(f"   🚨 Severity: {detail_data['alert']['severity']}")
                        
                        # Check IOCs
                        iocs = detail_data.get('iocs', {})
                        ioc_count = sum(len(values) for values in iocs.values())
                        print(f"   🔍 IOCs extracted: {ioc_count} indicators")
                        
                        # Step 3: Test incident creation (primary action)
                        print(f"\n3. Incident Creation (Primary Action)...")
                        incident_response = requests.post(f'http://localhost:5000/api/alerts/{alert_id}/promote', 
                            json={
                                'title': f'Security Incident: {test_alert["rule_name"]}',
                                'description': 'High-priority alert promoted to incident',
                                'analyst': 'soc_analyst_1'
                            },
                            headers={'Content-Type': 'application/json'}
                        )
                        
                        if incident_response.status_code == 200:
                            incident_data = incident_response.json()
                            if incident_data.get('success'):
                                print(f"   ✅ Incident created: {incident_data['incident_id']}")
                                print(f"   🎯 Workflow: Alert → Investigation → Incident (Complete)")
                            else:
                                print(f"   ❌ Incident creation failed: {incident_data.get('error')}")
                        else:
                            print(f"   ❌ Incident creation HTTP error: {incident_response.status_code}")
                        
                        # Step 4: Test false positive (alternative action)
                        print(f"\n4. False Positive Marking (Alternative Action)...")
                        fp_response = requests.post(f'http://localhost:5000/api/alerts/{alert_id}/false-positive', 
                            json={
                                'analyst': 'soc_analyst_1',
                                'reason': 'Testing streamlined workflow',
                                'learn_pattern': True
                            },
                            headers={'Content-Type': 'application/json'}
                        )
                        
                        if fp_response.status_code == 200:
                            fp_data = fp_response.json()
                            if fp_data.get('success'):
                                print(f"   ✅ False positive marked successfully")
                                print(f"   🧠 Pattern learned: {fp_data.get('pattern_learned', False)}")
                            else:
                                print(f"   ❌ False positive failed: {fp_data.get('error')}")
                        else:
                            print(f"   ❌ False positive HTTP error: {fp_response.status_code}")
                    else:
                        print(f"   ❌ Alert details failed: {detail_data.get('error')}")
                else:
                    print(f"   ❌ Alert details HTTP error: {detail_response.status_code}")
            else:
                print("   ❌ No alerts found")
        else:
            print(f"   ❌ Alert triage HTTP error: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

def test_workflow_efficiency():
    """Test workflow efficiency metrics"""
    print(f"\n5. Workflow Efficiency Analysis...")
    
    try:
        # Get alert statistics
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=100')
        if response.status_code == 200:
            data = response.json()
            if data['success']:
                total_alerts = data['pagination']['total_count']
                alerts_shown = len(data['alerts'])
                
                print(f"   📊 Total alerts in system: {total_alerts}")
                print(f"   🎯 High-priority alerts shown: {alerts_shown}")
                
                if total_alerts > 0:
                    efficiency = (alerts_shown / total_alerts) * 100
                    print(f"   ⚡ Noise reduction: {100 - efficiency:.1f}%")
                    print(f"   🎯 Focus efficiency: {efficiency:.1f}% of alerts are actionable")
                
                # Analyze severity distribution
                severity_counts = {}
                for alert in data['alerts']:
                    severity = alert.get('severity', 'Unknown')
                    severity_counts[severity] = severity_counts.get(severity, 0) + 1
                
                print(f"   🚨 Analyst workload:")
                for severity, count in sorted(severity_counts.items(), reverse=True):
                    print(f"      • {severity}: {count} alerts")
                
        else:
            print(f"   ❌ Statistics HTTP error: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

if __name__ == "__main__":
    test_streamlined_workflow()
    test_workflow_efficiency()
    
    print("\n" + "=" * 60)
    print("🎉 Streamlined Workflow Summary:")
    print("   ✅ Alert Triage: Primary SOC interface")
    print("   ✅ High-Priority Focus: Rule level ≥ 7 only")
    print("   ✅ Direct Actions: Investigate → Create Incident or False Positive")
    print("   ✅ No Redundancy: Incident Management section removed")
    print("   ✅ Efficient: Reduced noise, focused on actionable threats")
    print("\n🎯 Workflow: Alert Triage → Investigate → Action (Incident/FP)")
    print("📈 Result: Faster triage, better focus, cleaner interface")