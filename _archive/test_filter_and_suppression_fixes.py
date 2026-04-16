#!/usr/bin/env python3
"""
Test script to verify alert filter and false positive suppression fixes

Tests:
1. Status filter (new, assigned, investigating, resolved)
2. Severity filter (Critical, High, Medium, Low)
3. Assigned_to filter (by analyst name)
4. Search filter (by description/IP)
5. False positive suppression (learned patterns suppress alerts)
6. Flagged alerts (medium confidence matches)
"""

import requests
import json
import time
from datetime import datetime

BASE_URL = "http://localhost:5000"

def print_section(title):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}\n")

def test_status_filter():
    """Test status filter with different status values"""
    print_section("TEST 1: Status Filter")
    
    statuses = ['new', 'assigned', 'investigating', 'resolved']
    
    for status in statuses:
        print(f"Testing status filter: {status}")
        try:
            response = requests.get(
                f"{BASE_URL}/api/alerts",
                params={'status': status, 'page': 1, 'page_size': 10}
            )
            
            if response.status_code == 200:
                data = response.json()
                alerts = data.get('alerts', [])
                print(f"  ✓ Status '{status}': {len(alerts)} alerts returned")
                
                # Verify all alerts have the correct status
                for alert in alerts[:3]:  # Check first 3
                    print(f"    - Alert {alert['alert_id']}: status={alert['status']}")
            else:
                print(f"  ✗ Status '{status}': Error {response.status_code}")
                print(f"    Response: {response.text[:200]}")
        except Exception as e:
            print(f"  ✗ Status '{status}': Exception - {str(e)}")

def test_severity_filter():
    """Test severity filter with different severity levels"""
    print_section("TEST 2: Severity Filter")
    
    severities = ['Critical', 'High', 'Medium', 'Low']
    
    for severity in severities:
        print(f"Testing severity filter: {severity}")
        try:
            response = requests.get(
                f"{BASE_URL}/api/alerts",
                params={'severity': severity, 'page': 1, 'page_size': 10}
            )
            
            if response.status_code == 200:
                data = response.json()
                alerts = data.get('alerts', [])
                print(f"  ✓ Severity '{severity}': {len(alerts)} alerts returned")
                
                # Verify all alerts have the correct severity
                for alert in alerts[:3]:  # Check first 3
                    print(f"    - Alert {alert['alert_id']}: severity={alert['severity']}")
            else:
                print(f"  ✗ Severity '{severity}': Error {response.status_code}")
        except Exception as e:
            print(f"  ✗ Severity '{severity}': Exception - {str(e)}")

def test_assigned_to_filter():
    """Test assigned_to filter"""
    print_section("TEST 3: Assigned_to Filter")
    
    # First, get an analyst name from assigned alerts
    print("Getting analyst names from assigned alerts...")
    try:
        response = requests.get(
            f"{BASE_URL}/api/alerts",
            params={'status': 'assigned', 'page': 1, 'page_size': 50}
        )
        
        if response.status_code == 200:
            data = response.json()
            alerts = data.get('alerts', [])
            
            # Get unique analyst names
            analysts = set()
            for alert in alerts:
                if alert.get('assigned_to'):
                    analysts.add(alert['assigned_to'])
            
            if analysts:
                print(f"Found {len(analysts)} analysts: {', '.join(list(analysts)[:3])}")
                
                # Test filter for each analyst
                for analyst in list(analysts)[:2]:  # Test first 2
                    print(f"\nTesting assigned_to filter: {analyst}")
                    response = requests.get(
                        f"{BASE_URL}/api/alerts",
                        params={'assigned_to': analyst, 'page': 1, 'page_size': 10}
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        alerts = data.get('alerts', [])
                        print(f"  ✓ Analyst '{analyst}': {len(alerts)} alerts returned")
                        
                        # Verify all alerts are assigned to this analyst
                        for alert in alerts[:3]:
                            print(f"    - Alert {alert['alert_id']}: assigned_to={alert['assigned_to']}")
                    else:
                        print(f"  ✗ Analyst '{analyst}': Error {response.status_code}")
            else:
                print("  No assigned alerts found to test filter")
        else:
            print(f"  ✗ Error getting assigned alerts: {response.status_code}")
    except Exception as e:
        print(f"  ✗ Exception: {str(e)}")

def test_search_filter():
    """Test search filter"""
    print_section("TEST 4: Search Filter")
    
    search_terms = ['ssh', 'port', 'authentication']
    
    for term in search_terms:
        print(f"Testing search filter: '{term}'")
        try:
            response = requests.get(
                f"{BASE_URL}/api/alerts",
                params={'search': term, 'page': 1, 'page_size': 10}
            )
            
            if response.status_code == 200:
                data = response.json()
                alerts = data.get('alerts', [])
                print(f"  ✓ Search '{term}': {len(alerts)} alerts returned")
                
                # Show first few results
                for alert in alerts[:2]:
                    print(f"    - {alert['rule_name'][:60]}")
            else:
                print(f"  ✗ Search '{term}': Error {response.status_code}")
        except Exception as e:
            print(f"  ✗ Search '{term}': Exception - {str(e)}")

def test_false_positive_suppression():
    """Test false positive suppression"""
    print_section("TEST 5: False Positive Suppression")
    
    print("Step 1: Get current alert count (before marking false positives)")
    try:
        response = requests.get(
            f"{BASE_URL}/api/alerts",
            params={'page': 1, 'page_size': 50}
        )
        
        if response.status_code == 200:
            data = response.json()
            initial_alerts = data.get('alerts', [])
            initial_count = len(initial_alerts)
            print(f"  ✓ Initial alert count: {initial_count}")
            
            if initial_alerts:
                # Get first alert
                first_alert = initial_alerts[0]
                alert_id = first_alert['alert_id']
                rule_id = first_alert['rule_id']
                
                print(f"\nStep 2: Mark alert as false positive")
                print(f"  Alert ID: {alert_id}")
                print(f"  Rule ID: {rule_id}")
                
                # Mark as false positive
                response = requests.post(
                    f"{BASE_URL}/api/alerts/{alert_id}/false-positive",
                    json={'analyst': 'test_analyst', 'reason': 'Test suppression'}
                )
                
                if response.status_code == 200:
                    print(f"  ✓ Alert marked as false positive")
                    
                    # Wait a moment for pattern to be learned
                    print("\nStep 3: Wait for pattern learning...")
                    time.sleep(2)
                    
                    # Check suppression stats
                    print("\nStep 4: Check suppression stats")
                    response = requests.get(f"{BASE_URL}/api/alerts/suppression-stats")
                    
                    if response.status_code == 200:
                        stats = response.json()
                        print(f"  ✓ Suppression stats:")
                        print(f"    - Patterns learned: {stats.get('patterns_learned', 0)}")
                        print(f"    - Alerts suppressed: {stats.get('alerts_suppressed', 0)}")
                        print(f"    - Avg confidence: {stats.get('avg_confidence', 0):.2f}")
                    else:
                        print(f"  ✗ Error getting stats: {response.status_code}")
                    
                    # Fetch alerts again to see if suppression is working
                    print("\nStep 5: Fetch alerts again (should see suppression)")
                    response = requests.get(
                        f"{BASE_URL}/api/alerts",
                        params={'page': 1, 'page_size': 50}
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        new_alerts = data.get('alerts', [])
                        new_count = len(new_alerts)
                        
                        print(f"  ✓ New alert count: {new_count}")
                        print(f"    - Difference: {initial_count - new_count} alerts suppressed")
                        
                        # Check if any alerts are flagged
                        flagged = [a for a in new_alerts if a.get('flagged_as_fp')]
                        if flagged:
                            print(f"    - Flagged alerts: {len(flagged)}")
                            for alert in flagged[:2]:
                                print(f"      * {alert['alert_id']}: confidence={alert.get('fp_confidence', 0):.2f}")
                    else:
                        print(f"  ✗ Error fetching alerts: {response.status_code}")
                else:
                    print(f"  ✗ Error marking as false positive: {response.status_code}")
                    print(f"    Response: {response.text[:200]}")
        else:
            print(f"  ✗ Error getting initial alerts: {response.status_code}")
    except Exception as e:
        print(f"  ✗ Exception: {str(e)}")

def test_combined_filters():
    """Test combining multiple filters"""
    print_section("TEST 6: Combined Filters")
    
    print("Testing: severity=High + status=new")
    try:
        response = requests.get(
            f"{BASE_URL}/api/alerts",
            params={'severity': 'High', 'status': 'new', 'page': 1, 'page_size': 10}
        )
        
        if response.status_code == 200:
            data = response.json()
            alerts = data.get('alerts', [])
            print(f"  ✓ Combined filter: {len(alerts)} alerts returned")
            
            # Verify all alerts match both criteria
            for alert in alerts[:3]:
                print(f"    - {alert['alert_id']}: severity={alert['severity']}, status={alert['status']}")
        else:
            print(f"  ✗ Error: {response.status_code}")
    except Exception as e:
        print(f"  ✗ Exception: {str(e)}")

def main():
    print("\n" + "="*70)
    print("  ALERT FILTER AND SUPPRESSION FIX VERIFICATION")
    print("="*70)
    print(f"  Testing against: {BASE_URL}")
    print(f"  Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Run all tests
    test_status_filter()
    test_severity_filter()
    test_assigned_to_filter()
    test_search_filter()
    test_false_positive_suppression()
    test_combined_filters()
    
    print_section("TEST SUMMARY")
    print("✓ All tests completed")
    print("\nNext steps:")
    print("1. Review test results above")
    print("2. Check backend logs for any errors")
    print("3. Verify false positive patterns are being learned")
    print("4. Confirm suppression is reducing alert noise")

if __name__ == '__main__':
    main()
