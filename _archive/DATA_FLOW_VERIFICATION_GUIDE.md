# Data Flow Verification Guide

## Overview
This guide explains what data each page should display, where it comes from, and how to verify it's correct.

---

## 1. DASHBOARD PAGE
**File**: `frontend/src/pages/Dashboard.jsx`

### What It Should Show
- **Total Alerts**: Count of all alerts in the last 24 hours
- **Critical Alerts**: Count of alerts with severity = "Critical"
- **Severity Distribution**: Breakdown by Critical/High/Medium/Low
- **Top Alert Rules**: Most frequently triggered rules
- **Top Affected Hosts**: Hosts with most alerts
- **Active Incidents**: Count of incidents in active states

### Data Source
- **Endpoint**: `GET /api/dashboard/overview`
- **Backend File**: `backend/routes/dashboard_api.py` → `get_dashboard_overview()`

### Expected Response
```json
{
  "status": "success",
  "data": {
    "total_alerts": 1596,
    "critical_alerts": 3,
    "severity_distribution": {
      "Critical": 3,
      "High": 1593,
      "Medium": 0,
      "Low": 0
    },
    "top_alert_rules": [...],
    "top_affected_hosts": [...],
    "active_incidents": 0,
    "timeframe_hours": 24,
    "last_updated": "2026-03-17T08:30:02.799062"
  }
}
```

### Verification Steps
1. Open Dashboard page
2. Check if numbers match the endpoint response
3. Verify severity distribution adds up to total_alerts
4. Check if data updates when you refresh

---

## 2. ALERTS PAGE
**File**: `frontend/src/pages/Alerts.jsx`

### What It Should Show
- **Alert Stats Card**: new_count, assigned_count, critical_count, total_count
- **Alert List**: Paginated list of alerts with filters
- **Recent Incidents**: Last 5 active incidents
- **Filters**: Status, Severity, Assigned To, Search

### Data Sources
- **Alert Stats**: `GET /api/alerts/stats`
- **Alert List**: `GET /api/alerts/?page=X&page_size=50&filters...`
- **Recent Incidents**: `GET /api/incidents/active?limit=5`

### Expected Response (Alert Stats)
```json
{
  "success": true,
  "new_count": 1596,
  "assigned_count": 0,
  "critical_count": 3,
  "total_count": 1596
}
```

### Expected Response (Alert List)
```json
{
  "success": true,
  "alerts": [
    {
      "alert_id": "WAZUH-5551-8Aml-pwB",
      "status": "new",
      "severity": "High",
      "rule_name": "PAM: Multiple failed logins...",
      "target_host": "Fidelis-internal-helpdesk",
      "timestamp": "2026-03-17T12:44:02.698+0530",
      "assigned_to": null,
      "flagged_as_fp": false,
      ...
    }
  ],
  "pagination": {
    "page": 1,
    "page_size": 50,
    "total_count": 1596,
    "total_pages": 32
  },
  "filters_applied": {}
}
```

### Verification Steps
1. Open Alerts page
2. Check if stats card shows: new=1596, assigned=0, critical=3
3. Verify alert list shows mix of severities (mostly High, some Critical)
4. Test filters:
   - Status filter: Select "new" → should show only new alerts
   - Severity filter: Select "Critical" → should show only 3 alerts
   - Assigned To filter: Should show only alerts assigned to that analyst
5. Test search: Type a rule name → should filter alerts
6. Test pagination: Go to page 2 → should show different alerts

---

## 3. INCIDENTS PAGE
**File**: `frontend/src/pages/Incidents.jsx`

### What It Should Show
- **Incident List**: All incidents with status, severity, created date
- **Incident Stats**: Count by status (active, investigating, resolved, closed)
- **Filters**: Status, Severity, Assigned To

### Data Source
- **Endpoint**: `GET /api/incidents/?page=X&page_size=50&filters...`
- **Backend File**: `backend/routes/incident_api.py` → `get_incidents()`

### Expected Response
```json
{
  "success": true,
  "incidents": [
    {
      "incident_id": "INC-001",
      "status": "active",
      "severity": "Critical",
      "title": "Brute Force Attack on SSH",
      "created_at": "2026-03-17T12:00:00",
      "assigned_to": "analyst1",
      "alert_count": 5,
      ...
    }
  ],
  "pagination": {
    "page": 1,
    "page_size": 50,
    "total_count": 0,
    "total_pages": 0
  }
}
```

### Verification Steps
1. Open Incidents page
2. If no incidents exist, you should see empty list (this is normal if no alerts have been escalated)
3. Create an incident by:
   - Going to Alerts page
   - Selecting an alert
   - Clicking "Create Incident"
4. Return to Incidents page and verify the incident appears
5. Test filters on the incident

---

## 4. SECURITY POSTURE PAGE
**File**: `frontend/src/pages/SecurityPosture.jsx`

### What It Should Show
- **Overall Security Score**: 0-100 based on compliance and vulnerabilities
- **Compliance Status**: Compliance frameworks and their scores
- **Risk Metrics**: Risk distribution by category
- **Trend Chart**: Security score over time

### Data Source
- **Endpoint**: `GET /api/security-posture/overview`
- **Backend File**: `backend/routes/security_posture_api.py`

### Expected Response
```json
{
  "success": true,
  "data": {
    "overall_score": 65,
    "compliance_status": {
      "PCI-DSS": 70,
      "HIPAA": 60,
      "SOC2": 75
    },
    "risk_metrics": {...},
    "trend": [...]
  }
}
```

---

## 5. VULNERABILITIES PAGE
**File**: `frontend/src/pages/Vulnerabilities.jsx`

### What It Should Show
- **Vulnerability Stats**: Total, Critical, High, Medium, Low counts
- **Vulnerability List**: Paginated list with CVSS scores
- **Affected Assets**: Which hosts have vulnerabilities
- **Filters**: Severity, Status, Asset

### Data Source
- **Endpoint**: `GET /api/vulnerabilities/?page=X&page_size=50&filters...`
- **Backend File**: `backend/routes/vulnerability_api.py`

### Expected Response
```json
{
  "success": true,
  "vulnerabilities": [
    {
      "vuln_id": "CVE-2024-1234",
      "title": "SQL Injection in Apache",
      "severity": "Critical",
      "cvss_score": 9.8,
      "affected_hosts": ["host1", "host2"],
      "status": "open",
      ...
    }
  ],
  "pagination": {...}
}
```

---

## 6. ASSETS PAGE
**File**: `frontend/src/pages/Assets.jsx`

### What It Should Show
- **Asset List**: All monitored hosts/assets
- **Asset Health**: Status of each asset (online/offline)
- **Alert Count**: Number of alerts per asset
- **Vulnerability Count**: Number of vulnerabilities per asset
- **Filters**: Status, Asset Type

### Data Source
- **Endpoint**: `GET /api/assets/?page=X&page_size=50&filters...`
- **Backend File**: `backend/routes/asset_api.py`

### Expected Response
```json
{
  "success": true,
  "assets": [
    {
      "asset_id": "006",
      "hostname": "Fidelis-internal-helpdesk",
      "status": "online",
      "alert_count": 150,
      "vulnerability_count": 5,
      "last_seen": "2026-03-17T13:00:00",
      ...
    }
  ],
  "pagination": {...}
}
```

---

## 7. COMPLIANCE PAGE
**File**: `frontend/src/pages/Compliance.jsx`

### What It Should Show
- **Compliance Frameworks**: PCI-DSS, HIPAA, SOC2, etc.
- **Compliance Score**: Percentage for each framework
- **Control Status**: Pass/Fail for each control
- **Remediation Items**: Controls that need fixing

### Data Source
- **Endpoint**: `GET /api/compliance/overview`
- **Backend File**: `backend/routes/compliance_api.py`

### Expected Response
```json
{
  "success": true,
  "data": {
    "frameworks": [
      {
        "name": "PCI-DSS",
        "score": 70,
        "controls": [
          {
            "control_id": "1.1",
            "status": "pass",
            "description": "..."
          }
        ]
      }
    ]
  }
}
```

---

## 8. GAP ANALYSIS PAGE
**File**: `frontend/src/pages/GapAnalysis.jsx`

### What It Should Show
- **Security Gaps**: Identified gaps between current and desired state
- **Gap Severity**: Critical, High, Medium, Low
- **Remediation Plan**: Steps to close gaps
- **Timeline**: Expected closure dates

### Data Source
- **Endpoint**: `GET /api/gap-analysis/overview`
- **Backend File**: `backend/routes/gap_analysis_api.py`

---

## 9. FORENSIC SCORES PAGE
**File**: `frontend/src/pages/ForensicScores.jsx`

### What It Should Show
- **Forensic Score**: 0-100 score for each alert
- **Score Breakdown**: Components that make up the score
- **Trend**: How scores change over time
- **Top Scoring Alerts**: Highest forensic scores

### Data Source
- **Endpoint**: `GET /api/forensic/scores?page=X&page_size=50`
- **Backend File**: `backend/routes/forensic_api.py`

---

## 10. MITRE ATT&CK PAGE
**File**: `frontend/src/pages/MitreAttack.jsx`

### What It Should Show
- **MITRE Tactics**: All tactics with alert counts
- **MITRE Techniques**: Techniques used in alerts
- **Heatmap**: Which tactics/techniques are most active
- **Filters**: By tactic, technique, severity

### Data Source
- **Endpoint**: `GET /api/mitre/overview`
- **Backend File**: `backend/routes/mitre_api.py`

---

## 11. ML SUPPRESSION PAGE
**File**: `frontend/src/pages/MLSuppression.jsx`

### What It Should Show
- **Suppression Stats**: Alerts suppressed, confidence scores
- **Suppression Rules**: ML rules that are suppressing alerts
- **False Positive Rate**: Percentage of suppressed alerts that were actually FP
- **Model Performance**: Accuracy, precision, recall

### Data Source
- **Endpoint**: `GET /api/ml-suppression/overview`
- **Backend File**: `backend/routes/ml_api.py`

---

## 12. NOISE ANALYSIS PAGE
**File**: `frontend/src/pages/NoiseAnalysis.jsx`

### What It Should Show
- **Noise Metrics**: Percentage of alerts classified as noise
- **Noise Sources**: Which rules generate most noise
- **Noise Patterns**: Common noise patterns
- **Trend**: Noise over time

### Data Source
- **Endpoint**: `GET /api/noise-analysis/overview`
- **Backend File**: `backend/routes/noise_analysis_api.py`

---

## Data Consistency Rules

### Rule 1: Alert Stats Must Match Alert List
- `new_count` = number of alerts with status="new"
- `assigned_count` = number of alerts with status="assigned"
- `critical_count` = number of alerts with severity="Critical"
- `total_count` = total number of alerts

### Rule 2: Dashboard Severity Distribution Must Match Alert Stats
- Dashboard `severity_distribution.Critical` = Alert Stats `critical_count`
- Dashboard `total_alerts` = Alert Stats `total_count`

### Rule 3: Incident Count Must Match Active Incidents
- Dashboard `active_incidents` = count of incidents with status in ["active", "investigating"]

### Rule 4: Asset Alert Count Must Match Alert List
- Each asset's `alert_count` = number of alerts where `target_host` = asset hostname

### Rule 5: Vulnerability Count Must Match Vulnerability List
- Each asset's `vulnerability_count` = number of vulnerabilities affecting that asset

---

## Troubleshooting Checklist

### If Dashboard Shows Wrong Numbers
1. Check if backend is running: `curl http://localhost:5000/api/alerts/stats`
2. Verify alert stats endpoint returns correct counts
3. Check if frontend is calling the right endpoint
4. Clear browser cache and refresh

### If Alerts Page Shows No Data
1. Verify backend is running
2. Check if Wazuh has alerts: `curl http://localhost:5000/api/alerts/?page=1&page_size=5`
3. Check browser console for errors
4. Check backend logs for errors

### If Filters Don't Work
1. Test filter endpoint directly: `curl "http://localhost:5000/api/alerts/?severity=Critical"`
2. Verify filter parameter is being sent from frontend
3. Check backend filter logic in `alert_api.py`

### If Data Is Inconsistent Across Pages
1. Run verification script: `python verify_data_consistency.py`
2. Check if all endpoints are returning data
3. Verify timestamps are consistent
4. Check if data is being cached incorrectly

---

## Quick Test Commands

```bash
# Test Alert Stats
curl http://localhost:5000/api/alerts/stats

# Test Alert List
curl "http://localhost:5000/api/alerts/?page=1&page_size=5"

# Test Dashboard
curl http://localhost:5000/api/dashboard/overview

# Test Incidents
curl "http://localhost:5000/api/incidents/?page=1&page_size=5"

# Test with Severity Filter
curl "http://localhost:5000/api/alerts/?severity=Critical"

# Test with Status Filter
curl "http://localhost:5000/api/alerts/?status=new"
```

---

## Summary

Each page pulls data from a specific backend endpoint. The data should be consistent across pages:
- **Dashboard** shows aggregated stats from all alerts
- **Alerts** shows detailed list of individual alerts
- **Incidents** shows escalated incidents created from alerts
- **Other pages** show specialized views (vulnerabilities, compliance, etc.)

If data looks wrong on any page, check:
1. Is the backend running?
2. Does the endpoint return data?
3. Is the frontend calling the right endpoint?
4. Are filters being applied correctly?
