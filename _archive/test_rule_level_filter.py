#!/usr/bin/env python3
"""
Test script to verify rule level filtering (≥ 7) is working correctly
"""
import requests
import json

def test_rule_level_filtering():
    """Test that Alert Triage only shows alerts with rule level >= 7"""
    
    print("🔍 Testing Rule Level Filtering (≥ 7)")
    print("=" * 50)
    
    try:
        # Get alerts from triage queue
        print("1. Fetching alerts from triage queue...")
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=20')
        
        if response.status_code == 200:
            data = response.json()
            if data['success'] and data['alerts']:
                alerts = data['alerts']
                print(f"   ✅ Found {len(alerts)} alerts")
                
                # Check rule levels
                high_priority_count = 0
                low_priority_count = 0
                rule_levels = []
                
                for alert in alerts:
                    rule_level = alert.get('rule_level', 0)
                    rule_levels.append(rule_level)
                    
                    if rule_level >= 7:
                        high_priority_count += 1
                    else:
                        low_priority_count += 1
                
                print(f"\n📊 Rule Level Analysis:")
                print(f"   • High Priority (≥7): {high_priority_count} alerts")
                print(f"   • Low Priority (<7): {low_priority_count} alerts")
                print(f"   • Rule Levels Found: {sorted(set(rule_levels))}")
                
                # Show sample alerts
                print(f"\n📋 Sample Alerts:")
                for i, alert in enumerate(alerts[:5]):
                    severity = alert.get('severity', 'Unknown')
                    rule_level = alert.get('rule_level', 0)
                    rule_name = alert.get('rule_name', 'Unknown')
                    print(f"   {i+1}. Level {rule_level} | {severity} | {rule_name[:50]}...")
                
                # Verify filtering
                if low_priority_count == 0:
                    print(f"\n✅ FILTERING WORKING: All alerts have rule level ≥ 7")
                else:
                    print(f"\n⚠️  FILTERING ISSUE: Found {low_priority_count} alerts with rule level < 7")
                    
                # Show severity distribution
                severity_counts = {}
                for alert in alerts:
                    severity = alert.get('severity', 'Unknown')
                    severity_counts[severity] = severity_counts.get(severity, 0) + 1
                
                print(f"\n🚨 Severity Distribution:")
                for severity, count in sorted(severity_counts.items()):
                    print(f"   • {severity}: {count} alerts")
                
            else:
                print("   ❌ No alerts found in triage queue")
        else:
            print(f"   ❌ HTTP Error: {response.status_code}")
            print(f"   Response: {response.text}")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")

def test_severity_mapping():
    """Test that rule levels are correctly mapped to severity"""
    print(f"\n2. Testing Severity Mapping...")
    
    # Expected mapping:
    # Level 12+: Critical
    # Level 7-11: High  
    # Level 4-6: Medium
    # Level 0-3: Low
    
    try:
        response = requests.get('http://localhost:5000/api/alerts?page=1&page_size=10')
        if response.status_code == 200:
            data = response.json()
            if data['success'] and data['alerts']:
                print("   ✅ Checking severity mapping...")
                
                mapping_correct = True
                for alert in data['alerts']:
                    rule_level = alert.get('rule_level', 0)
                    severity = alert.get('severity', 'Unknown')
                    
                    expected_severity = 'Unknown'
                    if rule_level >= 12:
                        expected_severity = 'Critical'
                    elif rule_level >= 7:
                        expected_severity = 'High'
                    elif rule_level >= 4:
                        expected_severity = 'Medium'
                    else:
                        expected_severity = 'Low'
                    
                    if severity != expected_severity:
                        print(f"   ⚠️  Mapping issue: Level {rule_level} → {severity} (expected {expected_severity})")
                        mapping_correct = False
                
                if mapping_correct:
                    print("   ✅ Severity mapping is correct")
                else:
                    print("   ❌ Severity mapping has issues")
            else:
                print("   ❌ No alerts to test mapping")
        else:
            print(f"   ❌ HTTP Error: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

if __name__ == "__main__":
    test_rule_level_filtering()
    test_severity_mapping()
    
    print("\n" + "=" * 50)
    print("🎯 Expected Results:")
    print("   • All alerts should have rule level ≥ 7")
    print("   • Severity should be High or Critical only")
    print("   • No Low or Medium severity alerts should appear")
    print("   • This focuses SOC analysts on actionable threats")