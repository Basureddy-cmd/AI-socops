#!/usr/bin/env python3
"""
Data Consistency Verification Script

Verifies that data is consistent across all pages and endpoints
"""

import requests
import json
from datetime import datetime
import time

BASE_URL = "http://localhost:5000"
TIMEOUT = 5

def print_header(title):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}\n")

def print_section(title):
    print(f"\n{title}")
    print(f"{'-'*70}")

def check_endpoint(endpoint, description):
    """Check if endpoint is accessible and returns data"""
    try:
        response = requests.get(f"{BASE_URL}{endpoint}", timeout=TIMEOUT)
        if response.status_code == 200:
            data = response.json()
            print(f"✓ {description}")
            return data
        else:
            print(f"✗ {description} - Status {response.status_code}")
            return None
    except Exception as e:
        print(f"✗ {description} - {str(e)}")
        return None

def verify_dashboard():
    """Verify Dashboard data"""
    print_section("DASHBOARD DATA VERIFICATION")
    
    data = check_endpoint("/api/dashboard/overview", "Dashboard Overview")
    if not data:
        return False
    
    # Check required fields
    required_fields = ['total_alerts', 'critical_alerts', 'active_incidents', 'alert_timeline', 'severity_distribution']
    for field in required_fields:
        if field in data:
            print(f"  ✓ {field}: {data[field]}")
        else:
            print(f"  ✗ {field}: MISSING")
    
    return True

def verify_alerts():
    """Verify Alerts page data"""
    print_section("ALERTS PAGE DATA VERIFICATION")
    
    # Get stats
    stats = check_endpoint("/api/alerts/stats", "Alert Statistics")
    if stats:
        print(f"  Total Alerts: {stats.get('total_count', 'N/A')}")
        print(f"  New Alerts: {stats.get('new_count', 'N/A')}")
        print(f"  Assigned: {stats.get('assigned_count', 'N/A')}")
        print(f"  Critical: {stats.get('critical_count', 'N/A')}")
        
        # Verify consistency
        total = stats.get('total_count', 0)
        critical = stats.get('critical_count', 0)
        if critical <= total:
            print(f"  ✓ Critical ({critical}) <= Total ({total})")
        else:
            print(f"  ✗ Critical ({critical}) > Total ({total}) - INCONSISTENT")
    
    # Get alert list
    alerts = check_endpoint("/api/alerts?page=1&page_size=50", "Alert List")
    if alerts:
        alert_list = alerts.get('alerts', [])
        print(f"  Alerts on page 1: {len(alert_list)}")
        
        # Check for duplicates
        alert_ids = [a.get('alert_id') for a in alert_list]
        if len(alert_ids) == len(set(alert_ids)):
            print(f"  ✓ No duplicate alert IDs")
        else:
            print(f"  ✗ Duplicate alert IDs found")
        
        # Check status values
        statuses = set([a.get('status') for a in alert_list])
        valid_statuses = {'new', 'assigned', 'investigating', 'resolved', 'ignored', 'false_positive'}
        if statuses.issubset(valid_statuses):
            print(f"  ✓ All statuses valid: {statuses}")
        else:
            print(f"  ✗ Invalid statuses: {statuses - valid_statuses}")
        
        # Check severity values
        severities = set([a.get('severity') for a in alert_list])
        valid_severities = {'Critical', 'High', 'Medium', 'Low'}
        if severities.issubset(valid_severities):
            print(f"  ✓ All severities valid: {severities}")
        else:
            print(f"  ✗ Invalid severities: {severities - valid_severities}")
    
    return True

def verify_incidents():
    """Verify Incidents page data"""
    print_section("INCIDENTS PAGE DATA VERIFICATION")
    
    incidents = check_endpoint("/api/incidents?page=1&page_size=50", "Incident List")
    if incidents:
        incident_list = incidents.get('incidents', [])
        print(f"  Incidents on page 1: {len(incident_list)}")
        
        # Check status values
        statuses = set([i.get('status') for i in incident_list])
        valid_statuses = {'open', 'in_progress', 'closed'}
        if statuses.issubset(valid_statuses):
            print(f"  ✓ All statuses valid: {statuses}")
        else:
            print(f"  ✗ Invalid statuses: {statuses - valid_statuses}")
        
        # Check risk scores
        risk_scores = [i.get('risk_score', 0) for i in incident_list]
        if all(0 <= score <= 100 for score in risk_scores):
            print(f"  ✓ All risk scores 0-100")
        else:
            print(f"  ✗ Risk scores out of range: {[s for s in risk_scores if not (0 <= s <= 100)]}")
    
    return True

def verify_security_posture():
    """Verify Security Posture data"""
    print_section("SECURITY POSTURE DATA VERIFICATION")
    
    data = check_endpoint("/api/security-posture/overview", "Security Posture Overview")
    if data:
        # Check risk score
        risk_score = data.get('risk_score', -1)
        if 0 <= risk_score <= 100:
            print(f"  ✓ Risk Score: {risk_score} (valid)")
        else:
            print(f"  ✗ Risk Score: {risk_score} (invalid - should be 0-100)")
        
        # Check compliance score
        compliance_score = data.get('compliance_score', -1)
        if 0 <= compliance_score <= 100:
            print(f"  ✓ Compliance Score: {compliance_score} (valid)")
        else:
            print(f"  ✗ Compliance Score: {compliance_score} (invalid - should be 0-100)")
        
        # Check MTTR
        mttr = data.get('mttr', -1)
        if mttr > 0:
            print(f"  ✓ MTTR: {mttr} hours (valid)")
        else:
            print(f"  ✗ MTTR: {mttr} (invalid - should be > 0)")
    
    return True

def verify_vulnerabilities():
    """Verify Vulnerabilities data"""
    print_section("VULNERABILITIES DATA VERIFICATION")
    
    vulns = check_endpoint("/api/vulnerabilities?page=1&page_size=50", "Vulnerability List")
    if vulns:
        vuln_list = vulns.get('vulnerabilities', [])
        print(f"  Vulnerabilities on page 1: {len(vuln_list)}")
        
        # Check CVSS scores
        cvss_scores = [v.get('cvss_score', -1) for v in vuln_list]
        if all(0 <= score <= 10 for score in cvss_scores):
            print(f"  ✓ All CVSS scores 0-10")
        else:
            print(f"  ✗ CVSS scores out of range: {[s for s in cvss_scores if not (0 <= s <= 10)]}")
        
        # Check severity values
        severities = set([v.get('severity') for v in vuln_list])
        valid_severities = {'Critical', 'High', 'Medium', 'Low'}
        if severities.issubset(valid_severities):
            print(f"  ✓ All severities valid: {severities}")
        else:
            print(f"  ✗ Invalid severities: {severities - valid_severities}")
    
    return True

def verify_assets():
    """Verify Assets data"""
    print_section("ASSETS DATA VERIFICATION")
    
    assets = check_endpoint("/api/assets?page=1&page_size=50", "Asset List")
    if assets:
        asset_list = assets.get('assets', [])
        print(f"  Assets on page 1: {len(asset_list)}")
        
        # Check status values
        statuses = set([a.get('status') for a in asset_list])
        valid_statuses = {'active', 'inactive', 'decommissioned'}
        if statuses.issubset(valid_statuses):
            print(f"  ✓ All statuses valid: {statuses}")
        else:
            print(f"  ✗ Invalid statuses: {statuses - valid_statuses}")
        
        # Check IP addresses
        ips = [a.get('ip_address') for a in asset_list]
        if all(ip for ip in ips):
            print(f"  ✓ All assets have IP addresses")
        else:
            print(f"  ✗ Some assets missing IP addresses")
    
    return True

def verify_ml_suppression():
    """Verify ML Suppression data"""
    print_section("ML SUPPRESSION DATA VERIFICATION")
    
    data = check_endpoint("/api/alerts/suppression-stats", "Suppression Statistics")
    if data:
        patterns = data.get('patterns_learned', 0)
        suppressed = data.get('alerts_suppressed', 0)
        confidence = data.get('avg_confidence', 0)
        
        print(f"  Patterns Learned: {patterns}")
        print(f"  Alerts Suppressed: {suppressed}")
        print(f"  Avg Confidence: {confidence:.2f}")
        
        if 0 <= confidence <= 1:
            print(f"  ✓ Confidence valid (0-1)")
        else:
            print(f"  ✗ Confidence invalid: {confidence}")
    
    return True

def verify_cross_page_consistency():
    """Verify consistency across pages"""
    print_section("CROSS-PAGE CONSISTENCY VERIFICATION")
    
    # Get dashboard total
    dashboard = check_endpoint("/api/dashboard/overview", "Dashboard Total")
    dashboard_total = dashboard.get('total_alerts', 0) if dashboard else 0
    
    # Get alerts page total
    alerts_stats = check_endpoint("/api/alerts/stats", "Alerts Page Total")
    alerts_total = alerts_stats.get('total_count', 0) if alerts_stats else 0
    
    # Compare
    if dashboard_total == alerts_total:
        print(f"  ✓ Dashboard Total ({dashboard_total}) = Alerts Total ({alerts_total})")
    else:
        print(f"  ✗ Dashboard Total ({dashboard_total}) ≠ Alerts Total ({alerts_total})")
    
    # Check severity distribution
    if dashboard and 'severity_distribution' in dashboard:
        dist = dashboard['severity_distribution']
        total_from_dist = sum(dist.values())
        if total_from_dist == dashboard_total:
            print(f"  ✓ Severity Distribution sum ({total_from_dist}) = Total ({dashboard_total})")
        else:
            print(f"  ✗ Severity Distribution sum ({total_from_dist}) ≠ Total ({dashboard_total})")
    
    return True

def main():
    print_header("DATA CONSISTENCY VERIFICATION")
    print(f"Testing: {BASE_URL}")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Wait for backend to be ready
    print("\nWaiting for backend to be ready...")
    for i in range(10):
        try:
            response = requests.get(f"{BASE_URL}/api/alerts/stats", timeout=2)
            if response.status_code == 200:
                print("✓ Backend is ready\n")
                break
        except:
            pass
        if i < 9:
            print(f"  Attempt {i+1}/10... waiting...")
            time.sleep(1)
    else:
        print("✗ Backend is not responding. Please start the backend first.")
        print("  Run: python backend/app.py")
        return
    
    # Run verifications
    verify_dashboard()
    verify_alerts()
    verify_incidents()
    verify_security_posture()
    verify_vulnerabilities()
    verify_assets()
    verify_ml_suppression()
    verify_cross_page_consistency()
    
    print_header("VERIFICATION COMPLETE")
    print("Review results above to identify any data inconsistencies.")
    print("\nNext steps:")
    print("1. Check any ✗ items for issues")
    print("2. Review backend logs for errors")
    print("3. Verify database has correct data")
    print("4. Fix any inconsistencies found")

if __name__ == '__main__':
    main()
