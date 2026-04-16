# SOC Platform Modules - Quick Reference Guide

## Module Overview & Data Flow

### 1. DASHBOARD
**Purpose**: Central hub aggregating all SOC metrics
**Data Sources**: All modules (Alerts, Incidents, Vulns, Assets, etc.)
**Processing**: Aggregation, KPI calculation, trend analysis
**Output**: Real-time metrics, KPI cards, trend charts, risk heatmap
**Key Metrics**: Alert count, incident count, vulnerability count, compliance score

### 2. ALERT TRIAGE
**Purpose**: Process and triage incoming alerts
**Data Sources**: Wazuh alerts, enrichment service, false positive engine, correlation engine
**Processing**: Normalization, enrichment, FP checking, correlation, scoring
**Output**: Triaged alerts, triage metrics, analyst workload
**Actions**: Resolve, Ignore, False Positive, Promote to Incident

### 3. SECURITY POSTURE
**Purpose**: Overall security health assessment
**Data Sources**: Alerts, incidents, vulnerabilities, assets, threats, compliance, forensic scores
**Processing**: Metric aggregation, scoring, risk assessment, heatmap generation
**Output**: Security score (0-100), risk heatmap, metric breakdown, recommendations
**Key Metrics**: Overall security score, risk areas, trending

### 4. THREAT DETECTION
**Purpose**: Detect and analyze threats and campaigns
**Data Sources**: Wazuh alerts, detection engine, correlation engine, threat intelligence, MITRE ATT&CK
**Processing**: Pattern detection, campaign correlation, threat attribution, risk scoring
**Output**: Detected threats, threat actor profiles, campaign tracking, attack chains
**Detection Types**: Rule-based, anomaly-based, behavioral, campaign-based, IOC matching

### 5. VULNERABILITIES
**Purpose**: Manage and prioritize vulnerabilities
**Data Sources**: Vulnerability scanners, asset database, threat intelligence, incidents, patch management
**Processing**: Ingestion, asset correlation, risk prioritization, exploitability assessment
**Output**: Prioritized vulnerability list, risk heatmap, remediation status, SLA tracking
**Risk Factors**: CVSS score, asset criticality, exploited status, patch availability

### 6. ASSETS
**Purpose**: Track and manage organizational assets
**Data Sources**: Asset discovery, Wazuh agents, vulnerability scanners, incidents, threat intelligence, compliance
**Processing**: Ingestion, deduplication, enrichment, risk calculation, compliance assessment
**Output**: Asset inventory, asset details, risk scores, compliance status, incident history
**Asset Types**: Servers, workstations, network devices, cloud resources

### 7. FORENSIC SCORES
**Purpose**: Calculate risk scores for alerts and assets
**Data Sources**: Wazuh alerts, enrichment, threat intelligence, assets, incidents, vulnerabilities, compliance, behavioral analysis
**Processing**: Alert scoring, asset risk calculation, threat actor scoring, unified risk scoring
**Output**: Risk scores (0-100), risk trending, risk heatmap, risk distribution
**Scoring Factors**: Alert severity, source reputation, target criticality, threat intelligence, historical context

### 8. MITRE ATT&CK
**Purpose**: Map alerts to MITRE ATT&CK techniques and tactics
**Data Sources**: Wazuh alerts, MITRE ATT&CK database, threat intelligence, incidents, forensic analysis
**Processing**: Alert to technique mapping, technique to tactic mapping, threat actor attribution, campaign correlation
**Output**: Technique heatmap, tactic distribution, threat actor profiles, campaign mapping, attack chains
**Key Mappings**: Technique ID, tactic, threat actors, campaigns, mitigations

### 9. COMPLIANCE
**Purpose**: Track compliance status against regulatory frameworks
**Data Sources**: Compliance frameworks, Wazuh alerts, assets, vulnerabilities, incidents, access control, configuration management
**Processing**: Requirement mapping, control assessment, evidence collection, violation detection, remediation tracking
**Output**: Compliance score (0-100), control status, violation list, audit reports, evidence documentation
**Frameworks**: PCI-DSS, HIPAA, SOC 2, ISO 27001, custom frameworks

### 10. GAP ANALYSIS
**Purpose**: Identify gaps in security controls and coverage
**Data Sources**: Compliance framework, current controls, Wazuh coverage, vulnerability management, assets, threat intelligence, incidents
**Processing**: Control requirement analysis, current state assessment, gap identification, impact analysis, prioritization
**Output**: Gap analysis report, gap prioritization, impact assessment, remediation roadmap, timeline estimates
**Gap Types**: Control gaps, coverage gaps, detection gaps, monitoring gaps, remediation gaps

### 11. NOISE ANALYSIS
**Purpose**: Identify and reduce alert noise and false positives
**Data Sources**: Wazuh alerts (all), alert triage data, false positive engine, historical data, assets, threat intelligence, ML models
**Processing**: Alert aggregation, frequency analysis, pattern detection, noise identification, root cause analysis
**Output**: Noise analysis report, alert volume breakdown, noise percentage, top noise sources, tuning recommendations
**Noise Types**: Legitimate activity, approved tools, baseline behavior, environmental noise, misconfigured rules

### 12. ML SUPPRESSION
**Purpose**: Use ML to automatically suppress false positives and noise
**Data Sources**: Wazuh alerts (training), alert triage data (labels), historical data, assets, threat intelligence, network data, user behavior
**Processing**: Feature extraction, data normalization, model training, pattern learning, anomaly detection, suppression scoring
**Output**: Suppression score (0-100), suppression recommendation, confidence level, model performance metrics
**ML Models**: Classification, clustering, anomaly detection, time series, behavioral analysis, ensemble

---

## Data Flow Paths

### Alert Processing Flow
```
Wazuh Alert → Ingestion → Normalization → Enrichment → 
False Positive Check → Correlation → Scoring → 
Triage Queue → Analyst Review → Action
```

### Vulnerability Management Flow
```
Vulnerability Scanner → Ingestion → Asset Correlation → 
Risk Prioritization → Threat Intelligence Enrichment → 
Compliance Mapping → Remediation Tracking → Display
```

### Risk Scoring Flow
```
Wazuh Alert → Enrichment → Threat Intel Lookup → Asset Lookup → 
Vulnerability Check → Compliance Check → Behavioral Analysis → 
Risk Calculation → Display
```

### Compliance Assessment Flow
```
Compliance Framework → Control Definition → Evidence Collection → 
Assessment → Violation Detection → Remediation Tracking → 
Report Generation
```

### Threat Detection Flow
```
Wazuh Alerts → Detection Engine → Pattern Analysis → 
Correlation → Threat Attribution → Risk Scoring → 
Threat Detection Display
```

---

## Module Dependencies

```
Dashboard
├─ Alert Triage (alert metrics)
├─ Security Posture (overall score)
├─ Threat Detection (threat count)
├─ Vulnerabilities (vuln count)
├─ Assets (asset count)
├─ Forensic Scores (risk metrics)
├─ MITRE ATT&CK (technique data)
├─ Compliance (compliance score)
├─ Gap Analysis (gap count)
├─ Noise Analysis (noise metrics)
└─ ML Suppression (suppression metrics)

Alert Triage
├─ Wazuh (alerts)
├─ Alert Enrichment (enriched data)
├─ False Positive Engine (FP patterns)
├─ Correlation Engine (related alerts)
└─ ML Suppression Engine (noise patterns)

Security Posture
├─ Alert Triage (alert metrics)
├─ Incidents (incident metrics)
├─ Vulnerabilities (vuln metrics)
├─ Assets (asset metrics)
├─ Threat Detection (threat metrics)
├─ Compliance (compliance score)
└─ Forensic Scores (risk scores)

Threat Detection
├─ Wazuh (alerts)
├─ Detection Engine (detections)
├─ Correlation Engine (correlations)
├─ Threat Intelligence (threat data)
└─ MITRE ATT&CK (technique mapping)

Vulnerabilities
├─ Vulnerability Scanners (vulns)
├─ Assets (asset info)
├─ Threat Intelligence (exploited status)
├─ Incidents (related incidents)
└─ Patch Management (patch status)

Assets
├─ Asset Discovery (asset inventory)
├─ Wazuh Agents (agent status)
├─ Vulnerability Scanners (vuln count)
├─ Incidents (incident history)
├─ Threat Intelligence (threat status)
└─ Compliance (compliance status)

Forensic Scores
├─ Wazuh Alerts (alert data)
├─ Alert Enrichment (enriched data)
├─ Threat Intelligence (threat scores)
├─ Assets (asset criticality)
├─ Incidents (incident data)
├─ Vulnerabilities (vuln data)
├─ Compliance (compliance data)
└─ Behavioral Analysis (anomaly scores)

MITRE ATT&CK
├─ Wazuh Alerts (alert data)
├─ MITRE Database (technique data)
├─ Threat Intelligence (threat actor data)
├─ Incidents (incident techniques)
└─ Forensic Analysis (attack chains)

Compliance
├─ Compliance Frameworks (requirements)
├─ Wazuh Alerts (security events)
├─ Assets (asset inventory)
├─ Vulnerabilities (vuln data)
├─ Incidents (incident data)
├─ Access Control (access logs)
└─ Configuration Management (config data)

Gap Analysis
├─ Compliance Framework (requirements)
├─ Current Controls (control status)
├─ Wazuh Coverage (monitoring coverage)
├─ Vulnerability Management (coverage)
├─ Assets (asset coverage)
├─ Threat Intelligence (threat coverage)
└─ Incidents (detection rate)

Noise Analysis
├─ Wazuh Alerts (all alerts)
├─ Alert Triage Data (analyst actions)
├─ False Positive Engine (FP patterns)
├─ Historical Data (trends)
├─ Assets (asset info)
├─ Threat Intelligence (benign activities)
└─ ML Models (noise detection)

ML Suppression
├─ Wazuh Alerts (training data)
├─ Alert Triage Data (labels)
├─ Historical Data (patterns)
├─ Assets (asset profiles)
├─ Threat Intelligence (threat patterns)
├─ Network Data (network patterns)
└─ User Behavior (behavior patterns)
```

---

## API Endpoints by Module

| Module | Endpoint | Method | Purpose |
|--------|----------|--------|---------|
| Dashboard | /api/dashboard | GET | Get dashboard metrics |
| Dashboard | /api/dashboard/kpis | GET | Get KPI data |
| Alert Triage | /api/alerts | GET | List alerts |
| Alert Triage | /api/alerts/{id} | GET | Get alert details |
| Alert Triage | /api/alerts/{id}/mark-false-positive | POST | Mark as FP |
| Security Posture | /api/security-posture | GET | Get security score |
| Threat Detection | /api/threats | GET | List detected threats |
| Vulnerabilities | /api/vulnerabilities | GET | List vulnerabilities |
| Assets | /api/assets | GET | List assets |
| Forensic Scores | /api/forensic-scores | GET | Get risk scores |
| MITRE ATT&CK | /api/mitre/techniques | GET | Get techniques |
| Compliance | /api/compliance | GET | Get compliance status |
| Gap Analysis | /api/gaps | GET | Get gap analysis |
| Noise Analysis | /api/noise | GET | Get noise analysis |
| ML Suppression | /api/ml/suppression | GET | Get suppression scores |

---

## Performance Metrics

| Module | Typical Response Time | Data Freshness |
|--------|----------------------|-----------------|
| Dashboard | 150-200ms | Real-time |
| Alert Triage | 100-150ms | Real-time |
| Security Posture | 200-300ms | 5 minutes |
| Threat Detection | 150-200ms | Real-time |
| Vulnerabilities | 100-150ms | 24 hours |
| Assets | 100-150ms | 1 hour |
| Forensic Scores | 150-200ms | Real-time |
| MITRE ATT&CK | 100-150ms | Real-time |
| Compliance | 200-300ms | 1 hour |
| Gap Analysis | 300-500ms | 24 hours |
| Noise Analysis | 200-300ms | 1 hour |
| ML Suppression | 150-200ms | Real-time |
