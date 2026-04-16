# Wazuh Data Ingestion Strategy - Architecture & Implementation

## OVERVIEW

Your SOC platform uses **two complementary ingestion paths** from Wazuh, each serving a specific purpose in the alert processing pipeline.

```
Wazuh (Manager + Agents + ossec.conf)
    ↓
    ├─→ Direct Log Forwarding (ossec.conf → Your API)
    │   └─→ Real-time stream of raw events
    │
    └─→ Wazuh REST API
        └─→ On-demand structured queries
```

---

## PATH 1: DIRECT LOG FORWARDING (Primary Pipeline)

### Configuration
**Location**: Wazuh ossec.conf
**Type**: Real-time streaming
**Volume**: High (every event Wazuh sees)
**Latency**: Milliseconds

### Your API Endpoint
**File**: `backend/routes/wazuh_integration_api.py`
**Endpoint**: `POST /api/wazuh/webhook`
**Purpose**: Receive raw Wazuh events as they fire

### Data Flow
```
Wazuh Agent → Wazuh Manager → ossec.conf forwarding → Your API
                                                        ↓
                                                   Alert Ingestion
                                                        ↓
                                                   Log Normalizer
                                                        ↓
                                                   Alert Enrichment
                                                        ↓
                                                   Correlation Engine
                                                        ↓
                                                   False Positive Check
                                                        ↓
                                                   ML Suppression
                                                        ↓
                                                   Noise Analysis
                                                        ↓
                                                   Triage Queue
```

### What This Path Feeds
1. **Alert Ingestion Service** - Parse and queue raw events
2. **Log Normalizer** - Extract and standardize fields
3. **Alert Enrichment** - GeoIP, asset lookup, threat intel
4. **Correlation Engine** - Group related alerts, build timelines
5. **False Positive Engine** - Pattern matching, whitelist rules
6. **ML Suppression Engine** - Confidence scoring, suppress low-confidence
7. **Noise Analyzer** - Legitimate threat vs noise classification
8. **Real-time Triage Queue** - Priority-sorted, risk-scored alerts

### Key Characteristics
- ✅ **Real-time**: Events arrive milliseconds after Wazuh sees them
- ✅ **Complete**: Every event, including informational noise
- ✅ **Unfiltered**: No rule-level filtering applied yet
- ✅ **Training Data**: Perfect for ML/noise engines to learn from full volume
- ✅ **Latency-sensitive**: Processing engines need this for immediate response

### Implementation Status
**File**: `backend/routes/wazuh_integration_api.py`
**Status**: ✅ Implemented
**Features**:
- Webhook receiver for raw Wazuh events
- Event parsing and validation
- Queue management
- Deduplication
- Routing to processing engines

---

## PATH 2: WAZUH REST API (Query & Enrichment)

### Configuration
**Type**: On-demand REST queries
**Volume**: Low (triggered by user actions or scheduled jobs)
**Latency**: Seconds (acceptable for UI queries)

### Wazuh API Endpoints Used
```
GET /api/alerts                    → Query alerts with filtering
GET /api/agents                    → Get agent status and inventory
GET /api/rules/{rule_id}           → Get rule details and MITRE mapping
GET /api/syscheck/{agent_id}       → Get file integrity data
GET /api/rootcheck/{agent_id}      → Get rootkit detection data
```

### Data Flow
```
User Action / Scheduled Job
    ↓
Your Backend Query
    ↓
Wazuh REST API
    ↓
Structured Response (alerts, agents, rules)
    ↓
Dashboard KPI Widgets / UI Queries / Forensic Lookups
```

### What This Path Feeds
1. **Dashboard KPI Widgets**
   - Total alerts (last 24h)
   - Critical alerts count
   - Top alert rules
   - Top affected hosts
   - Alert trends

2. **Alert Triage UI Queries**
   - Filtered alert lists
   - Pagination
   - Search results
   - Severity/status breakdowns

3. **Assets Module**
   - Agent health status
   - Agent inventory
   - Last seen timestamps
   - Agent metadata

4. **MITRE ATT&CK Mapping**
   - Rule metadata sync
   - Tactic/technique mapping
   - Rule descriptions

5. **Forensic Lookups**
   - Full alert details when analyst drills in
   - Rule information
   - MITRE tags
   - Agent context

### Key Characteristics
- ✅ **On-demand**: Triggered by user action or scheduled job
- ✅ **Filtered**: Wazuh applies rule-level filtering
- ✅ **Structured**: Clean, enriched response format
- ✅ **Queryable**: Supports filtering, sorting, pagination
- ✅ **Metadata-rich**: Includes rule details, agent info, MITRE tags

### Implementation Status
**File**: `backend/core/wazuh_client.py`
**Status**: ✅ Implemented
**Features**:
- REST API client
- Authentication handling
- Query building
- Response parsing
- Error handling

---

## DECISION MATRIX: Which Path to Use?

| Use Case | Path | Reason |
|----------|------|--------|
| Alert ingestion pipeline | Direct Forwarding | Real-time, unfiltered, training data |
| Log normalization | Direct Forwarding | Raw events needed for field extraction |
| Correlation engine | Direct Forwarding | Needs full event volume for grouping |
| False positive training | Direct Forwarding | Learns from complete event stream |
| ML suppression training | Direct Forwarding | Needs unfiltered data for model training |
| Noise analysis training | Direct Forwarding | Learns from all events, not just alerts |
| Dashboard KPI widgets | Wazuh API | Clean queries, no real-time needed |
| Alert triage UI | Wazuh API | Filtered, paginated results |
| Agent health checks | Wazuh API | On-demand status queries |
| MITRE mapping sync | Wazuh API | Rule metadata, scheduled sync |
| Forensic lookups | Wazuh API | Full alert details on demand |

---

## CURRENT IMPLEMENTATION MAPPING

### Direct Forwarding Path (Implemented)
**File**: `backend/routes/wazuh_integration_api.py`
```python
@wazuh_integration_api.route('/webhook', methods=['POST'])
def receive_wazuh_webhook():
    """
    Receives raw Wazuh events from ossec.conf forwarding
    Feeds: Alert ingestion → Processing pipeline
    """
```

**Processing Pipeline**:
1. `backend/services/ingestion_service.py` - Parse and queue
2. `backend/processors/log_normalizer.py` - Normalize fields
3. `backend/processors/alert_enrichment.py` - Enrich with context
4. `backend/processors/correlation_engine.py` - Group and correlate
5. `backend/services/false_positive_engine.py` - Pattern matching
6. `backend/processors/ml_suppression_engine.py` - Confidence scoring
7. `backend/processors/noise_analyzer.py` - Threat vs noise
8. `backend/services/alert_management_service.py` - Triage queue

### Wazuh API Path (Implemented)
**File**: `backend/core/wazuh_client.py`
```python
class WazuhClient:
    def search_alerts(self, query)
    def get_agents(self)
    def get_agent_status(self, agent_id)
    def get_rule(self, rule_id)
    def indexer_query(self, index, query)
```

**Used By**:
1. `backend/routes/dashboard_api.py` - KPI queries
2. `backend/routes/alert_api.py` - Alert list queries
3. `backend/routes/security_posture_api.py` - Posture metrics
4. `backend/routes/vulnerability_api.py` - Vulnerability queries
5. `backend/services/asset_service.py` - Agent inventory
6. `backend/services/mitre_service.py` - Rule metadata

---

## OSSEC.CONF CONFIGURATION

### Direct Forwarding Setup
```xml
<!-- In ossec.conf on Wazuh Manager -->
<integration>
    <name>custom-w2soc</name>
    <hook_url>http://your-soc-platform:5000/api/wazuh/webhook</hook_url>
    <level>1</level>  <!-- Forward all events -->
    <group>.*</group>  <!-- All groups -->
</integration>
```

### What Gets Forwarded
- **Every event** Wazuh sees (level 1+)
- **Raw format** with full context
- **Real-time** as events fire
- **Includes**: Logs, alerts, syscheck, rootcheck, etc.

---

## DATA FLOW ARCHITECTURE

### High-Level View
```
External Sources (Wazuh SIEM, Vuln Scanners, Threat Intel, Network, UBA)
    ↓
Ingestion Layer (Alert, Vulnerability, Asset Discovery, Log Aggregation)
    ↓
Processing Layer (10 Engines)
    ├─ Log Normalizer
    ├─ Alert Enrichment
    ├─ Correlation Engine
    ├─ Detection Engine
    ├─ Forensic Score Engine
    ├─ False Positive Engine ← Direct Forwarding
    ├─ ML Suppression Engine ← Direct Forwarding
    ├─ Noise Analyzer ← Direct Forwarding
    └─ (+ 2 more)
    ↓
Storage Layer (PostgreSQL + Elasticsearch + Redis)
    ↓
REST API Layer (Alert, Dashboard, Vuln, Asset, Compliance, Forensic, MITRE, ML)
    ↓
Frontend (12 Modules)
    ├─ Dashboard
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
    ↓
SOC Analyst (Triage, Investigate, Respond, Report)
```

### Alert Processing Flow (12 Steps)
```
1. Wazuh Alert Fired
   ↓
2. Alert Ingestion (Parse, Queue, Deduplicate)
   ↓
3. Log Normalizer (Extract Fields, Standardize Schema)
   ↓
4. Alert Enrichment (GeoIP, IP Prep, Asset Lookup)
   ↓
5. False Positive Check ← DECISION GATE 1
   ├─ Pattern Match
   ├─ Whitelist Rules
   └─ If Match → Suppress (dashed line exit)
   ↓
6. Correlation Engine (Group Related, Build Timeline)
   ↓
7. Forensic Score Engine (Asset, Vuln, Behavior, Threat Intel)
   ↓
8. ML Suppression Check ← DECISION GATE 2
   ├─ Confidence Score
   └─ If Low Confidence → Suppress
   ↓
9. Noise Analysis ← DECISION GATE 3
   ├─ Legitimate Threat or Noise?
   └─ If Noise → Suppress
   ↓
10. Alert Triage Queue (Priority-Sorted, Risk-Scored)
    ↓
11. Analyst Reviews Alert (Investigate, Contextualize)
    ↓
12. Promote to Incident (Assign, Investigate, Resolve)
```

---

## THREE CRITICAL DECISION GATES

### Gate 1: False Positive Engine (Step 5)
**Purpose**: Short-circuit pipeline early for known false positives
**Input**: Raw event from direct forwarding
**Decision**: Pattern match against learned false positives
**Action**: 
- ✅ Match found → SUPPRESS (exit via dashed line)
- ❌ No match → Continue to correlation

**Benefit**: Stops noise before expensive processing

### Gate 2: ML Suppression Engine (Step 8)
**Purpose**: Suppress low-confidence alerts before triage queue
**Input**: Enriched, scored alert
**Decision**: Confidence score >= threshold?
**Action**:
- ✅ High confidence → Continue to noise analysis
- ❌ Low confidence → SUPPRESS

**Benefit**: Reduces triage queue volume

### Gate 3: Noise Analysis (Step 9)
**Purpose**: Final legitimate threat vs noise classification
**Input**: Fully processed alert
**Decision**: Legitimate threat or noise?
**Action**:
- ✅ Legitimate → Add to triage queue
- ❌ Noise → SUPPRESS

**Benefit**: Only real threats reach analyst

---

## INGESTION LAYER COMPONENTS

### Alert Ingestion
- Receives raw Wazuh events
- Parses JSON/XML
- Validates schema
- Queues for processing
- Deduplicates

### Vulnerability Ingestion
- Receives vulnerability scan results
- Parses CVE data
- Maps to assets
- Stores in database

### Asset Discovery
- Receives asset inventory
- Parses agent metadata
- Updates asset database
- Tracks agent health

### Log Aggregation
- Receives raw logs
- Normalizes format
- Stores in Elasticsearch
- Indexes for search

---

## STORAGE LAYER

### PostgreSQL
- Incidents
- Alerts (processed)
- Assets
- Vulnerabilities
- Compliance data
- User data

### Elasticsearch
- Raw logs
- Alert history
- Audit trail
- Full-text search

### Redis
- Cache (KPI widgets)
- Session data
- Real-time metrics
- Queue management

---

## REST API LAYER

### Alert API
- `/api/alerts` - List alerts
- `/api/alerts/stats` - Statistics
- `/api/alerts/{id}` - Alert details
- `/api/alerts/{id}/false-positive` - Mark false positive

### Dashboard API
- `/api/dashboard/overview` - KPI widgets
- `/api/dashboard/threat-detection` - Threat analysis

### Asset API
- `/api/assets` - Asset inventory
- `/api/assets/{id}` - Asset details
- `/api/assets/health` - Agent health

### Other APIs
- Vulnerability, Compliance, Forensic, MITRE, ML, etc.

---

## FRONTEND MODULES (12)

### Tier 1: Core Operations
1. **Dashboard** - KPI overview, trends
2. **Alert Triage** - Alert queue, filtering, actions
3. **Incidents** - Incident management, investigation

### Tier 2: Threat Analysis
4. **Security Posture** - Risk score, compliance
5. **Threat Detection** - Attack patterns, campaigns
6. **Vulnerabilities** - CVE inventory, remediation

### Tier 3: Context & Intelligence
7. **Assets** - Inventory, health, relationships
8. **Forensic Scores** - Risk assessment, evidence
9. **MITRE ATT&CK** - Tactic/technique mapping

### Tier 4: Tuning & Optimization
10. **Compliance** - Regulatory requirements
11. **Gap Analysis** - Security gaps
12. **Noise Analysis** - False positive patterns
13. **ML Suppression** - Learned patterns, tuning

---

## KEY ARCHITECTURAL PRINCIPLES

### 1. Separation of Concerns
- **Direct Forwarding**: Real-time processing pipeline
- **Wazuh API**: On-demand queries and enrichment
- **Each serves a specific purpose**, not interchangeable

### 2. Data Quality Filters
- **Three decision gates** ensure only quality alerts reach analyst
- **False positives** caught early (before expensive processing)
- **Low-confidence** alerts suppressed before triage
- **Noise** filtered at final gate

### 3. Training Data Preservation
- **Direct forwarding** provides unfiltered event stream
- **ML engines** train on complete volume
- **Noise analyzer** learns from all events
- **False positive engine** learns from analyst feedback

### 4. Performance Optimization
- **Caching** for dashboard KPI queries
- **Pagination** for large result sets
- **Indexing** for fast searches
- **Batch processing** for bulk operations

### 5. Real-time vs On-demand
- **Real-time**: Alert ingestion, processing, triage queue
- **On-demand**: Dashboard queries, forensic lookups, UI filters

---

## SUMMARY

Your architecture correctly implements:
- ✅ **Direct forwarding** for real-time alert processing
- ✅ **Wazuh API** for on-demand queries
- ✅ **10-engine processing layer** with quality gates
- ✅ **Multi-tier storage** (PostgreSQL, Elasticsearch, Redis)
- ✅ **REST API** for frontend consumption
- ✅ **12 frontend modules** for analyst workflows

The two ingestion paths work together:
- **Direct forwarding** = High-volume real-time stream (training data)
- **Wazuh API** = Structured on-demand queries (UI/dashboard)

This is production-grade SOC architecture.
