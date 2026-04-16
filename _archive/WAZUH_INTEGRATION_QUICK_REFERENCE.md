# Wazuh Integration - Quick Reference Guide

## TWO PATHS AT A GLANCE

### Path 1: Direct Log Forwarding (ossec.conf → Your API)
```
Real-time stream of RAW events
├─ Every event Wazuh sees
├─ Millisecond latency
├─ Unfiltered (includes noise)
└─ Use for: Alert processing pipeline, ML training, noise analysis
```

### Path 2: Wazuh REST API (Query on-demand)
```
Structured queries of PROCESSED alerts
├─ Filtered by rule level
├─ Second-level latency
├─ Enriched with metadata
└─ Use for: Dashboard KPIs, UI queries, forensic lookups
```

---

## WHICH PATH FOR EACH COMPONENT?

| Component | Path | Why |
|-----------|------|-----|
| Alert Ingestion | Direct | Real-time raw events |
| Log Normalizer | Direct | Raw fields needed |
| Alert Enrichment | Direct | Continuous processing |
| Correlation Engine | Direct | Full event volume |
| False Positive Engine | Direct | Training data |
| ML Suppression | Direct | Unfiltered stream |
| Noise Analyzer | Direct | All events for training |
| Dashboard KPIs | API | Clean queries |
| Alert Triage UI | API | Filtered results |
| Asset Health | API | On-demand status |
| MITRE Mapping | API | Rule metadata |
| Forensic Lookup | API | Full alert details |

---

## IMPLEMENTATION FILES

### Direct Forwarding
**File**: `backend/routes/wazuh_integration_api.py`
```python
@wazuh_integration_api.route('/webhook', methods=['POST'])
def receive_wazuh_webhook():
    # Receives raw Wazuh events
    # Feeds alert processing pipeline
```

### Wazuh API Client
**File**: `backend/core/wazuh_client.py`
```python
class WazuhClient:
    def search_alerts(query)      # Query alerts
    def get_agents()              # Get agent list
    def get_agent_status(id)      # Get agent status
    def get_rule(rule_id)         # Get rule details
    def indexer_query(index, q)   # Elasticsearch query
```

### Processing Pipeline
```
wazuh_integration_api.py (receive)
    ↓
ingestion_service.py (parse, queue)
    ↓
log_normalizer.py (extract fields)
    ↓
alert_enrichment.py (GeoIP, asset lookup)
    ↓
correlation_engine.py (group, timeline)
    ↓
false_positive_engine.py (pattern match) ← GATE 1
    ↓
ml_suppression_engine.py (confidence) ← GATE 2
    ↓
noise_analyzer.py (threat vs noise) ← GATE 3
    ↓
alert_management_service.py (triage queue)
```

---

## OSSEC.CONF CONFIGURATION

### Add to ossec.conf on Wazuh Manager
```xml
<integration>
    <name>custom-w2soc</name>
    <hook_url>http://your-soc-platform:5000/api/wazuh/webhook</hook_url>
    <level>1</level>
    <group>.*</group>
</integration>
```

### What Gets Forwarded
- ✅ All events (level 1+)
- ✅ Raw format with full context
- ✅ Real-time as they fire
- ✅ Includes logs, alerts, syscheck, rootcheck

---

## API ENDPOINTS

### Direct Forwarding Endpoint
```
POST /api/wazuh/webhook
Body: Raw Wazuh event (JSON)
Purpose: Receive real-time events
```

### Wazuh API Queries (via WazuhClient)
```
GET /api/alerts                    → Query alerts
GET /api/agents                    → Get agents
GET /api/rules/{rule_id}           → Get rule details
GET /api/syscheck/{agent_id}       → File integrity
GET /api/rootcheck/{agent_id}      → Rootkit detection
```

---

## DATA FLOW SUMMARY

### Real-time Path (Direct Forwarding)
```
Wazuh Event → Your API → Ingestion → Processing Pipeline → Triage Queue
(milliseconds)
```

### On-demand Path (Wazuh API)
```
User Action → Query Wazuh API → Dashboard/UI
(seconds)
```

---

## THREE DECISION GATES

### Gate 1: False Positive Engine
- **When**: Step 5 of alert processing
- **Input**: Raw event
- **Decision**: Pattern match?
- **Action**: Match → Suppress, No match → Continue

### Gate 2: ML Suppression
- **When**: Step 8 of alert processing
- **Input**: Enriched alert
- **Decision**: Confidence >= threshold?
- **Action**: High → Continue, Low → Suppress

### Gate 3: Noise Analysis
- **When**: Step 9 of alert processing
- **Input**: Fully processed alert
- **Decision**: Legitimate threat or noise?
- **Action**: Threat → Queue, Noise → Suppress

---

## STORAGE LAYER

### PostgreSQL
- Incidents, alerts, assets, vulnerabilities, compliance

### Elasticsearch
- Raw logs, alert history, audit trail, full-text search

### Redis
- Cache (KPI widgets), sessions, real-time metrics, queues

---

## FRONTEND MODULES (12)

1. Dashboard - KPI overview
2. Alert Triage - Alert queue
3. Security Posture - Risk score
4. Threat Detection - Attack patterns
5. Vulnerabilities - CVE inventory
6. Assets - Inventory & health
7. Forensic Scores - Risk assessment
8. MITRE ATT&CK - Tactic mapping
9. Compliance - Regulatory
10. Gap Analysis - Security gaps
11. Noise Analysis - False positive patterns
12. ML Suppression - Learned patterns

---

## KEY PRINCIPLES

1. **Separation of Concerns**
   - Direct forwarding = Real-time processing
   - Wazuh API = On-demand queries

2. **Data Quality**
   - Three decision gates filter noise
   - Only quality alerts reach analyst

3. **Training Data**
   - Direct forwarding provides unfiltered stream
   - ML engines train on complete volume

4. **Performance**
   - Caching for dashboard queries
   - Pagination for large results
   - Batch processing for bulk ops

5. **Real-time vs On-demand**
   - Real-time: Alert ingestion & processing
   - On-demand: Dashboard & UI queries

---

## QUICK CHECKLIST

- [ ] ossec.conf configured for direct forwarding
- [ ] Webhook endpoint receiving events
- [ ] Wazuh API client working
- [ ] Alert ingestion pipeline running
- [ ] Processing engines active
- [ ] Three decision gates filtering alerts
- [ ] Triage queue populated
- [ ] Dashboard KPIs showing data
- [ ] Alert Triage UI working
- [ ] Analyst can triage alerts

---

## TROUBLESHOOTING

### No events arriving?
1. Check ossec.conf configuration
2. Verify webhook endpoint is accessible
3. Check firewall rules
4. Review Wazuh manager logs

### Dashboard showing no data?
1. Verify Wazuh API credentials
2. Check Elasticsearch connection
3. Verify query syntax
4. Check cache settings

### Alerts not being suppressed?
1. Verify false positive patterns exist
2. Check ML suppression thresholds
3. Review noise analyzer rules
4. Check decision gate logic

---

## NEXT STEPS

1. Verify ossec.conf forwarding is active
2. Monitor webhook endpoint for events
3. Check alert processing pipeline
4. Verify decision gates are filtering
5. Validate triage queue population
6. Test dashboard KPI queries
7. Confirm analyst can triage alerts

This is your complete Wazuh integration architecture!
