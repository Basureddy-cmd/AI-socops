# SOC Platform Data Flow Diagrams - Part 2

## 5. VULNERABILITIES - Vulnerability Management

```
┌─────────────────────────────────────────────────────────────────────────┐
│          VULNERABILITIES (Vulnerability Management & Tracking)          │
│              Manages and prioritizes security vulnerabilities            │
└─────────────────────────────────────────────────────────────────────────┘

DATA SOURCES:
├─ Vulnerability Scanners
│  ├─ Nessus/OpenVAS scans
│  ├─ CVE database
│  ├─ CVSS scores
│  └─ Remediation guidance
│
├─ Asset Database
│  ├─ Asset inventory
│  ├─ Asset criticality
│  ├─ Asset location
│  └─ Asset owner
│
├─ Threat Intelligence
│  ├─ Exploited vulnerabilities
│  ├─ Active exploits
│  ├─ Threat actor targeting
│  └─ Exploit availability
│
├─ Incidents Database
│  ├─ Vulnerability-related incidents
│  ├─ Exploitation history
│  ├─ Impact assessment
│  └─ Remediation status
│
├─ Patch Management
│  ├─ Available patches
│  ├─ Patch status
│  ├─ Deployment status
│  └─ Patch effectiveness
│
└─ Compliance Requirements
   ├─ Compliance standards
   ├─ Remediation timelines
   ├─ Audit requirements
   └─ Reporting needs

PROCESSING:
├─ Vulnerability ingestion
├─ Asset correlation
├─ Risk prioritization
├─ Exploitability assessment
├─ Impact analysis
├─ Remediation tracking
└─ Compliance mapping

RISK CALCULATION:
├─ CVSS score
├─ Asset criticality
├─ Threat intelligence (exploited?)
├─ Patch availability
├─ Time to exploit
└─ Business impact

OUTPUT:
├─ Vulnerability list (prioritized)
├─ Risk heatmap (by asset)
├─ Trend analysis
├─ Remediation status
├─ SLA tracking
├─ Compliance report
└─ Executive summary

FLOW:
Vulnerability Scanners → Ingestion → Asset Correlation → 
Risk Prioritization → Threat Intelligence Enrichment → 
Compliance Mapping → Remediation Tracking → Frontend Display
```

---

## 6. ASSETS - Asset Management

```
┌─────────────────────────────────────────────────────────────────────────┐
│                ASSETS (Asset Inventory & Management)                    │
│              Tracks and manages all organizational assets                │
└─────────────────────────────────────────────────────────────────────────┘

DATA SOURCES:
├─ Asset Discovery
│  ├─ Network scanning
│  ├─ CMDB integration
│  ├─ Cloud inventory
│  └─ Manual input
│
├─ Wazuh Agents
│  ├─ Agent inventory
│  ├─ Agent status
│  ├─ OS information
│  └─ Software inventory
│
├─ Vulnerability Scanners
│  ├─ Scanned assets
│  ├─ Vulnerability count
│  ├─ Risk score
│  └─ Last scan date
│
├─ Incidents Database
│  ├─ Assets involved in incidents
│  ├─ Incident count
│  ├─ Severity
│  └─ Status
│
├─ Threat Intelligence
│  ├─ Compromised assets
│  ├─ Targeted assets
│  ├─ Threat level
│  └─ Recommendations
│
├─ Compliance Database
│  ├─ Compliance status
│  ├─ Control status
│  ├─ Violations
│  └─ Audit findings
│
└─ Forensic Scores
   ├─ Risk score
   ├─ Anomaly score
   ├─ Trending
   └─ Recommendations

PROCESSING:
├─ Asset ingestion
├─ Deduplication
├─ Enrichment
├─ Risk calculation
├─ Compliance assessment
├─ Threat correlation
└─ Status aggregation

ASSET ATTRIBUTES:
├─ Name, IP, hostname
├─ Asset type (server, workstation, network device)
├─ Owner, department
├─ Criticality level
├─ Compliance requirements
├─ Vulnerabilities
├─ Incidents
├─ Risk score
└─ Status

OUTPUT:
├─ Asset inventory
├─ Asset details page
├─ Risk heatmap
├─ Compliance status
├─ Vulnerability count
├─ Incident history
├─ Trend analysis
└─ Recommendations

FLOW:
Asset Discovery → Ingestion → Deduplication → Enrichment → 
Risk Calculation → Compliance Assessment → Threat Correlation → 
Frontend Display
```

---

## 7. FORENSIC SCORES - Risk Scoring Engine

```
┌─────────────────────────────────────────────────────────────────────────┐
│           FORENSIC SCORES (Risk Scoring & Forensic Analysis)            │
│              Calculates risk scores for alerts and assets                │
└─────────────────────────────────────────────────────────────────────────┘

DATA SOURCES:
├─ Wazuh Alerts
│  ├─ Rule level (severity)
│  ├─ Rule groups
│  ├─ Source/destination
│  └─ Timestamp
│
├─ Alert Enrichment
│  ├─ GeoIP data
│  ├─ IP reputation
│  ├─ Historical context
│  └─ Asset information
│
├─ Threat Intelligence
│  ├─ IP reputation score
│  ├─ Domain reputation
│  ├─ Malware score
│  ├─ Threat actor activity
│  └─ Campaign indicators
│
├─ Asset Database
│  ├─ Asset criticality
│  ├─ Asset type
│  ├─ Asset location
│  └─ Asset owner
│
├─ Incidents Database
│  ├─ Related incidents
│  ├─ Incident severity
│  ├─ Incident status
│  └─ Historical patterns
│
├─ Vulnerability Database
│  ├─ Known vulnerabilities
│  ├─ CVSS scores
│  ├─ Exploitability
│  └─ Patch status
│
├─ Compliance Database
│  ├─ Compliance violations
│  ├─ Control failures
│  ├─ Audit findings
│  └─ Remediation status
│
└─ Behavioral Analysis
   ├─ Baseline behavior
   ├─ Anomaly detection
   ├─ User behavior
   └─ Network patterns

PROCESSING:
├─ Alert scoring
├─ Asset risk calculation
├─ Threat actor scoring
├─ Campaign risk assessment
├─ Vulnerability impact
├─ Compliance impact
├─ Behavioral anomaly scoring
└─ Unified risk scoring

SCORING FACTORS:
├─ Alert severity (0-100)
├─ Source reputation (0-100)
├─ Target criticality (0-100)
├─ Threat intelligence (0-100)
├─ Historical context (0-100)
├─ Vulnerability presence (0-100)
├─ Compliance impact (0-100)
└─ Anomaly score (0-100)

RISK CALCULATION:
├─ Weighted average of factors
├─ Threat actor multiplier
├─ Campaign multiplier
├─ Time-based decay
└─ Contextual adjustments

OUTPUT:
├─ Alert risk score (0-100)
├─ Asset risk score (0-100)
├─ Incident risk score (0-100)
├─ Campaign risk score (0-100)
├─ Risk trending
├─ Risk heatmap
├─ Risk distribution
└─ Recommendations

FLOW:
Wazuh Alerts → Enrichment → Threat Intel Lookup → Asset Lookup → 
Vulnerability Check → Compliance Check → Behavioral Analysis → 
Risk Calculation → Forensic Score Display
```

---

## 8. MITRE ATT&CK - Attack Framework Mapping

```
┌─────────────────────────────────────────────────────────────────────────┐
│         MITRE ATT&CK (Attack Framework & Technique Mapping)             │
│              Maps alerts to MITRE ATT&CK techniques & tactics            │
└─────────────────────────────────────────────────────────────────────────┘

DATA SOURCES:
├─ Wazuh Alerts
│  ├─ Rule ID
│  ├─ Rule groups
│  ├─ Rule description
│  └─ Full log
│
├─ MITRE ATT&CK Database
│  ├─ Technique definitions
│  ├─ Tactic mappings
│  ├─ Threat actor profiles
│  ├─ Campaign data
│  └─ Mitigation strategies
│
├─ Threat Intelligence
│  ├─ Threat actor profiles
│  ├─ Known techniques
│  ├─ Campaign patterns
│  ├─ Malware analysis
│  └─ IOC data
│
├─ Incidents Database
│  ├─ Incident techniques
│  ├─ Incident tactics
│  ├─ Threat actor attribution
│  └─ Campaign association
│
├─ Forensic Analysis
│  ├─ Behavioral patterns
│  ├─ Attack chain
│  ├─ Lateral movement
│  └─ Persistence mechanisms
│
└─ Historical Data
   ├─ Previous incidents
   ├─ Known attack patterns
   ├─ Threat actor profiles
   └─ Campaign history

PROCESSING:
├─ Alert to technique mapping
├─ Technique to tactic mapping
├─ Threat actor attribution
├─ Campaign correlation
├─ Attack chain analysis
├─ Mitigation recommendation
└─ Coverage assessment

MITRE MAPPING:
├─ Technique ID (T1234)
├─ Technique name
├─ Tactic (Reconnaissance, Execution, etc.)
├─ Threat actors using technique
├─ Campaigns using technique
├─ Mitigations available
└─ Detection methods

OUTPUT:
├─ Technique heatmap
├─ Tactic distribution
├─ Threat actor profiles
├─ Campaign mapping
├─ Attack chain visualization
├─ Coverage gaps
├─ Mitigation recommendations
└─ Trend analysis

FLOW:
Wazuh Alerts → Rule Analysis → MITRE Mapping → Technique Lookup → 
Tactic Classification → Threat Actor Attribution → Campaign Correlation → 
MITRE Display
```
