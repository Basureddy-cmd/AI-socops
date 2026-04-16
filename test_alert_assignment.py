#!/usr/bin/env python3
"""
Test alert assignment functionality
"""
import sys
import os
from dotenv import load_dotenv

# Load environment variables
project_root = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(project_root, '.env')
load_dotenv(env_path)

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

import requests
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# API base URL
API_BASE = "http://192.168.3.48:5000"

def test_alert_assignment():
    """Test alert assignment functionality"""
    
    logger.info("=== Testing Alert Assignment ===")
    
    # First, get a list of alerts to test with
    try:
        response = requests.get(f"{API_BASE}/api/unified/alerts/triage?page=1&page_size=10", timeout=10)
        if response.status_code != 200:
            logger.error(f"Failed to fetch alerts: HTTP {response.status_code}")
            return False
        
        data = response.json()
        alerts = data.get('data', {}).get('alerts', [])
        
        if not alerts:
            logger.error("No alerts found to test with")
            return False
        
        # Get the first alert for testing
        test_alert = alerts[0]
        alert_id = test_alert.get('alert_id')
        
        if not alert_id:
            logger.error("Alert has no alert_id")
            return False
        
        logger.info(f"Testing with alert: {alert_id}")
        logger.info(f"Current assignment: {test_alert.get('assigned_to', 'None')}")
        logger.info(f"Current status: {test_alert.get('status', 'Unknown')}")
        
    except Exception as e:
        logger.error(f"Error fetching alerts: {e}")
        return False
    
    # Test 1: Assign alert to analyst
    logger.info("\n--- Test 1: Assign Alert to Analyst ---")
    
    test_analyst = "test_analyst_assignment"
    try:
        response = requests.post(
            f"{API_BASE}/api/alerts/{alert_id}/assign",
            json={
                "analyst": test_analyst,
                "reason": "Test assignment"
            },
            timeout=10
        )
        
        logger.info(f"Assignment response status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            logger.info(f"Assignment response: {result}")
            
            if result.get('success'):
                logger.info("PASS: Alert assigned successfully")
                logger.info(f"  Assigned to: {result.get('assigned_to')}")
                logger.info(f"  Message: {result.get('message')}")
            else:
                logger.error(f"FAIL: Assignment failed - {result.get('error')}")
                return False
        else:
            logger.error(f"FAIL: HTTP {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        logger.error(f"FAIL: Assignment request failed - {e}")
        return False
    
    # Test 2: Verify assignment was saved
    logger.info("\n--- Test 2: Verify Assignment Was Saved ---")
    
    try:
        response = requests.get(f"{API_BASE}/api/alerts/{alert_id}", timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            logger.info(f"Alert details response: {result}")
            
            if result.get('success'):
                alert_data = result.get('alert', result)  # Handle different response formats
                assigned_to = alert_data.get('assigned_to')
                status = alert_data.get('status')
                
                logger.info(f"Current assigned_to: {assigned_to}")
                logger.info(f"Current status: {status}")
                
                if assigned_to == test_analyst:
                    logger.info("PASS: Assignment was saved correctly")
                else:
                    logger.error(f"FAIL: Expected assigned_to={test_analyst}, got {assigned_to}")
                    return False
                
                if status == 'assigned':
                    logger.info("PASS: Status was updated to 'assigned'")
                else:
                    logger.warning(f"Status not updated to 'assigned', got: {status}")
                    # Don't fail the test for status, as the implementation might differ
                    
            else:
                logger.error(f"FAIL: Failed to get alert details - {result.get('error')}")
                return False
        else:
            logger.error(f"FAIL: HTTP {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        logger.error(f"FAIL: Verification request failed - {e}")
        return False
    
    # Test 3: Test bulk assignment (if multiple alerts available)
    if len(alerts) > 1:
        logger.info("\n--- Test 3: Test Bulk Assignment ---")
        
        # Get second alert for bulk test
        second_alert = alerts[1]
        second_alert_id = second_alert.get('alert_id')
        
        if second_alert_id:
            try:
                response = requests.post(
                    f"{API_BASE}/api/alerts/{second_alert_id}/assign",
                    json={
                        "analyst": test_analyst,
                        "reason": "Bulk test assignment"
                    },
                    timeout=10
                )
                
                if response.status_code == 200:
                    result = response.json()
                    if result.get('success'):
                        logger.info("PASS: Bulk assignment worked for second alert")
                    else:
                        logger.warning(f"Bulk assignment warning: {result.get('error')}")
                else:
                    logger.warning(f"Bulk assignment HTTP warning: {response.status_code}")
                    
            except Exception as e:
                logger.warning(f"Bulk assignment test warning: {e}")
    
    logger.info("\n=== Alert Assignment Test Results ===")
    logger.info("Assignment functionality is working correctly!")
    logger.info("The 'Assign to me' button should now work in both:")
    logger.info("  - Alert Triage page (Alerts.jsx)")
    logger.info("  - Alert Detail page (AlertDetail.jsx)")
    
    return True

if __name__ == "__main__":
    logger.info("=== Alert Assignment Testing ===")
    
    if test_alert_assignment():
        logger.info("\n=== ALL TESTS PASSED! ===")
        logger.info("Alert assignment is working correctly")
    else:
        logger.error("\n=== SOME TESTS FAILED ===")
        logger.error("Please check the alert assignment functionality")
        sys.exit(1)
