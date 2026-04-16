# Page Data Flow - Visual Guide

## 1. DASHBOARD PAGE

```
┌─────────────────────────────────────────────────────────────┐
│                    DASHBOARD PAGE                           │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Total Alerts: 1,596  │ Critical: 3  │ Active Inc: 0 │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Severity Distribution                                │  │
│  │ ■ Critical: 3    ■ High: 1,593                       │  │
│  │ ■ Medium: 0      ■ Low: 0                           │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Top Alert Rules                                      │  │
│  │ 1. PAM: Multiple failed logins (150 alerts)         │  │
│  │ 2. sshd: brute force (200 alerts)                   │  │
│  │ 3. Web server 400 errors (300 alerts)               │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Top Affected Hosts                                   │  │
│  │ 1. Fidelis-internal-helpdesk (1,596 alerts)         │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            ↑
                            │
                    GET /api/dashboard/overview
                            │
        ┌───────────────────┴───────────────────┐
        │                                       │
   Query Wazuh API              Query PostgreSQL
   for alert stats              for incident stats
        │                                       │
        └───────────────────┬───────────────────┘
                            │
                    backend/routes/dashboard_api.py
                    get_dashboard_overview()
```

---

## 2. ALERTS PAGE

```
┌─────────────────────────────────────────────────────────────┐
│                    ALERTS PAGE                              │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Stats Card:                                          │  │
│  │ New: 1,596  │ Assigned: 0  │ Critical: 3  │ Total: 1,596 │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Filters: [Status ▼] [Severity ▼] [Assigned ▼] [Search]│  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Alert List (Page 1 of 32)                            │  │
│  │ ┌────────────────────────────────────────────────┐  │  │
│  │ │ ID: WAZUH-5551-8Aml-pwB                        │  │  │
│  │ │ Status: new  │ Severity: High                  │  │  │
│  │ │ Rule: PAM: Multiple failed logins              │  │  │
│  │ │ Host: Fidelis-internal-helpdesk                │  │  │
│  │ │ Source IP: 144.31.220.38                       │  │  │
│  │ │ Time: 2026-03-17T12:44:02                      │  │  │
│  │ └────────────────────────────────────────────────┘  │  │
│  │ ┌────────────────────────────────────────────────┐  │  │
│  │ │ ID: WAZUH-5551-5gml-pwB                        │  │  │
│  │ │ Status: new  │ Severity: High                  │  │  │
│  │ │ Rule: PAM: Multiple failed logins              │  │  │
│  │ │ Host: Fidelis-internal-helpdesk                │  │  │
│  │ │ Source IP: 144.31.220.38                       │  │  │
│  │ │ Time: 2026-03-17T12:44:02                      │  │  │
│  │ └────────────────────────────────────────────────┘  │  │
│  │ ... (50 alerts per page)                            │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Recent Incidents (Last 5)                            │  │
│  │ (Empty if no incidents created)                      │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            ↑
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
GET /api/alerts/stats  GET /api/alerts/...  GET /api/incidents/active
        │                   │                   │
        └───────────────────┼───────────────────┘
                            │
                    backend/routes/alert_api.py
                    get_alert_stats()
                    _get_wazuh_alerts()
```

---

## 3. INCIDENTS PAGE

```
┌─────────────────────────────────────────────────────────────┐
│                    INCIDENTS PAGE                           │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Incident Stats:                                      │  │
│  │ Active: 0  │ Investigating: 0  │ Resolved: 0  │ Closed: 0 │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Filters: [Status ▼] [Severity ▼] [Assigned ▼]       │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Incident List (Page 1 of 1)                          │  │
│  │ (Empty - no incidents created yet)                   │  │
│  │                                                      │  │
│  │ To create an incident:                               │  │
│  │ 1. Go to Alerts page                                 │  │
│  │ 2. Select an alert                                   │  │
│  │ 3. Click "Create Incident"                           │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            ↑
                            │
                GET /api/incidents/?page=1
                            │
                    backend/routes/incident_api.py
                    get_incidents()
```

---

## 4. SECURITY POSTURE PAGE

```
┌─────────────────────────────────────────────────────────────┐
│                SECURITY POSTURE PAGE                        │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Overall Security Score: 65/100                       │  │
│  │ ████████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Compliance Status:                                   │  │
│  │ PCI-DSS: 70/100  │ HIPAA: 60/100  │ SOC2: 75/100    │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Risk Metrics:                                        │  │
│  │ Critical: 5  │ High: 25  │ Medium: 100  │ Low: 500   │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            ↑
                            │
        GET /api/security-posture/overview
                            │
                    backend/routes/security_posture_api.py
```

---

## 5. VULNERABILITIES PAGE

```
┌─────────────────────────────────────────────────────────────┐
│                VULNERABILITIES PAGE                         │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Vulnerability Stats:                                 │  │
│  │ Total: 50  │ Critical: 5  │ High: 15  │ Medium: 20   │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Filters: [Severity ▼] [Status ▼] [Asset ▼]          │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Vulnerability List (Page 1 of 5)                     │  │
│  │ ┌────────────────────────────────────────────────┐  │  │
│  │ │ CVE-2024-1234: SQL Injection in Apache         │  │  │
│  │ │ Severity: Critical  │ CVSS: 9.8                │  │  │
│  │ │ Affected: host1, host2                         │  │  │
│  │ │ Status: open                                   │  │  │
│  │ └────────────────────────────────────────────────┘  │  │
│  │ ... (10 vulnerabilities per page)                   │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            ↑
                            │
        GET /api/vulnerabilities/?page=1
                            │
                    backend/routes/vulnerability_api.py
```

---

## 6. ASSETS PAGE

```
┌─────────────────────────────────────────────────────────────┐
│                    ASSETS PAGE                              │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Filters: [Status ▼] [Asset Type ▼]                  │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Asset List (Page 1 of 1)                             │  │
│  │ ┌────────────────────────────────────────────────┐  │  │
│  │ │ Hostname: Fidelis-internal-helpdesk            │  │  │
│  │ │ Status: online                                 │  │  │
│  │ │ Alerts: 1,596                                  │  │  │
│  │ │ Vulnerabilities: 5                             │  │  │
│  │ │ Last Seen: 2026-03-17T13:00:00                 │  │  │
│  │ └────────────────────────────────────────────────┘  │  │
│  │ ... (more assets)                                   │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            ↑
                            │
            GET /api/assets/?page=1
                            │
                    backend/routes/asset_api.py
```

---

## 7. COMPLIANCE PAGE

```
┌─────────────────────────────────────────────────────────────┐
│                  COMPLIANCE PAGE                            │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Compliance Frameworks:                               │  │
│  │ ┌────────────────────────────────────────────────┐  │  │
│  │ │ PCI-DSS: 70/100                                │  │  │
│  │ │ ████████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ │  │  │
│  │ │ Controls: 50 Pass, 20 Fail                     │  │  │
│  │ └────────────────────────────────────────────────┘  │  │
│  │ ┌────────────────────────────────────────────────┐  │  │
│  │ │ HIPAA: 60/100                                  │  │  │
│  │ │ ██████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ │  │  │
│  │ │ Controls: 40 Pass, 30 Fail                     │  │  │
│  │ └────────────────────────────────────────────────┘  │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            ↑
                            │
        GET /api/compliance/overview
                            │
                    backend/routes/compliance_api.py
```

---

## 8. MITRE ATT&CK PAGE

```
┌─────────────────────────────────────────────────────────────┐
│                MITRE ATT&CK PAGE                            │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ MITRE Tactics & Techniques:                          │  │
│  │                                                      │  │
│  │ Credential Access (450 alerts)                       │  │
│  │ ├─ T1110: Brute Force (400 alerts)                  │  │
│  │ ├─ T1078: Valid Accounts (50 alerts)                │  │
│  │                                                      │  │
│  │ Reconnaissance (300 alerts)                          │  │
│  │ ├─ T1595.002: Scanning (300 alerts)                 │  │
│  │                                                      │  │
│  │ Execution (100 alerts)                               │  │
│  │ ├─ T1059: Command Line (100 alerts)                 │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            ↑
                            │
            GET /api/mitre/overview
                            │
                    backend/routes/mitre_api.py
```

---

## Data Consistency Check

```
Dashboard                    Alerts Page              Incidents Page
┌──────────────────┐        ┌──────────────────┐     ┌──────────────────┐
│ Total: 1,596     │        │ Stats Card:      │     │ Incident Count:  │
│ Critical: 3      │   ←→   │ Total: 1,596     │ ←→  │ 0 (if no         │
│ High: 1,593      │        │ Critical: 3      │     │ incidents        │
│ Active Inc: 0    │        │ New: 1,596       │     │ created)         │
└──────────────────┘        └──────────────────┘     └──────────────────┘
        ↑                            ↑                        ↑
        │                            │                        │
        └────────────────────────────┴────────────────────────┘
                            │
                    All should match!
                    If they don't, data is inconsistent
```

---

## Summary

Each page pulls data from a specific backend endpoint:
- **Dashboard**: Aggregated stats from all alerts
- **Alerts**: Detailed list of individual alerts
- **Incidents**: Escalated incidents created from alerts
- **Security Posture**: Compliance and risk metrics
- **Vulnerabilities**: Vulnerability data
- **Assets**: Monitored hosts and their metrics
- **Compliance**: Compliance framework status
- **MITRE ATT&CK**: Tactics and techniques used in alerts

All data should be consistent across pages. If numbers don't match, check the backend logs.
