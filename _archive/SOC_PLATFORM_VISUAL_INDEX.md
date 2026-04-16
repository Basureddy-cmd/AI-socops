# SOC Platform - Visual Index & Navigation Guide

## 📊 Complete SOC Platform Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    SOC PLATFORM ARCHITECTURE                            │
│                                                                         │
│  External Data Sources                                                 │
│  ├─ Wazuh (SIEM)                                                       │
│  ├─ Vulnerability Scanners                                             │
│  ├─ Threat Intelligence                                                │
│  ├─ Assets & CMDB                                                      │
│  ├─ Compliance Database                                                │
│  ├─ Incident Management                                                │
│  ├─ User Behavior                                                      │
│  └─ Network Traffic                                                    │
│         ↓                                                               │
│  Ingestion Layer                                                       │
│  ├─ Alert Ingestion                                                    │
│  ├─ Vulnerability Ingestion                                            │
│  ├─ Asset Discovery                                                    │
│  └─ Log Aggregation                                                    │
│         ↓                                                               │
│  Processing Layer                                                      │
│  ├─ Log Normalizer                                                     │
│  ├─ Alert Enrichment                                                   │
│  ├─ Correlation Engine                                                 │
│  ├─ Detection Engine                                                   │
│  ├─ Forensic Score Engine                                              │
│  ├─ False Positive Engine                                              │
│  ├─ ML Suppression Engine                                              │
│  ├─ Noise Analyzer                                                     │
│  ├─ Compliance Mapper                                                  │
│  └─ Gap Analyzer                                                       │
│         ↓                                                               │
│  Analysis Layer                                                        │
│  ├─ Threat Detection                                                   │
│  ├─ Risk Assessment                                                    │
│  ├─ Compliance & Audit                                                 │
│  └─ Gap Analysis                                                       │
│         ↓                                                               │
│  Storage Layer                                                         │
│  ├─ PostgreSQL (Relational)                                            │
│  ├─ Elasticsearch (Time-series)                                        │
│  └─ Redis (Cache)                                                      │
│         ↓                                                               │
│  API Layer (REST)                                                      │
│  ├─ Alert API                                                          │
│  ├─ Dashboard API                                                      │
│  ├─ Vulnerability API                                                  │
│  ├─ Asset API                                                          │
│  ├─ Compliance API                                                     │
│  ├─ Forensic API                                                       │
│  ├─ MITRE API                                                          │
│  └─ ML API                                                             │
│         ↓                                                               │
│  Frontend Layer (12 Modules)                                           │
│  ├─ Dashboard                                                          │
│  ├─ Alert Triage                                                       │
│  ├─ Security Posture                                                   │
│  ├─ Threat Detection                                                   │
│  ├─ Vulnerabilities                                                    │
│  ├─ Assets                                                             │
│  ├─ Forensic Scores                                                    │
│  ├─ MITRE ATT&CK                                                       │
│  ├─ Compliance                                                         │
│  ├─ Gap Analysis                                                       │
│  ├─ Noise Analysis                                                     │
│  └─ ML Suppression                                                     │
│         ↓                                                               │
│  Analyst Dashboard & Actions                                           │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 📁 Document Navigation

### 🎯 Start Here
- **SOC_PLATFORM_MASTER_ARCHITECTURE.md** - Complete system overview
- **SOC_MODULES_QUICK_REFERENCE.md** - Module quick reference

### 📊 Detailed Module Flows
- **SOC_PLATFORM_DATA_FLOW_PART1.md** - Dashboard, Alert Triage, Security Posture, Threat Detection
- **SOC_PLATFORM_DATA_FLOW_PART2.md** - Vulnerabilities, Assets, Forensic Scores, MITRE ATT&CK
- **SOC_PLATFORM_DATA_FLOW_PART3.md** - Compliance, Gap Analysis, Noise Analysis, ML Suppression

### 📋 Reference Guides
- **SOC_PLATFORM_FLOW_DIAGRAMS_SUMMARY.md** - Summary and examples
- **SOC_PLATFORM_VISUAL_INDEX.md** - This file

---

## 🔄 Module Data Flow Paths

### Path 1: Alert Processing
```
Wazuh Alert → Ingestion → Normalization → Enrichment → 
FP Check → Correlation → Scoring → Triage → Analyst Action
```
**Modules**: Alert Triage, Forensic Scores, ML Suppression, Noise Analysis

### Path 2: Threat Detection
```
Wazuh Alerts → Detection Engine → Pattern Analysis → 
Correlation → Threat Attribution → Risk Scoring → Display
```
**Modules**: Threat Detection, MITRE ATT&CK, Forensic Scores

### Path 3: Vulnerability Management
```
Vulnerability Scanner → Ingestion → Asset Correlation → 
Risk Prioritization → Threat Intel Enrichment → 
Compliance Mapping → Remediation Tracking
```
**Modules**: Vulnerabilities, Assets, Forensic Scores, Compliance

### Path 4: Risk Scoring
```
Alert → Enrichment → Threat Intel Lookup → Asset Lookup → 
Vuln Check → Compliance Check → Behavioral Analysis → 
Risk Calculation
```
**Modules**: Forensic Scores, All other modules

### Path 5: Compliance Assessment
```
Compliance Framework → Control Definition → Evidence Collection → 
Assessment → Violation Detection → Remediation Tracking → 
Report Generation
```
**Modules**: Compliance, Gap Analysis, All data sources

---

## 🎯 Module Purposes & Key Metrics

| Module | Purpose | Key Metrics | Data Sources |
|--------|---------|-------------|--------------|
| **Dashboard** | Central hub | KPIs, trends, alerts | All modules |
| **Alert Triage** | Process alerts | MTTR, FP rate, volume | Wazuh, enrichment |
| **Security Posture** | Overall health | Security score, risk | All modules |
| **Threat Detection** | Detect threats | Threat count, actors | Alerts, threat intel |
| **Vulnerabilities** | Manage vulns | Vuln count, risk | Scanners, assets |
| **Assets** | Track assets | Asset count, risk | Discovery, agents |
| **Forensic Scores** | Risk scoring | Risk scores, trending | All data sources |
| **MITRE ATT&CK** | Map techniques | Techniques, tactics | Alerts, threat intel |
| **Compliance** | Track compliance | Compliance score | Frameworks, events |
| **Gap Analysis** | Find gaps | Gap count, impact | Compliance, controls |
| **Noise Analysis** | Reduce noise | Noise %, sources | Alerts, triage data |
| **ML Suppression** | ML filtering | Suppression score | Alerts, training data |

---

## 🔗 Module Dependencies

```
Dashboard (Hub)
├─ Alert Triage
├─ Security Posture
├─ Threat Detection
├─ Vulnerabilities
├─ Assets
├─ Forensic Scores
├─ MITRE ATT&CK
├─ Compliance
├─ Gap Analysis
├─ Noise Analysis
└─ ML Suppression

Alert Triage (Core)
├─ Wazuh (alerts)
├─ Alert Enrichment
├─ False Positive Engine
├─ Correlation Engine
└─ ML Suppression Engine

Forensic Scores (Scoring)
├─ Wazuh Alerts
├─ Alert Enrichment
├─ Threat Intelligence
├─ Assets
├─ Incidents
├─ Vulnerabilities
├─ Compliance
└─ Behavioral Analysis

Threat Detection (Analysis)
├─ Wazuh Alerts
├─ Detection Engine
├─ Correlation Engine
├─ Threat Intelligence
└─ MITRE ATT&CK

Vulnerabilities (Management)
├─ Vulnerability Scanners
├─ Assets
├─ Threat Intelligence
├─ Incidents
└─ Patch Management

Assets (Inventory)
├─ Asset Discovery
├─ Wazuh Agents
├─ Vulnerability Scanners
├─ Incidents
├─ Threat Intelligence
└─ Compliance

MITRE ATT&CK (Mapping)
├─ Wazuh Alerts
├─ MITRE Database
├─ Threat Intelligence
├─ Incidents
└─ Forensic Analysis

Compliance (Audit)
├─ Compliance Frameworks
├─ Wazuh Alerts
├─ Assets
├─ Vulnerabilities
├─ Incidents
├─ Access Control
└─ Configuration Management

Gap Analysis (Coverage)
├─ Compliance Framework
├─ Current Controls
├─ Wazuh Coverage
├─ Vulnerability Management
├─ Assets
├─ Threat Intelligence
└─ Incidents

Noise Analysis (Tuning)
├─ Wazuh Alerts
├─ Alert Triage Data
├─ False Positive Engine
├─ Historical Data
├─ Assets
├─ Threat Intelligence
└─ ML Models

ML Suppression (ML)
├─ Wazuh Alerts
├─ Alert Triage Data
├─ Historical Data
├─ Assets
├─ Threat Intelligence
├─ Network Data
└─ User Behavior
```

---

## 📈 Data Flow Complexity

### Simple Flows (1-2 steps)
- Dashboard aggregation
- Alert list retrieval
- Asset inventory

### Medium Flows (3-5 steps)
- Alert enrichment
- Vulnerability prioritization
- Compliance assessment

### Complex Flows (6+ steps)
- Risk scoring (8 steps)
- Threat detection (7 steps)
- Compliance reporting (7 steps)

---

## 🚀 Performance Characteristics

### Real-time Modules (< 200ms)
- Dashboard
- Alert Triage
- Threat Detection
- Forensic Scores
- ML Suppression

### Near Real-time (200-500ms)
- Security Posture
- Compliance
- Gap Analysis
- Noise Analysis

### Batch Processing (1+ hour)
- Vulnerability scanning
- Asset discovery
- Compliance audits

---

## 🔐 Data Security & Privacy

### Data Classification
- **Sensitive**: Alert details, asset info, user behavior
- **Confidential**: Threat intelligence, compliance data
- **Public**: Metrics, trends, reports

### Access Control
- Role-based access (Analyst, Manager, Admin)
- Module-level permissions
- Data-level encryption

### Audit Trail
- All actions logged
- Compliance tracking
- Incident investigation

---

## 📊 Typical Alert Flow Example

```
1. Wazuh detects SSH brute force attempt
   ↓
2. Alert ingested into system
   ↓
3. Log normalized (extract fields)
   ↓
4. Alert enriched (GeoIP: China, IP reputation: malicious)
   ↓
5. False positive check (no matching patterns)
   ↓
6. Correlation check (related alerts from same source)
   ↓
7. Risk scoring (score: 85/100)
   ↓
8. ML suppression check (confidence: 45%, not suppressed)
   ↓
9. Noise analysis (not noise, legitimate threat)
   ↓
10. Alert added to triage queue
    ↓
11. Analyst reviews alert
    ↓
12. Analyst marks as "Promote to Incident"
    ↓
13. Incident created with risk score 85
    ↓
14. Incident appears in dashboard
    ↓
15. Incident assigned to analyst
    ↓
16. Investigation begins
```

---

## 🎓 Learning Path

### Beginner
1. Read **SOC_PLATFORM_MASTER_ARCHITECTURE.md**
2. Review **SOC_MODULES_QUICK_REFERENCE.md**
3. Understand basic data flow

### Intermediate
1. Study **SOC_PLATFORM_DATA_FLOW_PART1.md** (4 core modules)
2. Learn module dependencies
3. Understand API endpoints

### Advanced
1. Study **SOC_PLATFORM_DATA_FLOW_PART2.md** (4 data modules)
2. Study **SOC_PLATFORM_DATA_FLOW_PART3.md** (4 analysis modules)
3. Understand complex data flows
4. Plan optimizations

### Expert
1. Review all diagrams
2. Understand all dependencies
3. Plan system modifications
4. Optimize performance

---

## 🔍 Quick Lookup

### "How does alert processing work?"
→ See **SOC_PLATFORM_DATA_FLOW_PART1.md** - Alert Triage section

### "What data sources feed the dashboard?"
→ See **SOC_PLATFORM_MASTER_ARCHITECTURE.md** - Data Sources section

### "How are risk scores calculated?"
→ See **SOC_PLATFORM_DATA_FLOW_PART2.md** - Forensic Scores section

### "What are module dependencies?"
→ See **SOC_MODULES_QUICK_REFERENCE.md** - Module Dependencies section

### "What are the API endpoints?"
→ See **SOC_MODULES_QUICK_REFERENCE.md** - API Endpoints section

### "How does threat detection work?"
→ See **SOC_PLATFORM_DATA_FLOW_PART1.md** - Threat Detection section

### "How is compliance assessed?"
→ See **SOC_PLATFORM_DATA_FLOW_PART3.md** - Compliance section

### "How does ML suppression work?"
→ See **SOC_PLATFORM_DATA_FLOW_PART3.md** - ML Suppression section

---

## 📞 Support & Questions

For questions about:
- **System architecture**: See SOC_PLATFORM_MASTER_ARCHITECTURE.md
- **Specific modules**: See SOC_PLATFORM_DATA_FLOW_PART1/2/3.md
- **Module overview**: See SOC_MODULES_QUICK_REFERENCE.md
- **Data flows**: See SOC_PLATFORM_FLOW_DIAGRAMS_SUMMARY.md
- **Navigation**: See this file (SOC_PLATFORM_VISUAL_INDEX.md)

---

## ✅ Checklist for Understanding

- [ ] Read SOC_PLATFORM_MASTER_ARCHITECTURE.md
- [ ] Review SOC_MODULES_QUICK_REFERENCE.md
- [ ] Study all 12 module flows
- [ ] Understand module dependencies
- [ ] Know API endpoints
- [ ] Understand data sources
- [ ] Know performance characteristics
- [ ] Understand security & privacy

Once complete, you'll have comprehensive understanding of the entire SOC platform!
