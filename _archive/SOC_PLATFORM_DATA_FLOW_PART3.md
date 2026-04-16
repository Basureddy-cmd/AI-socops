# SOC Platform Data Flow Diagrams - Part 3

## 9. COMPLIANCE - Compliance Management

```
┌─────────────────────────────────────────────────────────────────────────┐
│              COMPLIANCE (Compliance & Audit Management)                 │
│         Tracks compliance status against regulatory frameworks           │
└─────────────────────────────────────────────────────────────────────────┘

DATA SOURCES:
├─ Compliance Frameworks
│  ├─ PCI-DSS requirements
│  ├─ HIPAA requirements
│  ├─ SOC 2 requirements
│  ├─ ISO 27001 requirements
│  └─ Custom frameworks
│
├─ Wazuh Alerts
│  ├─ Security events
│  ├─ Rule violations
│  ├─ Control failures
│  └─ Audit trail
│
├─ Asset Database
│  ├─ Asset inventory
│  ├─ Asset classification
│  ├─ Asset location
│  └─ Asset owner
│
├─ Vulnerability Database
│  ├─ Vulnerabilities
│  ├─ CVSS scores
│  ├─ Patch status
│  └─ Remediation status
│
├─ Incidents Database
│  ├─ Security incidents
│  ├─ Incident severity
│  ├─ Incident response
│  └─ Remediation
│
├─ Access Control
│  ├─ User access logs
│  ├─ Privilege escalation
│  ├─ Access violations
│  └─ Audit logs
│
├─ Configuration Management
│  ├─ System configurations
│  ├─ Configuration changes
│  ├─ Baseline deviations
│  └─ Compliance violations
│
└─ Audit Logs
   ├─ System audit logs
   ├─ Application logs
   ├─ Database logs
   └─ Network logs

PROCESSING:
├─ Compliance requirement mapping
├─ Control assessment
├─ Evidence collection
├─ Violation detection
├─ Remediation tracking
├─ Audit report generation
└─ Trend analysis

COMPLIANCE CONTROLS:
├─ Access control
├─ Encryption
├─ Logging & monitoring
├─ Incident response
├─ Vulnerability management
├─ Configuration management
├─ Change management
└─ Audit & accountability

OUTPUT:
├─ Compliance score (0-100)
├─ Control status (Pass/Fail)
├─ Violation list
├─ Remediation status
├─ Audit report
├─ Evidence documentation
├─ Trend analysis
└─ Recommendations

FLOW:
Compliance Framework → Control Definition → Evidence Collection → 
Assessment → Violation Detection → Remediation Tracking → 
Compliance Report Generation
```

---

## 10. GAP ANALYSIS - Coverage Assessment

```
┌─────────────────────────────────────────────────────────────────────────┐
│              GAP ANALYSIS (Security Coverage Assessment)                │
│         Identifies gaps in security controls and coverage                │
└─────────────────────────────────────────────────────────────────────────┘

DATA SOURCES:
├─ Compliance Framework
│  ├─ Required controls
│  ├─ Control objectives
│  ├─ Control requirements
│  └─ Compliance standards
│
├─ Current Controls
│  ├─ Implemented controls
│  ├─ Control effectiveness
│  ├─ Control coverage
│  └─ Control status
│
├─ Wazuh Coverage
│  ├─ Monitored assets
│  ├─ Monitored events
│  ├─ Rule coverage
│  ├─ Detection gaps
│  └─ Blind spots
│
├─ Vulnerability Management
│  ├─ Vulnerability coverage
│  ├─ Scanning coverage
│  ├─ Remediation status
│  └─ Unpatched systems
│
├─ Asset Database
│  ├─ Total assets
│  ├─ Monitored assets
│  ├─ Unmonitored assets
│  ├─ Asset criticality
│  └─ Coverage percentage
│
├─ Threat Intelligence
│  ├─ Known threats
│  ├─ Threat coverage
│  ├─ Detection capability
│  └─ Mitigation status
│
├─ Incidents Database
│  ├─ Detected incidents
│  ├─ Missed incidents
│  ├─ Detection rate
│  └─ False negatives
│
└─ Industry Benchmarks
   ├─ Industry standards
   ├─ Best practices
   ├─ Peer comparison
   └─ Recommendations

PROCESSING:
├─ Control requirement analysis
├─ Current state assessment
├─ Gap identification
├─ Impact analysis
├─ Prioritization
├─ Remediation planning
└─ Trend tracking

GAP TYPES:
├─ Control gaps (missing controls)
├─ Coverage gaps (incomplete coverage)
├─ Detection gaps (undetected threats)
├─ Monitoring gaps (unmonitored assets)
├─ Remediation gaps (unpatched systems)
└─ Compliance gaps (non-compliance)

OUTPUT:
├─ Gap analysis report
├─ Gap prioritization
├─ Impact assessment
├─ Remediation roadmap
├─ Timeline estimates
├─ Resource requirements
├─ Risk assessment
└─ Recommendations

FLOW:
Compliance Framework → Current State Assessment → Gap Identification → 
Impact Analysis → Prioritization → Remediation Planning → 
Gap Analysis Report
```

---

## 11. NOISE ANALYSIS - Alert Tuning

```
┌─────────────────────────────────────────────────────────────────────────┐
│              NOISE ANALYSIS (Alert Tuning & Optimization)               │
│         Identifies and reduces alert noise and false positives           │
└─────────────────────────────────────────────────────────────────────────┘

DATA SOURCES:
├─ Wazuh Alerts (All)
│  ├─ Alert volume
│  ├─ Alert frequency
│  ├─ Alert patterns
│  ├─ Rule distribution
│  └─ Severity distribution
│
├─ Alert Triage Data
│  ├─ Analyst actions
│  ├─ False positive markings
│  ├─ Ignored alerts
│  ├─ Resolved alerts
│  └─ Promoted incidents
│
├─ False Positive Engine
│  ├─ Learned patterns
│  ├─ Suppression rules
│  ├─ Confidence scores
│  └─ Suppression effectiveness
│
├─ Historical Data
│  ├─ Alert trends
│  ├─ Seasonal patterns
│  ├─ Baseline behavior
│  └─ Anomalies
│
├─ Asset Database
│  ├─ Asset types
│  ├─ Asset functions
│  ├─ Asset locations
│  └─ Asset criticality
│
├─ Threat Intelligence
│  ├─ Known benign activities
│  ├─ Legitimate tools
│  ├─ Approved activities
│  └─ Baseline patterns
│
└─ ML Models
   ├─ Noise detection
   ├─ Pattern recognition
   ├─ Anomaly detection
   └─ Clustering

PROCESSING:
├─ Alert aggregation
├─ Frequency analysis
├─ Pattern detection
├─ Noise identification
├─ Root cause analysis
├─ Tuning recommendations
├─ Rule optimization
└─ Effectiveness measurement

NOISE TYPES:
├─ Legitimate activity (internal scans)
├─ Approved tools (vulnerability scanners)
├─ Baseline behavior (scheduled tasks)
├─ Environmental noise (network maintenance)
├─ Misconfigured rules (overly sensitive)
└─ Duplicate alerts (same event, multiple rules)

OUTPUT:
├─ Noise analysis report
├─ Alert volume breakdown
├─ Noise percentage
├─ Top noise sources
├─ Tuning recommendations
├─ Rule optimization suggestions
├─ Suppression rules
├─ Effectiveness metrics

FLOW:
Wazuh Alerts → Aggregation → Frequency Analysis → Pattern Detection → 
Noise Identification → Root Cause Analysis → Tuning Recommendations → 
Rule Optimization → Noise Analysis Report
```

---

## 12. ML SUPPRESSION - Machine Learning Engine

```
┌─────────────────────────────────────────────────────────────────────────┐
│           ML SUPPRESSION (Machine Learning Alert Suppression)           │
│         Uses ML to automatically suppress false positives & noise        │
└─────────────────────────────────────────────────────────────────────────┘

DATA SOURCES:
├─ Wazuh Alerts (Training Data)
│  ├─ Alert features
│  ├─ Alert metadata
│  ├─ Alert patterns
│  └─ Alert sequences
│
├─ Alert Triage Data (Labels)
│  ├─ False positive markings
│  ├─ Ignored alerts
│  ├─ Resolved alerts
│  ├─ Promoted incidents
│  └─ Analyst feedback
│
├─ Historical Data
│  ├─ Past incidents
│  ├─ Past false positives
│  ├─ Baseline behavior
│  └─ Anomaly history
│
├─ Asset Database
│  ├─ Asset profiles
│  ├─ Asset behavior
│  ├─ Asset criticality
│  └─ Asset relationships
│
├─ Threat Intelligence
│  ├─ Known threats
│  ├─ Threat patterns
│  ├─ Threat actor behavior
│  └─ Campaign patterns
│
├─ Network Data
│  ├─ Network traffic
│  ├─ Network patterns
│  ├─ Baseline traffic
│  └─ Anomalies
│
└─ User Behavior
   ├─ User activity
   ├─ User patterns
   ├─ Baseline behavior
   └─ Anomalies

PROCESSING:
├─ Feature extraction
├─ Data normalization
├─ Model training
├─ Pattern learning
├─ Anomaly detection
├─ Suppression scoring
└─ Real-time prediction

ML MODELS:
├─ Classification (FP vs Real)
├─ Clustering (Alert grouping)
├─ Anomaly detection (Outliers)
├─ Time series (Trending)
├─ Behavioral analysis (UBA)
└─ Ensemble (Combined models)

SUPPRESSION LOGIC:
├─ Confidence score (0-100)
├─ Historical context
├─ Threat intelligence
├─ Asset criticality
├─ Behavioral baseline
└─ Contextual factors

OUTPUT:
├─ Suppression score (0-100)
├─ Suppression recommendation
├─ Confidence level
├─ Reasoning explanation
├─ Model performance metrics
├─ Suppression effectiveness
├─ Model accuracy
└─ Recommendations

FLOW:
Wazuh Alerts → Feature Extraction → ML Models → Suppression Scoring → 
Confidence Calculation → Suppression Decision → Alert Routing → 
ML Suppression Display
```

---

## COMPLETE DATA FLOW ARCHITECTURE

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    DATA SOURCES (External Systems)                      │
├─────────────────────────────────────────────────────────────────────────┤
│ Wazuh (SIEM) │ Vulnerability Scanners │ Threat Intelligence │ Assets   │
│ Compliance DB │ Incident Management │ User Behavior │ Network Traffic  │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    DATA INGESTION LAYER                                 │
├─────────────────────────────────────────────────────────────────────────┤
│ Alert Ingestion │ Vulnerability Ingestion │ Asset Discovery │ Logs      │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    PROCESSING LAYER                                     │
├─────────────────────────────────────────────────────────────────────────┤
│ Normalization │ Enrichment │ Correlation │ Scoring │ ML Analysis        │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    ANALYSIS LAYER                                       │
├─────────────────────────────────────────────────────────────────────────┤
│ Threat Detection │ Risk Scoring │ Compliance │ Gap Analysis │ Noise     │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    STORAGE LAYER                                        │
├─────────────────────────────────────────────────────────────────────────┤
│ PostgreSQL (Incidents, Compliance) │ Elasticsearch (Alerts) │ Cache     │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    FRONTEND LAYER (12 Modules)                          │
├─────────────────────────────────────────────────────────────────────────┤
│ Dashboard │ Alert Triage │ Security Posture │ Threat Detection │ Vulns  │
│ Assets │ Forensic Scores │ MITRE ATT&CK │ Compliance │ Gap Analysis    │
│ Noise Analysis │ ML Suppression                                         │
└─────────────────────────────────────────────────────────────────────────┘
```
