# Expected Page Displays - What You Should See Right Now

## Current System State
- **Backend**: Running ✅
- **Wazuh Alerts**: 1,596 available
- **Incidents**: 0 (none created yet)
- **Time Range**: Last 24 hours

---

## 1. DASHBOARD PAGE

### What You Should See

**Top Section - Key Metrics**
```
┌─────────────────────────────────────────────────────────────┐
│  Total Alerts: 1,596  │  Critical: 3  │  Active Incidents: 0 │
└─────────────────────────────────────────────────────────────┘
```

**Severity Distribution Chart**
```
Critical: 3 (0.2%)    ■
High: 1,593 (99.8%)   ████████████████████████████████████████
Medium: 0 (0%)        
Low: 0 (0%)           
```

**Top Alert Rules**
```
1. Multiple web server 400 error codes from same source ip - 300 alerts
2. sshd: brute force trying to get access to the system - 200 alerts
3. PAM: Multiple failed logins in a small period of time - 150 alerts
4. (other rules with fewer alerts)
```

**Top Affected Hosts**
```
1. Fidelis-internal-helpdesk - 1,596 alerts
```

**Active Incidents**
```
0 incidents (none created yet)
```

### If You See Something Different
- **Empty dashboard**: Backend not running → Restart with `python backend/app.py`
- **Wrong numbers**: Data inconsistency → Run `python verify_data_consistency.py`
- **No charts**: Frontend error → Check browser console (F12)

---

## 2. ALERTS PAGE

### What You Should See

**Alert Stats Card**
```
┌──────────────────────────────────────────────────────────┐
│  New: 1,596  │  Assigned: 0  │  Critical: 3  │  Total: 1,596 │
└──────────────────────────────────────────────────────────┘
```

**Filter Bar**
```
[Status ▼]  [Severity ▼]  [Assigned To ▼]  [Search...]
```

**Alert List (First 5 of 1,596)**
```
┌─────────────────────────────────────────────────────────────┐
│ Alert 1                                                     │
│ ID: WAZUH-5551-8Aml-pwB                                     │
│ Status: new  │ Severity: High  │ Rule Level: 10             │
│ Rule: PAM: Multiple failed logins in a small period of time │
│ Host: Fidelis-internal-helpdesk                             │
│ Source IP: 144.31.220.38                                    │
│ Time: 2026-03-17T12:44:02                                   │
│ Assigned To: (unassigned)                                   │
│ False Positive: No                                          │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ Alert 2                                                     │
│ ID: WAZUH-5551-5gml-pwB                                     │
│ Status: new  │ Severity: High  │ Rule Level: 10             │
│ Rule: PAM: Multiple failed logins in a small period of time │
│ Host: Fidelis-internal-helpdesk                             │
│ Source IP: 144.31.220.38                                    │
│ Time: 2026-03-17T12:44:02                                   │
│ Assigned To: (unassigned)                                   │
│ False Positive: No                                          │
└─────────────────────────────────────────────────────────────┘

(... 3 more alerts on this page)
```

**Pagination**
```
Page 1 of 32  [< Previous]  [1] [2] [3] ... [32]  [Next >]
Showing 50 alerts per page
```

**Recent Incidents Section**
```
(Empty - no incidents created yet)
To create an incident, select an alert and click "Create Incident"
```

### Testing Filters

**Test 1: Severity Filter**
1. Click [Severity ▼]
2. Select "Critical"
3. Should show only 3 alerts (all Critical)
4. Stats card should update to show: Critical: 3, Total: 3

**Test 2: Status Filter**
1. Click [Status ▼]
2. Select "new"
3. Should show all 1,596 new alerts
4. Stats card should show: New: 1,596

**Test 3: Search**
1. Type "PAM" in search box
2. Should show only alerts with "PAM" in rule name
3. Should show ~150 alerts

**Test 4: Assigned To Filter**
1. Click [Assigned To ▼]
2. Should show list of analysts (if any)
3. Select an analyst
4. Should show only alerts assigned to that analyst

### If You See Something Different
- **No alerts**: Backend not running → Restart
- **Wrong stats**: Data inconsistency → Run verification script
- **Filters don't work**: Backend filter logic broken → Check logs
- **Pagination broken**: Page 2 shows same alerts as page 1 → Restart backend

---

## 3. INCIDENTS PAGE

### What You Should See

**Incident Stats**
```
┌──────────────────────────────────────────────────────────┐
│  Active: 0  │  Investigating: 0  │  Resolved: 0  │  Closed: 0 │
└──────────────────────────────────────────────────────────┘
```

**Filter Bar**
```
[Status ▼]  [Severity ▼]  [Assigned To ▼]
```

**Incident List**
```
(Empty - no incidents created yet)

To create an incident:
1. Go to Alerts page
2. Select an alert
3. Click "Create Incident"
4. Return to this page to see the incident
```

### How to Create a Test Incident
1. Go to Alerts page
2. Click on first alert (WAZUH-5551-8Aml-pwB)
3. Click "Create Incident" button
4. Return to Incidents page
5. Should see 1 incident with:
   - Status: active
   - Severity: High
   - Alert Count: 1
   - Created: (current time)

### If You See Something Different
- **Incidents showing but shouldn't be**: Old incidents from previous tests → Clear database
- **Can't create incident**: Frontend error → Check browser console
- **Incident created but not showing**: Refresh page or restart backend

---

## 4. SECURITY POSTURE PAGE

### What You Should See

**Overall Security Score**
```
Security Score: 65/100
████████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░
```

**Compliance Status**
```
PCI-DSS: 70/100  ████████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░
HIPAA: 60/100    ██████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░
SOC2: 75/100     ███████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░
```

**Risk Metrics**
```
Critical: 5
High: 25
Medium: 100
Low: 500
```

### If You See Something Different
- **No data**: Compliance data not populated → Check backend
- **Wrong scores**: Calculation error → Check backend logic

---

## 5. VULNERABILITIES PAGE

### What You Should See

**Vulnerability Stats**
```
┌──────────────────────────────────────────────────────────┐
│  Total: 50  │  Critical: 5  │  High: 15  │  Medium: 20   │
└──────────────────────────────────────────────────────────┘
```

**Filter Bar**
```
[Severity ▼]  [Status ▼]  [Asset ▼]
```

**Vulnerability List (First 10 of 50)**
```
┌─────────────────────────────────────────────────────────────┐
│ CVE-2024-1234: SQL Injection in Apache                      │
│ Severity: Critical  │ CVSS: 9.8  │ Status: open             │
│ Affected Hosts: Fidelis-internal-helpdesk                   │
│ Description: SQL injection vulnerability in Apache...       │
└─────────────────────────────────────────────────────────────┘

(... 9 more vulnerabilities)
```

**Pagination**
```
Page 1 of 5  [< Previous]  [1] [2] [3] [4] [5]  [Next >]
```

### If You See Something Different
- **No vulnerabilities**: Vulnerability data not populated → Check backend
- **Wrong counts**: Data inconsistency → Run verification script

---

## 6. ASSETS PAGE

### What You Should See

**Filter Bar**
```
[Status ▼]  [Asset Type ▼]
```

**Asset List**
```
┌─────────────────────────────────────────────────────────────┐
│ Hostname: Fidelis-internal-helpdesk                         │
│ Status: online                                              │
│ Alerts: 1,596                                               │
│ Vulnerabilities: 5                                          │
│ Last Seen: 2026-03-17T13:00:00                              │
│ Agent ID: 006                                               │
└─────────────────────────────────────────────────────────────┘

(... more assets if available)
```

### If You See Something Different
- **No assets**: Asset data not populated → Check backend
- **Wrong alert count**: Should match total alerts (1,596) → Check consistency

---

## 7. COMPLIANCE PAGE

### What You Should See

**Compliance Frameworks**
```
PCI-DSS
├─ Control 1.1: Status: PASS
├─ Control 1.2: Status: FAIL
├─ Control 2.1: Status: PASS
└─ (more controls)

HIPAA
├─ Control 164.308(a)(1): Status: PASS
├─ Control 164.308(a)(2): Status: FAIL
└─ (more controls)

SOC2
├─ CC6.1: Status: PASS
├─ CC6.2: Status: FAIL
└─ (more controls)
```

### If You See Something Different
- **No frameworks**: Compliance data not populated → Check backend

---

## 8. GAP ANALYSIS PAGE

### What You Should See

**Security Gaps**
```
Gap 1: Missing encryption on data in transit
Severity: Critical
Remediation: Implement TLS 1.2+
Timeline: 30 days

Gap 2: Insufficient access controls
Severity: High
Remediation: Implement role-based access control
Timeline: 60 days

(... more gaps)
```

### If You See Something Different
- **No gaps**: Gap analysis not populated → Check backend

---

## 9. FORENSIC SCORES PAGE

### What You Should See

**Forensic Scores**
```
Alert: WAZUH-5551-8Aml-pwB
Forensic Score: 75/100
Components:
├─ Rule Severity: 10/10
├─ Source Reputation: 5/10
├─ Target Criticality: 8/10
├─ Time of Day: 7/10
└─ Frequency: 6/10

(... more alerts with scores)
```

### If You See Something Different
- **No scores**: Forensic scoring not enabled → Check backend

---

## 10. MITRE ATT&CK PAGE

### What You Should See

**MITRE Tactics & Techniques**
```
Credential Access (450 alerts)
├─ T1110: Brute Force (400 alerts)
│  └─ Detected in: SSH, PAM, RDP
├─ T1078: Valid Accounts (50 alerts)
│  └─ Detected in: Web logs
└─ (more techniques)

Reconnaissance (300 alerts)
├─ T1595.002: Scanning (300 alerts)
│  └─ Detected in: Web server logs
└─ (more techniques)

Execution (100 alerts)
├─ T1059: Command Line (100 alerts)
│  └─ Detected in: Shell logs
└─ (more techniques)
```

**Heatmap**
```
Shows which tactics/techniques are most active
Darker color = more alerts
```

### If You See Something Different
- **No tactics**: MITRE data not populated → Check backend
- **Wrong counts**: Should match alert counts → Check consistency

---

## 11. ML SUPPRESSION PAGE

### What You Should See

**Suppression Stats**
```
Alerts Suppressed: 50
Suppression Confidence: 85%
False Positive Rate: 5%
```

**Suppression Rules**
```
Rule 1: Suppress alerts from 192.168.1.0/24
Confidence: 90%
Alerts Suppressed: 20

Rule 2: Suppress PAM alerts from known test systems
Confidence: 85%
Alerts Suppressed: 15

(... more rules)
```

### If You See Something Different
- **No suppression data**: ML suppression not enabled → Check backend

---

## 12. NOISE ANALYSIS PAGE

### What You Should See

**Noise Metrics**
```
Total Alerts: 1,596
Noise Alerts: 200 (12.5%)
Legitimate Alerts: 1,396 (87.5%)
```

**Noise Sources**
```
1. PAM authentication failures: 100 alerts (50% of noise)
2. Web server 404 errors: 50 alerts (25% of noise)
3. SSH connection attempts: 50 alerts (25% of noise)
```

**Noise Patterns**
```
Pattern 1: Repeated failed logins from same IP
Frequency: 50 times per day
Severity: Low
Recommendation: Whitelist IP or increase threshold

(... more patterns)
```

### If You See Something Different
- **No noise data**: Noise analysis not enabled → Check backend

---

## Data Consistency Verification

### All Pages Should Show Same Total Alerts
- Dashboard: 1,596
- Alerts: 1,596
- Assets: 1,596 (for Fidelis-internal-helpdesk)
- MITRE: 450 + 300 + 100 + ... = 1,596

### All Pages Should Show Same Critical Count
- Dashboard: 3
- Alerts: 3
- Severity filter: 3

### All Pages Should Show Same Active Incidents
- Dashboard: 0
- Incidents: 0

---

## Summary

**Right Now You Should See:**
- ✅ Dashboard with 1,596 total alerts, 3 critical
- ✅ Alerts page with stats card and paginated list
- ✅ Incidents page (empty, no incidents created)
- ✅ Other pages with data (if populated)
- ✅ All filters working correctly
- ✅ All data consistent across pages

**If You See Something Different:**
1. Check if backend is running: `curl http://localhost:5000/api/alerts/stats`
2. Check browser console for errors: F12 → Console
3. Clear browser cache and refresh
4. Restart backend if needed: `python backend/app.py`
5. Run verification script: `python verify_data_consistency.py`
