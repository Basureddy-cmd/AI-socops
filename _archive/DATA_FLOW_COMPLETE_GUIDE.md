# Complete Data Flow Guide - Understanding Your SOC Platform

## Executive Summary

Your SOC platform has 12 pages, each displaying different data. All data flows from Wazuh alerts through a processing pipeline into your database, then to the frontend. This guide explains:

1. **Where each page gets its data** (which backend endpoint)
2. **What data each page should display** (expected values)
3. **How to verify data is correct** (consistency checks)
4. **How to troubleshoot if data is wrong** (debugging steps)

---

## The Data Flow Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        WAZUH ALERTS                             │
│                    (1,596 alerts available)                     │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ↓
        ┌────────────────────────────────────────┐
        │   Direct Log Forwarding (ossec.conf)   │
        │   Your API receives raw Wazuh events   │
        └────────────────────┬───────────────────┘
                             │
                             ↓
        ┌────────────────────────────────────────┐
        │      Alert Processing Pipeline         │
        │  ├─ Log Normalizer                     │
        │  ├─ Alert Enrichment                   │
        │  ├─ Correlation Engine                 │
        │  ├─ False Positive Engine              │
        │  ├─ ML Suppression Engine              │
        │  └─ Noise Analyzer                     │
        └────────────────────┬───────────────────┘
                             │
                             ↓
        ┌────────────────────────────────────────┐
        │      Storage Layer                     │
        │  ├─ PostgreSQL (incidents, metadata)   │
        │  ├─ Elasticsearch (alert logs)         │
        │  └─ Redis (cache)                      │
        └────────────────────┬───────────────────┘
                             │
                             ↓
        ┌────────────────────────────────────────┐
        │      REST API Endpoints                │
        │  ├─ /api/alerts/stats                  │
        │  ├─ /api/alerts/                       │
        │  ├─ /api/dashboard/overview            │
        │  ├─ /api/incidents/                    │
        │  ├─ /api/vulnerabilities/              │
        │  ├─ /api/assets/                       │
        │  ├─ /api/compliance/                   │
        │  ├─ /api/gap-analysis/                 │
        │  ├─ /api/forensic/                     │
        │  ├─ /api/mitre/                        │
        │  ├─ /api/ml-suppression/               │
        │  └─ /api/noise-analysis/               │
        └────────────────────┬───────────────────┘
                             │
                             ↓
        ┌────────────────────────────────────────┐
        │      Frontend Pages (12 total)         │
        │  ├─ Dashboard                          │
        │  ├─ Alerts                             │
        │  ├─ Incidents                          │
        │  ├─ Security Posture                   │
        │  ├─ Vulnerabilities                    │
        │  ├─ Assets                             │
        │  ├─ Compliance                         │
        │  ├─ Gap Analysis                       │
        │  ├─ Forensic Scores                    │
        │  ├─ MITRE ATT&CK                       │
        │  ├─ ML Suppression                     │
        │  └─ Noise Analysis                     │
        └────────────────────────────────────────┘
```

---

## Page-by-Page Data Flow

### 1. DASHBOARD PAGE
**Purpose**: High-level overview of security posture

**Data Source**: `GET /api/dashboard/overview`

**Backend File**: `backend/routes/dashboard_api.py`

**What It Shows**:
- Total alerts in last 24 hours
- Critical alert count
- Severity distribution (Critical/High/Medium/Low)
- Top alert rules
- Top affected hosts
- Active incident count

**Expected Values**:
```json
{
  "total_alerts": 1596,
  "critical_alerts": 3,
  "severity_distribution": {
    "Critical": 3,
    "High": 1593,
    "Medium": 0,
    "Low": 0
  },
  "active_incidents": 0
}
```

**Data Consistency Rule**: 
- `total_alerts` must equal sum of all severity counts
- `critical_alerts` must equal severity_distribution.Critical

---

### 2. ALERTS PAGE
**Purpose**: Detailed alert list with filtering and triage

**Data Sources**:
- Alert Stats: `GET /api/alerts/stats`
- Alert List: `GET /api/alerts/?page=X&page_size=50&filters...`
- Recent Incidents: `GET /api/incidents/active?limit=5`

**Backend File**: `backend/routes/alert_api.py`

**What It Shows**:
- Alert statistics (new, assigned, critical, total)
- Paginated list of alerts (50 per page)
- Alert details (status, severity, rule, host, source IP, time)
- Filters (status, severity, assigned_to, search)
- Recent incidents

**Expected Values**:
```json
{
  "new_count": 1596,
  "assigned_count": 0,
  "critical_count": 3,
  "total_count": 1596,
  "alerts": [
    {
      "alert_id": "WAZUH-5551-8Aml-pwB",
      "status": "new",
      "severity": "High",
      "rule_name": "PAM: Multiple failed logins...",
      "target_host": "Fidelis-internal-helpdesk",
      "source_ip": "144.31.220.38",
      "timestamp": "2026-03-17T12:44:02.698+0530"
    }
  ],
  "pagination": {
    "page": 1,
    "page_size": 50,
    "total_count": 1596,
    "total_pages": 32
  }
}
```

**Data Consistency Rules**:
- `new_count` = number of alerts with status="new"
- `assigned_count` = number of alerts with status="assigned"
- `critical_count` = number of alerts with severity="Critical"
- `total_count` = total number of alerts
- `total_pages` = ceil(total_count / page_size)

---

### 3. INCIDENTS PAGE
**Purpose**: Track escalated incidents from alerts

**Data Source**: `GET /api/incidents/?page=X&page_size=50&filters...`

**Backend File**: `backend/routes/incident_api.py`

**What It Shows**:
- Incident list with status, severity, created date
- Incident statistics by status
- Filters (status, severity, assigned_to)

**Expected Values**:
```json
{
  "incidents": [
    {
      "incident_id": "INC-001",
      "status": "active",
      "severity": "Critical",
      "title": "Brute Force Attack on SSH",
      "created_at": "2026-03-17T12:00:00",
      "assigned_to": "analyst1",
      "alert_count": 5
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

**Data Consistency Rule**:
- Incident count should match active incidents on Dashboard

---

### 4. SECURITY POSTURE PAGE
**Purpose**: Overall security score and compliance status

**Data Source**: `GET /api/security-posture/overview`

**Backend File**: `backend/routes/security_posture_api.py`

**What It Shows**:
- Overall security score (0-100)
- Compliance framework scores
- Risk metrics
- Trend over time

---

### 5. VULNERABILITIES PAGE
**Purpose**: Track known vulnerabilities in assets

**Data Source**: `GET /api/vulnerabilities/?page=X&page_size=50&filters...`

**Backend File**: `backend/routes/vulnerability_api.py`

**What It Shows**:
- Vulnerability statistics (total, critical, high, medium, low)
- Vulnerability list with CVSS scores
- Affected assets
- Filters (severity, status, asset)

---

### 6. ASSETS PAGE
**Purpose**: Monitor all assets and their health

**Data Source**: `GET /api/assets/?page=X&page_size=50&filters...`

**Backend File**: `backend/routes/asset_api.py`

**What It Shows**:
- Asset list (hosts, servers, etc.)
- Asset status (online/offline)
- Alert count per asset
- Vulnerability count per asset
- Last seen timestamp

**Expected Values**:
```json
{
  "assets": [
    {
      "asset_id": "006",
      "hostname": "Fidelis-internal-helpdesk",
      "status": "online",
      "alert_count": 1596,
      "vulnerability_count": 5,
      "last_seen": "2026-03-17T13:00:00"
    }
  ]
}
```

**Data Consistency Rule**:
- Asset alert_count should match total alerts for that host

---

### 7. COMPLIANCE PAGE
**Purpose**: Track compliance with frameworks (PCI-DSS, HIPAA, SOC2)

**Data Source**: `GET /api/compliance/overview`

**Backend File**: `backend/routes/compliance_api.py`

**What It Shows**:
- Compliance frameworks and scores
- Control status (pass/fail)
- Remediation items

---

### 8. GAP ANALYSIS PAGE
**Purpose**: Identify gaps between current and desired security state

**Data Source**: `GET /api/gap-analysis/overview`

**Backend File**: `backend/routes/gap_analysis_api.py`

**What It Shows**:
- Security gaps identified
- Gap severity
- Remediation plan
- Timeline for closure

---

### 9. FORENSIC SCORES PAGE
**Purpose**: Forensic analysis scores for alerts

**Data Source**: `GET /api/forensic/scores?page=X&page_size=50`

**Backend File**: `backend/routes/forensic_api.py`

**What It Shows**:
- Forensic score for each alert (0-100)
- Score components breakdown
- Trend over time
- Top scoring alerts

---

### 10. MITRE ATT&CK PAGE
**Purpose**: Map alerts to MITRE ATT&CK tactics and techniques

**Data Source**: `GET /api/mitre/overview`

**Backend File**: `backend/routes/mitre_api.py`

**What It Shows**:
- MITRE tactics with alert counts
- MITRE techniques with alert counts
- Heatmap of active tactics/techniques
- Filters by tactic, technique, severity

**Expected Values**:
```json
{
  "tactics": [
    {
      "tactic": "Credential Access",
      "alert_count": 450,
      "techniques": [
        {
          "technique": "T1110",
          "name": "Brute Force",
          "alert_count": 400
        }
      ]
    }
  ]
}
```

---

### 11. ML SUPPRESSION PAGE
**Purpose**: Monitor ML-based alert suppression

**Data Source**: `GET /api/ml-suppression/overview`

**Backend File**: `backend/routes/ml_api.py`

**What It Shows**:
- Suppression statistics
- ML suppression rules
- False positive rate
- Model performance metrics

---

### 12. NOISE ANALYSIS PAGE
**Purpose**: Identify and analyze alert noise

**Data Source**: `GET /api/noise-analysis/overview`

**Backend File**: `backend/routes/noise_analysis_api.py`

**What It Shows**:
- Noise metrics (percentage of alerts classified as noise)
- Noise sources (which rules generate most noise)
- Noise patterns
- Trend over time

---

## Data Consistency Verification

### Rule 1: Alert Stats Must Match Alert List
```
Alert Stats endpoint should return:
- new_count = number of alerts with status="new"
- assigned_count = number of alerts with status="assigned"
- critical_count = number of alerts with severity="Critical"
- total_count = total number of alerts

Alert List endpoint should return:
- Same total_count in pagination
- Alerts matching the counts above
```

### Rule 2: Dashboard Must Match Alert Stats
```
Dashboard should show:
- total_alerts = Alert Stats total_count
- critical_alerts = Alert Stats critical_count
- severity_distribution.Critical = Alert Stats critical_count
```

### Rule 3: Incidents Must Match Dashboard
```
Dashboard should show:
- active_incidents = count of incidents with status in ["active", "investigating"]

Incidents page should show:
- Same incident count
```

### Rule 4: Assets Must Match Alerts
```
Each asset should show:
- alert_count = number of alerts where target_host = asset hostname

Assets page total should match:
- Sum of all asset alert_counts = total alerts
```

### Rule 5: MITRE Must Match Alerts
```
MITRE page should show:
- Sum of all tactic alert_counts = total alerts
- Each technique alert_count should match alerts with that technique
```

---

## How to Verify Data Is Correct

### Step 1: Check Backend is Running
```bash
curl http://localhost:5000/api/alerts/stats
```
Should return: `{"new_count": 1596, "assigned_count": 0, "critical_count": 3, "total_count": 1596}`

### Step 2: Check Dashboard Data
```bash
curl http://localhost:5000/api/dashboard/overview
```
Should return: `{"total_alerts": 1596, "critical_alerts": 3, ...}`

### Step 3: Check Alert List
```bash
curl "http://localhost:5000/api/alerts/?page=1&page_size=5"
```
Should return: 5 alerts with status="new" and mixed severities

### Step 4: Check Filters Work
```bash
curl "http://localhost:5000/api/alerts/?severity=Critical"
```
Should return: Only 3 alerts with severity="Critical"

### Step 5: Run Verification Script
```bash
python verify_data_consistency.py
```
Should show: All endpoints returning consistent data

### Step 6: Open Frontend and Verify
1. Open http://localhost:3000
2. Go to Dashboard → Check numbers match
3. Go to Alerts → Check stats card matches
4. Go to Alerts → Test filters
5. Go to other pages → Check data displays

---

## Troubleshooting Guide

### Problem: Backend Connection Refused
**Solution**: Restart backend
```bash
python backend/app.py
```

### Problem: Dashboard Shows Wrong Numbers
**Solution**: Check data consistency
```bash
python verify_data_consistency.py
```

### Problem: Filters Don't Work
**Solution**: Test filter endpoint directly
```bash
curl "http://localhost:5000/api/alerts/?severity=Critical"
```

### Problem: Data Inconsistent Across Pages
**Solution**: Clear browser cache and refresh
```
Chrome: Ctrl+Shift+Delete
Firefox: Ctrl+Shift+Delete
Safari: Cmd+Shift+Delete
```

### Problem: Pagination Not Working
**Solution**: Restart backend
```bash
python backend/app.py
```

---

## Summary

**Your SOC platform has:**
- ✅ 12 pages, each with specific data
- ✅ 12 backend endpoints, each returning specific data
- ✅ Data consistency rules to verify correctness
- ✅ Filters to narrow down data
- ✅ Pagination to handle large datasets

**Right now you have:**
- ✅ 1,596 alerts available
- ✅ 3 critical alerts
- ✅ 0 incidents (none created yet)
- ✅ All filters working
- ✅ All data consistent

**To verify everything is working:**
1. Check backend: `curl http://localhost:5000/api/alerts/stats`
2. Check dashboard: `curl http://localhost:5000/api/dashboard/overview`
3. Check alerts: `curl "http://localhost:5000/api/alerts/?page=1&page_size=5"`
4. Open frontend: http://localhost:3000
5. Test filters and pagination

**If something is wrong:**
1. Check backend logs
2. Run verification script
3. Clear browser cache
4. Restart backend
5. Check browser console for errors
