# SOC Platform Data Flow Diagrams - Part 1

## 1. DASHBOARD - Central Hub

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         DASHBOARD (Central Hub)                         │
│                    Aggregates all SOC metrics & data                    │
└─────────────────────────────────────────────────────────────────────────┘

DATA SOURCES:
├─ Wazuh Alerts
│  └─ /api/alerts/list
│     └─ Real-time alert count, severity distribution
│
├─ Incidents Database
│  └─ /api/incidents
│     └─ Active incidents, status breakdown
│
├─ Threat Intelligence
│  └─ /api/threat-intel
│     └─ Threat actor activity, campaign status
│
├─ Vulnerabilities
│  └─ /api/vulnerabilities
│     └─ Critical/High/Medium/Low counts
│
├─ Assets
│  └─ /api/assets
│     └─ Total assets, at-risk count
│
├─ Compliance
│  └─ /api/compliance
│     └─ Compliance score, violations
│
├─ MITRE ATT&CK
│  └─ /api/mitre
│     └─ Top techniques, tactics detected
│
└─ Forensic Scores
   └─ /api/forensic-scores
      └─ Average risk score, trending

PROCESSING:
├─ Aggregate metrics from all sources
├─ Calculate KPIs (MTTR, SLA compliance, etc.)
├─ Generate trend analysis
└─ Create executive summary

OUTPUT:
├─ Real-time dashboard widgets
├─ KPI cards (Alerts, Incidents, Vulnerabilities)
├─ Trend charts (7-day, 30-day)
├─ Risk heatmap
└─ Executive summary cards

FLOW:
Wazuh → Alert Ingestion → Dashboard Aggregation → Frontend Display
Incidents DB → Incident Metrics → Dashboard → Real-time Updates
Threat Intel → Campaign Data → Dashboard → Threat Overview
Vulnerabilities → Vuln Metrics → Dashboard → Risk Assessment
Assets → Asset Count → Dashboard → Coverage Metrics
Compliance → Compliance Score → Dashboard → Compliance Status
MITRE → Technique Data → Dashboard → Attack Pattern Overview
Forensic → Risk Scores → Dashboard → Risk Trending
```

---

## 2. ALERT TRIAGE - Alert Management

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    ALERT TRIAGE (Alert Management)                      │
│              Processes, enriches, and triages incoming alerts            │
└─────────────────────────────────────────────────────────────────────────┘

DATA SOURCES:
├─ Wazuh Alerts (Primary)
│  ├─ Rule ID, severity, source IP, destination
│  ├─ Full log, decoder info, MITRE mapping
│  └─ Timestamp, agent info
│
├─ Alert Enrichment Service
│  ├─ GeoIP data (source location)
│  ├─ Threat intelligence (IP reputation)
│  ├─ Asset information (target host details)
│  └─ Historical context (previous alerts from same source)
│
├─ False Positive Engine
│  ├─ Learned patterns (6 active patterns)
│  ├─ Confidence scores
│  └─ Suppression rules
│
├─ Correlation Engine
│  ├─ Related alerts (same source/destination)
│  ├─ Campaign fingerprints
│  └─ Time-window correlations
│
└─ ML Suppression Engine
   ├─ Noise patterns
   ├─ Baseline deviations
   └─ Anomaly scores

PROCESSING:
├─ Alert normalization (log_normalizer.py)
├─ Enrichment (alert_enrichment.py)
├─ False positive checking (false_positive_engine.py)
├─ Correlation (correlation_engine.py)
├─ Confidence scoring
├─ Risk assessment
└─ Triage categorization

TRIAGE ACTIONS:
├─ Resolved (legitimate, handled)
├─ Ignored (not actionable)
├─ False Positive (incorrect alert)
└─ Promote to Incident (escalate)

OUTPUT:
├─ Triaged alerts list
├─ Alert detail page
├─ Triage metrics (MTTR, false positive rate)
├─ Analyst workload
└─ Alert status tracking

FLOW:
Wazuh → Alert Ingestion → Normalization → Enrichment → 
False Positive Check → Correlation → Scoring → Triage Queue → 
Analyst Review → Action (Resolve/Ignore/FP/Incident)
```

---

## 3. SECURITY POSTURE - Overall Health

```
┌─────────────────────────────────────────────────────────────────────────┐
│              SECURITY POSTURE (Overall Security Health)                 │
│         Aggregates security metrics from all detection sources           │
└─────────────────────────────────────────────────────────────────────────┘

DATA SOURCES:
├─ Wazuh Alerts
│  ├─ Alert volume (trending)
│  ├─ Severity distribution
│  ├─ Rule coverage
│  └─ Detection effectiveness
│
├─ Incidents
│  ├─ Active incidents count
│  ├─ Incident severity
│  ├─ MTTR (Mean Time To Respond)
│  └─ Resolution rate
│
├─ Vulnerabilities
│  ├─ Critical vulnerabilities
│  ├─ Exploitable vulnerabilities
│  ├─ Patch status
│  └─ Risk trending
│
├─ Assets
│  ├─ Total assets
│  ├─ Monitored assets
│  ├─ At-risk assets
│  └─ Compliance status
│
├─ Threat Intelligence
│  ├─ Active threats
│  ├─ Threat actor activity
│  ├─ Campaign status
│  └─ Threat level
│
├─ Compliance
│  ├─ Compliance score
│  ├─ Violations
│  ├─ Control status
│  └─ Audit findings
│
└─ Forensic Scores
   ├─ Average risk score
   ├─ Risk distribution
   ├─ Trending
   └─ Anomalies

PROCESSING:
├─ Aggregate all security metrics
├─ Calculate overall security score
├─ Identify risk areas
├─ Generate trend analysis
├─ Create risk heatmap
└─ Generate recommendations

OUTPUT:
├─ Security posture score (0-100)
├─ Risk heatmap (by asset/department)
├─ Metric cards (Alerts, Incidents, Vulns, etc.)
├─ Trend charts
├─ Risk areas (top 10)
├─ Recommendations
└─ Executive summary

FLOW:
All Data Sources → Aggregation → Scoring → Risk Assessment → 
Heatmap Generation → Frontend Display
```

---

## 4. THREAT DETECTION - Detection Engine

```
┌─────────────────────────────────────────────────────────────────────────┐
│           THREAT DETECTION (Detection & Analysis Engine)                │
│              Analyzes alerts for threat patterns & campaigns             │
└─────────────────────────────────────────────────────────────────────────┘

DATA SOURCES:
├─ Wazuh Alerts (Real-time)
│  ├─ Rule ID, severity
│  ├─ Source/destination IPs
│  ├─ Full log content
│  └─ Timestamp
│
├─ Detection Engine
│  ├─ Rule-based detections
│  ├─ Anomaly detection
│  ├─ Behavioral analysis
│  └─ Pattern matching
│
├─ Correlation Engine
│  ├─ Alert correlation
│  ├─ Campaign fingerprints
│  ├─ Time-window analysis
│  └─ Related events
│
├─ Threat Intelligence
│  ├─ Known threat actors
│  ├─ Campaign indicators
│  ├─ Malware signatures
│  └─ IOC data
│
├─ MITRE ATT&CK Framework
│  ├─ Technique mapping
│  ├─ Tactic classification
│  ├─ Threat actor profiles
│  └─ Campaign patterns
│
└─ Historical Data
   ├─ Previous incidents
   ├─ Past campaigns
   ├─ Baseline behavior
   └─ Anomaly history

PROCESSING:
├─ Real-time alert analysis
├─ Pattern detection
├─ Campaign correlation
├─ Threat actor attribution
├─ Risk scoring
├─ Anomaly detection
└─ Behavioral analysis

DETECTION TYPES:
├─ Rule-based (Wazuh rules)
├─ Anomaly-based (ML models)
├─ Behavioral (UBA)
├─ Campaign-based (fingerprints)
└─ Threat intelligence (IOC matching)

OUTPUT:
├─ Detected threats list
├─ Threat details (actor, campaign, techniques)
├─ Risk scores
├─ MITRE mapping
├─ Recommendations
└─ Investigation playbooks

FLOW:
Wazuh Alerts → Detection Engine → Pattern Analysis → 
Correlation → Threat Attribution → Risk Scoring → 
Threat Detection Display
```
