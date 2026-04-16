# SOC Platform - Master Architecture & Data Flow

## Complete System Architecture

```
┌──────────────────────────────────────────────────────────────────────────┐
│                         EXTERNAL DATA SOURCES                            │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │   Wazuh     │  │ Vulnerability│  │   Threat     │  │   Assets     │ │
│  │   (SIEM)    │  │   Scanners   │  │ Intelligence │  │  Discovery   │ │
│  │             │  │              │  │              │  │              │ │
│  │ • Alerts    │  │ • Nessus     │  │ • VirusTotal │  │ • CMDB       │ │
│  │ • Events    │  │ • OpenVAS    │  │ • AbuseIPDB  │  │ • Network    │ │
│  │ • Logs      │  │ • Qualys     │  │ • AlienVault │  │ • Cloud      │ │
│  │ • Rules     │  │ • CVE Data   │  │ • MISP       │  │ • Manual     │ │
│  └─────────────┘  └──────────────┘  └──────────────┘  └──────────────┘ │
│                                                                          │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │ Compliance  │  │   Incident   │  │    User      │  │   Network    │ │
│  │  Database   │  │  Management  │  │   Behavior   │  │   Traffic    │ │
│  │             │  │              │  │              │  │              │ │
│  │ • PCI-DSS   │  │ • Tickets    │  │ • Login logs │  │ • NetFlow    │ │
│  │ • HIPAA     │  │ • Status     │  │ • Activity   │  │ • Firewall   │ │
│  │ • SOC 2     │  │ • Timeline   │  │ • Behavior   │  │ • Proxy      │ │
│  │ • ISO 27001 │  │ • Notes      │  │ • Anomalies  │  │ • DNS        │ │
│  └─────────────┘  └──────────────┘  └──────────────┘  └──────────────┘ │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                      DATA INGESTION LAYER                                │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ Ingestion Service (backend/services/ingestion_service.py)       │  │
│  │                                                                  │  │
│  │ • Alert ingestion (Wazuh webhook)                               │  │
│  │ • Vulnerability ingestion (API polling)                         │  │
│  │ • Asset discovery (CMDB sync)                                   │  │
│  │ • Threat intelligence (API feeds)                               │  │
│  │ • Compliance data (Database sync)                               │  │
│  │ • Incident data (API integration)                               │  │
│  │ • User behavior (Log aggregation)                               │  │
│  │ • Network data (NetFlow collection)                             │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                      PROCESSING LAYER                                    │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │ Log Normalizer (backend/processors/log_normalizer.py)          │   │
│  │ • Parse raw logs                                               │   │
│  │ • Extract fields                                               │   │
│  │ • Standardize format                                           │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │ Alert Enrichment (backend/processors/alert_enrichment.py)      │   │
│  │ • GeoIP lookup                                                 │   │
│  │ • IP reputation                                                │   │
│  │ • Asset lookup                                                 │   │
│  │ • Threat intelligence enrichment                               │   │
│  │ • Historical context                                           │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │ Correlation Engine (backend/processors/correlation_engine.py)  │   │
│  │ • Alert correlation                                            │   │
│  │ • Campaign fingerprinting                                      │   │
│  │ • Time-window analysis                                         │   │
│  │ • Related event grouping                                       │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │ Detection Engine (backend/processors/detection_engine.py)      │   │
│  │ • Rule-based detection                                         │   │
│  │ • Anomaly detection                                            │   │
│  │ • Behavioral analysis                                          │   │
│  │ • Pattern matching                                             │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │ Forensic Score Engine (backend/processors/forensic_score_engine.py)│
│  │ • Risk scoring                                                 │   │
│  │ • Threat actor scoring                                         │   │
│  │ • Campaign risk assessment                                     │   │
│  │ • Unified risk calculation                                     │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │ False Positive Engine (backend/services/false_positive_engine.py)  │
│  │ • Pattern learning                                             │   │
│  │ • Confidence scoring                                           │   │
│  │ • Suppression rules                                            │   │
│  │ • Alert filtering                                              │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │ ML Suppression Engine (backend/processors/ml_suppression_engine.py)│
│  │ • ML model training                                            │   │
│  │ • Anomaly detection                                            │   │
│  │ • Pattern recognition                                          │   │
│  │ • Suppression scoring                                          │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │ Noise Analyzer (backend/processors/noise_analyzer.py)          │   │
│  │ • Noise detection                                              │   │
│  │ • Frequency analysis                                           │   │
│  │ • Pattern identification                                       │   │
│  │ • Tuning recommendations                                       │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │ Compliance Mapper (backend/processors/compliance_mapper.py)    │   │
│  │ • Control mapping                                              │   │
│  │ • Compliance assessment                                        │   │
│  │ • Violation detection                                          │   │
│  │ • Evidence collection                                          │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │ Gap Analyzer (backend/processors/gap_analyzer.py)              │   │
│  │ • Gap identification                                           │   │
│  │ • Coverage assessment                                          │   │
│  │ • Impact analysis                                              │   │
│  │ • Remediation planning                                         │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                      ANALYSIS LAYER                                      │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │ Threat Detection Analysis                                       │   │
│  │ • Threat actor attribution                                      │   │
│  │ • Campaign correlation                                          │   │
│  │ • Attack chain analysis                                         │   │
│  │ • MITRE mapping                                                 │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │ Risk Assessment                                                 │   │
│  │ • Asset risk scoring                                            │   │
│  │ • Vulnerability prioritization                                  │   │
│  │ • Incident risk calculation                                     │   │
│  │ • Overall security posture                                      │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │ Compliance & Audit                                              │   │
│  │ • Control assessment                                            │   │
│  │ • Compliance scoring                                            │   │
│  │ • Audit report generation                                       │   │
│  │ • Evidence documentation                                        │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                      STORAGE LAYER                                       │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌──────────────────────┐  ┌──────────────────────┐  ┌──────────────┐  │
│  │   PostgreSQL         │  │  Elasticsearch       │  │   Redis      │  │
│  │   (Relational)       │  │  (Time-series)       │  │   (Cache)    │  │
│  │                      │  │                      │  │              │  │
│  │ • Incidents          │  │ • Alerts             │  │ • Sessions   │  │
│  │ • Assets             │  │ • Events             │  │ • Metrics    │  │
│  │ • Vulnerabilities    │  │ • Logs               │  │ • Patterns   │  │
│  │ • Compliance         │  │ • Audit trail        │  │ • Cache      │  │
│  │ • Users              │  │ • Forensic data      │  │              │  │
│  │ • Playbooks          │  │ • Threat intel       │  │              │  │
│  └──────────────────────┘  └──────────────────────┘  └──────────────┘  │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                      API LAYER (REST APIs)                               │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ Alert API (backend/routes/alert_api.py)                         │  │
│  │ • GET /api/alerts - List alerts                                 │  │
│  │ • GET /api/alerts/{id} - Alert details                          │  │
│  │ • POST /api/alerts/{id}/mark-false-positive - Mark FP           │  │
│  │ • POST /api/alerts/{id}/promote - Promote to incident           │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ Dashboard API (backend/routes/dashboard_api.py)                 │  │
│  │ • GET /api/dashboard - Dashboard metrics                        │  │
│  │ • GET /api/dashboard/kpis - KPI data                            │  │
│  │ • GET /api/dashboard/trends - Trend data                        │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ Vulnerability API (backend/routes/vulnerability_api.py)         │  │
│  │ • GET /api/vulnerabilities - List vulnerabilities               │  │
│  │ • GET /api/vulnerabilities/{id} - Vuln details                  │  │
│  │ • GET /api/vulnerabilities/risk - Risk assessment               │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ Asset API (backend/routes/asset_api.py)                         │  │
│  │ • GET /api/assets - List assets                                 │  │
│  │ • GET /api/assets/{id} - Asset details                          │  │
│  │ • GET /api/assets/risk - Asset risk scores                      │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ Compliance API (backend/routes/compliance_api.py)               │  │
│  │ • GET /api/compliance - Compliance status                       │  │
│  │ • GET /api/compliance/controls - Control status                 │  │
│  │ • GET /api/compliance/violations - Violations                   │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ Forensic API (backend/routes/forensic_api.py)                   │  │
│  │ • GET /api/forensic-scores - Risk scores                        │  │
│  │ • GET /api/forensic-scores/trending - Score trends             │  │
│  │ • GET /api/forensic-scores/analysis - Analysis                 │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ MITRE API (backend/routes/mitre_api.py)                         │  │
│  │ • GET /api/mitre/techniques - Techniques detected               │  │
│  │ • GET /api/mitre/tactics - Tactics detected                     │  │
│  │ • GET /api/mitre/threat-actors - Threat actors                 │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ ML API (backend/routes/ml_api.py)                               │  │
│  │ • GET /api/ml/suppression - Suppression scores                  │  │
│  │ • GET /api/ml/anomalies - Detected anomalies                    │  │
│  │ • GET /api/ml/models - Model performance                        │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                      FRONTEND LAYER (React)                              │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ 1. Dashboard (frontend/src/pages/Dashboard.jsx)                 │  │
│  │    • Real-time metrics                                          │  │
│  │    • KPI cards                                                  │  │
│  │    • Trend charts                                               │  │
│  │    • Risk heatmap                                               │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ 2. Alert Triage (frontend/src/pages/Alerts.jsx)                │  │
│  │    • Alert list with pagination                                 │  │
│  │    • Bulk actions                                               │  │
│  │    • Triage metrics                                             │  │
│  │    • Analyst workload                                           │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ 3. Security Posture (frontend/src/pages/SecurityPosture.jsx)   │  │
│  │    • Overall security score                                     │  │
│  │    • Risk heatmap                                               │  │
│  │    • Metric breakdown                                           │  │
│  │    • Recommendations                                            │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ 4. Threat Detection (frontend/src/pages/ThreatDetection.jsx)   │  │
│  │    • Detected threats                                           │  │
│  │    • Threat actor profiles                                      │  │
│  │    • Campaign tracking                                          │  │
│  │    • Attack chains                                              │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ 5. Vulnerabilities (frontend/src/pages/Vulnerabilities.jsx)    │  │
│  │    • Vulnerability list                                         │  │
│  │    • Risk prioritization                                        │  │
│  │    • Remediation status                                         │  │
│  │    • SLA tracking                                               │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ 6. Assets (frontend/src/pages/Assets.jsx)                       │  │
│  │    • Asset inventory                                            │  │
│  │    • Asset details                                              │  │
│  │    • Risk scores                                                │  │
│  │    • Compliance status                                          │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ 7. Forensic Scores (frontend/src/pages/ForensicScores.jsx)     │  │
│  │    • Risk scores                                                │  │
│  │    • Score distribution                                         │  │
│  │    • Trending analysis                                          │  │
│  │    • Anomalies                                                  │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ 8. MITRE ATT&CK (frontend/src/pages/MitreAttack.jsx)           │  │
│  │    • Technique heatmap                                          │  │
│  │    • Tactic distribution                                        │  │
│  │    • Threat actor profiles                                      │  │
│  │    • Campaign mapping                                           │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ 9. Compliance (frontend/src/pages/Compliance.jsx)              │  │
│  │    • Compliance score                                           │  │
│  │    • Control status                                             │  │
│  │    • Violations                                                 │  │
│  │    • Audit reports                                              │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ 10. Gap Analysis (frontend/src/pages/GapAnalysis.jsx)          │  │
│  │     • Gap identification                                        │  │
│  │     • Impact assessment                                         │  │
│  │     • Remediation roadmap                                       │  │
│  │     • Timeline estimates                                        │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ 11. Noise Analysis (frontend/src/pages/NoiseAnalysis.jsx)      │  │
│  │     • Noise breakdown                                           │  │
│  │     • Top noise sources                                         │  │
│  │     • Tuning recommendations                                    │  │
│  │     • Effectiveness metrics                                     │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ 12. ML Suppression (frontend/src/pages/MLSuppression.jsx)      │  │
│  │     • Suppression scores                                        │  │
│  │     • Model performance                                         │  │
│  │     • Anomaly detection                                         │  │
│  │     • Recommendations                                           │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

## Data Flow Summary

```
External Data Sources
        ↓
Ingestion Layer (Normalize, Parse, Extract)
        ↓
Processing Layer (Enrich, Correlate, Score, Analyze)
        ↓
Analysis Layer (Detect, Assess, Audit, Plan)
        ↓
Storage Layer (PostgreSQL, Elasticsearch, Redis)
        ↓
API Layer (REST endpoints)
        ↓
Frontend Layer (12 React modules)
        ↓
Analyst Dashboard & Actions
```

## Key Integration Points

1. **Wazuh → Alert Triage**: Real-time alert ingestion and processing
2. **Vulnerability Scanners → Vulnerabilities**: Continuous vulnerability tracking
3. **Assets → All Modules**: Asset context for all analysis
4. **Threat Intelligence → Threat Detection**: Threat actor attribution
5. **Incidents → Dashboard**: Real-time incident metrics
6. **Compliance DB → Compliance**: Control assessment and reporting
7. **Historical Data → ML Models**: Training data for ML suppression
8. **All Modules → Dashboard**: Aggregated metrics and KPIs
