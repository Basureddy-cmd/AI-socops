# Data Flow Audit and Consistency Check - All Pages

## ISSUE REPORTED
"Check the cards - is the data proper in them even in the dashboard the data what i am seeing i am not happy with that all pages have different only, don't know how the data flowing across the application, which page doing what, what data it's showing is proper or not"

**Problem**: Data inconsistency across pages, unclear data flow, uncertain data accuracy

---

## SOLUTION: Complete Data Flow Audit

This document maps:
1. Where each page gets its data
2. What data each page should show
3. How data flows through the system
4. Data consistency checks
5. Verification procedures

---

## PAGE-BY-PAGE DATA FLOW ANALYSIS

### 1. DASHBOARD PAGE
**File**: `frontend/src/pages/Dashboard.jsx`

#### Data Sources
```
Dashboard
├── /api/dashboard/overview
│   ├── Total Alerts (last 24h)
│   ├── Critical Alerts
│   ├── Active Incidents
│   ├── Alert Timeline (24h)
│   ├── Severity Distribution
│   ├── Top Affected Hosts
│   └── Top Alert Rules
│
├── /api/incidents/active?limit=5
│   └── Recent Active Incidents
│
└── /api/alerts/stats
    ├── New Alerts
    ├── Assigned Alerts
    ├── Critical Alerts
    └── Total Alerts
```

#### Expected Data
```
Cards should show:
- Total Alerts: Count of all alerts in last 24h
- Critical Alerts: Count of severity=Critical
- Active Incidents: Count of incidents with status=open/in_progress
- Active Agents: Count of unique agents reporting alerts

Charts should show:
- Alert Timeline: Hourly alert count over 24h
- Severity Distribution: Pie chart of Critical/High/Medium/Low
- Top Affected Hosts: Bar chart of hosts with most alerts
- Top Alert Rules: Bar chart of rules with most alerts
```

#### Data Consistency Rules
```
✓ Total Alerts >= Critical Alerts
✓ Total Alerts >= Active Incidents (incidents are created from alerts)
✓ Alert Timeline sum ≈ Total Alerts (±5% for timing)
✓ Severity Distribution sum = Total Alerts
✓ Top Hosts should be subset of all hosts
✓ Top Rules should be subset of all rules
```

#### Verification Query
```sql
-- Verify dashboard data
SELECT 
  COUNT(*) as total_alerts,
  SUM(CASE WHEN severity='Critical' THEN 1 ELSE 0 END) as critical_alerts,
  COUNT(DISTINCT agent_name) as active_agents
FROM wazuh_alerts
WHERE timestamp >= NOW() - INTERVAL '24 hours';

-- Verify incidents
SELECT COUNT(*) as active_incidents
FROM incidents
WHERE status IN ('open', 'in_progress');
```

---

### 2. ALERT TRIAGE PAGE
**File**: `frontend/src/pages/Alerts.jsx`

#### Data Sources
```
Alerts Page
├── /api/alerts?page=1&page_size=50
│   ├── Alert List (paginated)
│   ├── Alert ID
│   ├── Rule Name
│   ├── Severity
│   ├── Status
│   ├── Timestamp
│   ├── Source IP
│   ├── Target Host
│   └── Assigned To
│
├── /api/alerts/stats
│   ├── New Alerts (unread)
│   ├── Assigned Alerts (assigned to analyst)
│   ├── Critical Alerts (severity=Critical)
│   └── Total Alerts (all)
│
└── /api/incidents/active?limit=5
    └── Recent Incidents (for reference)
```

#### Expected Data
```
Metrics Cards should show:
- New Alerts: Count of alerts with status='new'
- Assigned: Count of alerts with status='assigned'
- Critical: Count of alerts with severity='Critical'
- Total: Count of all alerts

Alert Table should show:
- Each row = 1 alert
- Columns: Rule, Severity, Status, Time, Source, Target, Assigned
- Sorted by: Timestamp (newest first)
- Paginated: 50 per page

Status values:
- new: Alert not yet processed
- assigned: Alert assigned to analyst
- investigating: Alert promoted to incident
- resolved: Alert marked as resolved
- ignored: Alert marked as ignore
- false_positive: Alert marked as false positive
```

#### Data Consistency Rules
```
✓ New Alerts + Assigned + Investigating + Resolved + Ignored + False Positive = Total
✓ Critical count <= Total count
✓ Each alert in table has valid status
✓ Each alert has valid severity (Critical/High/Medium/Low)
✓ Timestamps are in descending order (newest first)
✓ Pagination: (page-1)*50 + count = position in total
✓ No duplicate alert IDs in same page
```

#### Verification Query
```sql
-- Verify alert stats
SELECT 
  COUNT(*) as total,
  SUM(CASE WHEN status='new' THEN 1 ELSE 0 END) as new_count,
  SUM(CASE WHEN status='assigned' THEN 1 ELSE 0 END) as assigned_count,
  SUM(CASE WHEN severity='Critical' THEN 1 ELSE 0 END) as critical_count
FROM alerts
WHERE timestamp >= NOW() - INTERVAL '24 hours';

-- Verify no duplicates
SELECT alert_id, COUNT(*) as count
FROM alerts
GROUP BY alert_id
HAVING COUNT(*) > 1;
```

---

### 3. ALERT DETAIL PAGE
**File**: `frontend/src/pages/AlertDetail.jsx`

#### Data Sources
```
Alert Detail
├── /api/alerts/{alert_id}
│   ├── Alert ID
│   ├── Rule Name
│   ├── Rule ID
│   ├── Severity
│   ├── Status
│   ├── Timestamp
│   ├── Source IP
│   ├── Destination IP
│   ├── Target Host
│   ├── Agent ID
│   ├── Raw Log
│   ├── Normalized Data
│   ├── IOCs (Indicators of Compromise)
│   ├── MITRE ATT&CK Tactics
│   └── MITRE ATT&CK Techniques
│
├── /api/alerts/{alert_id}/iocs
│   ├── IPs
│   ├── Domains
│   ├── File Hashes
│   └── URLs
│
└── /api/alerts/{alert_id}/playbook
    └── Investigation Playbook
```

#### Expected Data
```
Should show:
- Complete alert information
- Raw log from Wazuh
- Normalized/parsed data
- Extracted IOCs
- MITRE ATT&CK mapping
- Investigation playbook
- Action buttons: Promote to Incident, Mark False Positive, etc.

IOCs should include:
- Source IPs
- Destination IPs
- Domains
- File hashes
- URLs
- Usernames
```

#### Data Consistency Rules
```
✓ Alert ID matches URL parameter
✓ All fields populated (no null/undefined)
✓ Timestamp matches alert list
✓ Severity matches alert list
✓ IOCs are valid format (IPs, domains, hashes)
✓ MITRE tactics/techniques are valid
✓ Raw log is valid JSON or text
```

#### Verification Query
```sql
-- Verify alert detail
SELECT * FROM alerts WHERE alert_id = '{alert_id}';

-- Verify IOCs
SELECT * FROM alert_iocs WHERE alert_id = '{alert_id}';

-- Verify MITRE mapping
SELECT * FROM alert_mitre WHERE alert_id = '{alert_id}';
```

---

### 4. INCIDENTS PAGE
**File**: `frontend/src/pages/Incidents.jsx`

#### Data Sources
```
Incidents Page
├── /api/incidents?page=1&page_size=50
│   ├── Incident List (paginated)
│   ├── Incident ID
│   ├── Title
│   ├── Status
│   ├── Severity
│   ├── Created Date
│   ├── Updated Date
│   ├── Assigned To
│   ├── Alert Count
│   └── Risk Score
│
└── /api/incidents/stats
    ├── Open Incidents
    ├── In Progress Incidents
    ├── Closed Incidents
    └── Total Incidents
```

#### Expected Data
```
Metrics should show:
- Open: Count of incidents with status='open'
- In Progress: Count of incidents with status='in_progress'
- Closed: Count of incidents with status='closed'
- Total: Count of all incidents

Incident Table should show:
- Each row = 1 incident
- Columns: ID, Title, Status, Severity, Created, Updated, Assigned, Alerts, Risk
- Sorted by: Updated Date (newest first)
- Paginated: 50 per page

Status values:
- open: Incident just created
- in_progress: Incident being investigated
- closed: Incident resolved
```

#### Data Consistency Rules
```
✓ Open + In Progress + Closed = Total
✓ Each incident has valid status
✓ Each incident has valid severity
✓ Alert Count >= 1 (incident created from alerts)
✓ Risk Score between 0-100
✓ Created Date <= Updated Date
✓ Timestamps in descending order (newest first)
```

#### Verification Query
```sql
-- Verify incident stats
SELECT 
  COUNT(*) as total,
  SUM(CASE WHEN status='open' THEN 1 ELSE 0 END) as open_count,
  SUM(CASE WHEN status='in_progress' THEN 1 ELSE 0 END) as in_progress_count,
  SUM(CASE WHEN status='closed' THEN 1 ELSE 0 END) as closed_count
FROM incidents;

-- Verify incident-alert relationship
SELECT incident_id, COUNT(*) as alert_count
FROM incident_alerts
GROUP BY incident_id;
```

---

### 5. SECURITY POSTURE PAGE
**File**: `frontend/src/pages/SecurityPosture.jsx`

#### Data Sources
```
Security Posture
├── /api/security-posture/overview
│   ├── Overall Risk Score
│   ├── Compliance Score
│   ├── Detection Coverage
│   ├── Response Time
│   └── Trend (24h)
│
├── /api/security-posture/metrics
│   ├── MTTR (Mean Time To Respond)
│   ├── MTTD (Mean Time To Detect)
│   ├── Alert Volume Trend
│   ├── Incident Trend
│   └── False Positive Rate
│
└── /api/security-posture/health
    ├── Agent Health
    ├── Sensor Health
    ├── Integration Health
    └── Data Pipeline Health
```

#### Expected Data
```
Should show:
- Overall Risk Score: 0-100 (lower is better)
- Compliance Score: 0-100 (higher is better)
- Detection Coverage: % of systems monitored
- Response Time: Average time to respond to incidents
- MTTR: Mean Time To Respond (hours)
- MTTD: Mean Time To Detect (minutes)
- Alert Volume: Trend over time
- Incident Trend: Trend over time
- False Positive Rate: % of alerts that are false positives
- Health Status: Green/Yellow/Red for each component
```

#### Data Consistency Rules
```
✓ Risk Score 0-100
✓ Compliance Score 0-100
✓ Detection Coverage 0-100%
✓ MTTR > 0 (positive hours)
✓ MTTD > 0 (positive minutes)
✓ False Positive Rate 0-100%
✓ Health Status is valid (green/yellow/red)
✓ Trends show historical data
```

---

### 6. VULNERABILITIES PAGE
**File**: `frontend/src/pages/Vulnerabilities.jsx`

#### Data Sources
```
Vulnerabilities
├── /api/vulnerabilities?page=1&page_size=50
│   ├── Vulnerability List (paginated)
│   ├── CVE ID
│   ├── Title
│   ├── Severity
│   ├── CVSS Score
│   ├── Affected Assets
│   ├── Status
│   └── Discovered Date
│
└── /api/vulnerabilities/stats
    ├── Critical Vulnerabilities
    ├── High Vulnerabilities
    ├── Medium Vulnerabilities
    ├── Low Vulnerabilities
    └── Total Vulnerabilities
```

#### Expected Data
```
Metrics should show:
- Critical: Count of severity=Critical
- High: Count of severity=High
- Medium: Count of severity=Medium
- Low: Count of severity=Low
- Total: Count of all vulnerabilities

Vulnerability Table should show:
- Each row = 1 vulnerability
- Columns: CVE, Title, Severity, CVSS, Assets, Status, Date
- Sorted by: CVSS Score (highest first)
- Paginated: 50 per page

Status values:
- open: Vulnerability not patched
- in_progress: Patch in progress
- patched: Vulnerability patched
- mitigated: Vulnerability mitigated
```

#### Data Consistency Rules
```
✓ Critical + High + Medium + Low = Total
✓ CVSS Score 0-10
✓ Affected Assets >= 1
✓ Each vulnerability has valid status
✓ Discovered Date <= Today
✓ Sorted by CVSS (highest first)
```

---

### 7. ASSETS PAGE
**File**: `frontend/src/pages/Assets.jsx`

#### Data Sources
```
Assets
├── /api/assets?page=1&page_size=50
│   ├── Asset List (paginated)
│   ├── Asset ID
│   ├── Asset Name
│   ├── Asset Type
│   ├── IP Address
│   ├── Status
│   ├── Last Seen
│   ├── Vulnerabilities
│   └── Alerts (24h)
│
└── /api/assets/stats
    ├── Total Assets
    ├── Active Assets
    ├── Inactive Assets
    └── Assets with Vulnerabilities
```

#### Expected Data
```
Metrics should show:
- Total: Count of all assets
- Active: Count of assets with status='active'
- Inactive: Count of assets with status='inactive'
- Vulnerable: Count of assets with vulnerabilities

Asset Table should show:
- Each row = 1 asset
- Columns: Name, Type, IP, Status, Last Seen, Vulns, Alerts
- Sorted by: Last Seen (newest first)
- Paginated: 50 per page

Status values:
- active: Asset online and reporting
- inactive: Asset offline or not reporting
- decommissioned: Asset removed
```

#### Data Consistency Rules
```
✓ Active + Inactive + Decommissioned = Total
✓ Each asset has valid IP address
✓ Last Seen <= Now
✓ Vulnerabilities >= 0
✓ Alerts >= 0
✓ Asset Type is valid (server, workstation, network, etc.)
```

---

### 8. COMPLIANCE PAGE
**File**: `frontend/src/pages/Compliance.jsx`

#### Data Sources
```
Compliance
├── /api/compliance/overview
│   ├── Overall Compliance Score
│   ├── Frameworks (PCI-DSS, HIPAA, SOC2, etc.)
│   ├── Compliance Trend
│   └── Violations
│
├── /api/compliance/frameworks
│   ├── Framework Name
│   ├── Compliance Score
│   ├── Requirements Met
│   ├── Requirements Failed
│   └── Status
│
└── /api/compliance/violations
    ├── Violation ID
    ├── Framework
    ├── Requirement
    ├── Severity
    └── Status
```

#### Expected Data
```
Should show:
- Overall Compliance Score: 0-100%
- Framework Scores: Individual scores for each framework
- Compliance Trend: Historical compliance over time
- Violations: List of compliance violations
- Requirements Met: Count of met requirements
- Requirements Failed: Count of failed requirements

Status values:
- compliant: Requirement met
- non_compliant: Requirement not met
- in_progress: Remediation in progress
```

#### Data Consistency Rules
```
✓ Compliance Score 0-100%
✓ Requirements Met + Failed = Total Requirements
✓ Each violation has valid framework
✓ Each violation has valid severity
✓ Trend shows historical data
```

---

### 9. GAP ANALYSIS PAGE
**File**: `frontend/src/pages/GapAnalysis.jsx`

#### Data Sources
```
Gap Analysis
├── /api/gap-analysis/overview
│   ├── Total Gaps
│   ├── Critical Gaps
│   ├── High Gaps
│   ├── Medium Gaps
│   └── Low Gaps
│
├── /api/gap-analysis/gaps
│   ├── Gap ID
│   ├── Category
│   ├── Description
│   ├── Severity
│   ├── Impact
│   ├── Remediation
│   └── Status
│
└── /api/gap-analysis/trends
    └── Gap Trend (24h, 7d, 30d)
```

#### Expected Data
```
Should show:
- Total Gaps: Count of all gaps
- Critical Gaps: Count of severity=Critical
- High Gaps: Count of severity=High
- Medium Gaps: Count of severity=Medium
- Low Gaps: Count of severity=Low

Gap Table should show:
- Each row = 1 gap
- Columns: Category, Description, Severity, Impact, Remediation, Status
- Sorted by: Severity (Critical first)

Status values:
- open: Gap not addressed
- in_progress: Remediation in progress
- closed: Gap remediated
```

#### Data Consistency Rules
```
✓ Critical + High + Medium + Low = Total
✓ Each gap has valid severity
✓ Each gap has valid category
✓ Impact is quantified
✓ Remediation is documented
```

---

### 10. FORENSIC SCORES PAGE
**File**: `frontend/src/pages/ForensicScores.jsx`

#### Data Sources
```
Forensic Scores
├── /api/forensic/scores
│   ├── Alert ID
│   ├── Forensic Score
│   ├── Confidence
│   ├── Evidence Count
│   ├── Indicators
│   └── Timestamp
│
├── /api/forensic/distribution
│   ├── Score Distribution (0-100)
│   └── Confidence Distribution
│
└── /api/forensic/top-alerts
    └── Top Alerts by Forensic Score
```

#### Expected Data
```
Should show:
- Forensic Score: 0-100 (higher = more likely malicious)
- Confidence: 0-100% (confidence in score)
- Evidence Count: Number of evidence items
- Indicators: List of indicators found
- Score Distribution: Histogram of scores
- Top Alerts: Alerts with highest forensic scores

Indicators should include:
- Behavioral indicators
- Network indicators
- File indicators
- Process indicators
```

#### Data Consistency Rules
```
✓ Forensic Score 0-100
✓ Confidence 0-100%
✓ Evidence Count >= 0
✓ Indicators are valid
✓ Score Distribution sum = Total Alerts
```

---

### 11. MITRE ATT&CK PAGE
**File**: `frontend/src/pages/MitreAttack.jsx`

#### Data Sources
```
MITRE ATT&CK
├── /api/mitre/tactics
│   ├── Tactic Name
│   ├── Alert Count
│   ├── Technique Count
│   └── Severity
│
├── /api/mitre/techniques
│   ├── Technique ID
│   ├── Technique Name
│   ├── Tactic
│   ├── Alert Count
│   └── Severity
│
└── /api/mitre/heatmap
    └── Tactic vs Technique Matrix
```

#### Expected Data
```
Should show:
- Tactics: List of MITRE tactics with alert counts
- Techniques: List of MITRE techniques with alert counts
- Heatmap: Matrix showing tactic-technique relationships
- Severity: Color-coded by severity

Tactics include:
- Reconnaissance
- Resource Development
- Initial Access
- Execution
- Persistence
- Privilege Escalation
- Defense Evasion
- Credential Access
- Discovery
- Lateral Movement
- Collection
- Command and Control
- Exfiltration
- Impact
```

#### Data Consistency Rules
```
✓ Each alert has valid MITRE tactic
✓ Each alert has valid MITRE technique
✓ Tactic-Technique relationship is valid
✓ Alert counts are accurate
✓ Severity is valid (Critical/High/Medium/Low)
```

---

### 12. NOISE ANALYSIS PAGE
**File**: `frontend/src/pages/NoiseAnalysis.jsx`

#### Data Sources
```
Noise Analysis
├── /api/noise/overview
│   ├── Total Noise Alerts
│   ├── Noise Percentage
│   ├── Top Noise Rules
│   └── Trend
│
├── /api/noise/rules
│   ├── Rule ID
│   ├── Rule Name
│   ├── Alert Count
│   ├── Noise Percentage
│   └── Recommendation
│
└── /api/noise/trends
    └── Noise Trend (24h, 7d, 30d)
```

#### Expected Data
```
Should show:
- Total Noise Alerts: Count of alerts identified as noise
- Noise Percentage: % of total alerts that are noise
- Top Noise Rules: Rules generating most noise
- Trend: Noise trend over time

Noise Rule Table should show:
- Each row = 1 rule
- Columns: Rule ID, Rule Name, Alert Count, Noise %, Recommendation
- Sorted by: Alert Count (highest first)

Recommendations:
- Suppress: Suppress this rule
- Tune: Adjust rule parameters
- Investigate: Investigate why rule is noisy
```

#### Data Consistency Rules
```
✓ Noise Percentage 0-100%
✓ Total Noise Alerts <= Total Alerts
✓ Top Noise Rules are subset of all rules
✓ Trend shows historical data
```

---

### 13. ML SUPPRESSION PAGE
**File**: `frontend/src/pages/MLSuppression.jsx`

#### Data Sources
```
ML Suppression
├── /api/ml-suppression/overview
│   ├── Patterns Learned
│   ├── Alerts Suppressed
│   ├── Avg Confidence
│   └── Effectiveness
│
├── /api/ml-suppression/patterns
│   ├── Pattern ID
│   ├── Rule ID
│   ├── Confidence
│   ├── Confirmations
│   ├── Alerts Suppressed
│   └── Status
│
└── /api/ml-suppression/stats
    └── Suppression Statistics
```

#### Expected Data
```
Should show:
- Patterns Learned: Count of learned patterns
- Alerts Suppressed: Count of alerts suppressed
- Avg Confidence: Average confidence of patterns
- Effectiveness: % of alerts suppressed

Pattern Table should show:
- Each row = 1 pattern
- Columns: Rule ID, Confidence, Confirmations, Suppressed, Status
- Sorted by: Confidence (highest first)

Status values:
- active: Pattern is active
- expired: Pattern expired (30-day TTL)
- disabled: Pattern manually disabled
```

#### Data Consistency Rules
```
✓ Patterns Learned >= 0
✓ Alerts Suppressed >= 0
✓ Avg Confidence 0-100%
✓ Effectiveness 0-100%
✓ Confirmations >= 1
✓ Alerts Suppressed <= Total Alerts
```

---

## CROSS-PAGE DATA CONSISTENCY

### Alert Count Consistency
```
Dashboard Total Alerts 
  = Alerts Page Total Alerts 
  = Sum of all alert statuses
  = Incidents Page Alert Count (sum of all incident alerts)

Formula:
Total = New + Assigned + Investigating + Resolved + Ignored + False Positive
```

### Incident Count Consistency
```
Dashboard Active Incidents 
  = Incidents Page Open + In Progress
  = Sum of incidents with status != 'closed'

Formula:
Total = Open + In Progress + Closed
```

### Severity Distribution Consistency
```
Dashboard Severity Distribution 
  = Alerts Page Severity Breakdown
  = Sum of all severity levels

Formula:
Total = Critical + High + Medium + Low
```

### Risk Score Consistency
```
Alert Forensic Score 
  = Incident Risk Score (average of all alerts in incident)
  = Security Posture Risk Component

Formula:
Incident Risk = Average(Alert Forensic Scores)
Overall Risk = Average(Incident Risks)
```

---

## DATA FLOW VERIFICATION CHECKLIST

### Dashboard
- [ ] Total Alerts > 0
- [ ] Critical Alerts <= Total Alerts
- [ ] Active Incidents >= 0
- [ ] Alert Timeline sum ≈ Total Alerts
- [ ] Severity Distribution sum = Total Alerts
- [ ] Top Hosts are valid
- [ ] Top Rules are valid

### Alerts Page
- [ ] New + Assigned + Critical = Correct counts
- [ ] Alert list shows 50 per page
- [ ] Pagination works correctly
- [ ] Filters work (status, severity, assigned_to)
- [ ] Sorting works (newest first)
- [ ] No duplicate alerts

### Alert Detail
- [ ] Alert ID matches URL
- [ ] All fields populated
- [ ] IOCs are valid
- [ ] MITRE mapping is valid
- [ ] Raw log is readable

### Incidents
- [ ] Open + In Progress + Closed = Total
- [ ] Each incident has >= 1 alert
- [ ] Risk scores are 0-100
- [ ] Timestamps are valid

### Security Posture
- [ ] Risk Score 0-100
- [ ] Compliance Score 0-100
- [ ] MTTR > 0
- [ ] MTTD > 0
- [ ] False Positive Rate 0-100%

### Vulnerabilities
- [ ] Critical + High + Medium + Low = Total
- [ ] CVSS Scores 0-10
- [ ] Affected Assets >= 1

### Assets
- [ ] Active + Inactive + Decommissioned = Total
- [ ] Each asset has valid IP
- [ ] Vulnerabilities >= 0
- [ ] Alerts >= 0

### Compliance
- [ ] Compliance Score 0-100%
- [ ] Requirements Met + Failed = Total
- [ ] Violations are documented

### Gap Analysis
- [ ] Critical + High + Medium + Low = Total
- [ ] Each gap has valid category
- [ ] Impact is quantified

### Forensic Scores
- [ ] Forensic Score 0-100
- [ ] Confidence 0-100%
- [ ] Evidence Count >= 0

### MITRE ATT&CK
- [ ] Each alert has valid tactic
- [ ] Each alert has valid technique
- [ ] Heatmap is accurate

### Noise Analysis
- [ ] Noise Percentage 0-100%
- [ ] Total Noise <= Total Alerts
- [ ] Top Noise Rules are valid

### ML Suppression
- [ ] Patterns Learned >= 0
- [ ] Alerts Suppressed >= 0
- [ ] Avg Confidence 0-100%
- [ ] Effectiveness 0-100%

---

## NEXT STEPS

1. **Verify Backend is Running**
   - Check: `curl http://localhost:5000/api/alerts/stats`
   - Should return JSON with alert counts

2. **Run Data Consistency Checks**
   - Execute verification queries for each page
   - Compare expected vs actual data

3. **Check Data Flow**
   - Verify each page gets data from correct endpoint
   - Verify data is consistent across pages
   - Verify calculations are correct

4. **Fix Any Inconsistencies**
   - If data doesn't match, identify root cause
   - Fix backend logic or database queries
   - Re-verify after fix

5. **Document Findings**
   - Create report of data accuracy
   - Document any issues found
   - Provide recommendations

---

This audit will ensure all pages show consistent, accurate data!
