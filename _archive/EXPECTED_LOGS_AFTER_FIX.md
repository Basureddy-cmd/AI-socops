# Expected Logs After Incident Persistence Fix

## What You Should See in Logs

### When Alerts Are Processed

```
2026-03-10 12:30:25,123 - backend.processors.correlation_engine - INFO - No existing incident found for fingerprint a3f5b2c8... Creating new incident with 15 alerts
2026-03-10 12:30:25,456 - backend.processors.correlation_engine - INFO - Created and persisted incident INC-2026-000001: confidence=85, risk_score=54, severity=Medium
```

### Background Escalation Check (Every 5 minutes)

```
2026-03-10 12:35:00,000 - backend.app - INFO - Running automatic escalation check...
2026-03-10 12:35:00,123 - backend.services.escalation_engine - INFO - Checking 3 active incidents for escalation...
2026-03-10 12:35:00,456 - backend.services.escalation_engine - INFO - Escalation check complete. Triggered: 1, Errors: 0
```

### Background Auto-Closure Check (Every hour)

```
2026-03-10 13:00:00,000 - backend.app - INFO - Running automatic incident closure check...
2026-03-10 13:00:00,123 - backend.services.incident_manager - INFO - Checking 5 incidents for auto-closure...
2026-03-10 13:00:00,456 - backend.services.incident_manager - INFO - Auto-closure check complete. Resolved: 0, Closed: 0, Errors: 0
```

### API Requests

```
2026-03-10 12:31:00,000 - backend.routes.incident_api - INFO - GET /api/incidents/active - 200 - 0.15s
2026-03-10 12:31:05,000 - backend.routes.incident_api - INFO - GET /api/incidents/INC-2026-000001 - 200 - 0.08s
```

---

## What You Should NOT See Anymore

### ❌ Empty Incident Lists
```
# BEFORE FIX:
"total_incidents": 0,
"incidents": []

# AFTER FIX:
"total_incidents": 3,
"incidents": [
    {"incident_id": "INC-2026-000001", ...},
    {"incident_id": "INC-2026-000002", ...},
    {"incident_id": "INC-2026-000003", ...}
]
```

### ❌ Escalation Check With No Incidents
```
# BEFORE FIX:
"Escalation check complete. Triggered: 0, Errors: 0"

# AFTER FIX:
"Escalation check complete. Triggered: 1, Errors: 0"
```

---

## Database Verification

### Check Incidents Table

```sql
-- Should show incidents now
SELECT COUNT(*) FROM incident;
-- Result: 3 (or however many were created)

-- View recent incidents
SELECT incident_id, title, severity, status, created_at 
FROM incident 
ORDER BY created_at DESC 
LIMIT 5;

-- Result:
-- incident_id    | title                          | severity | status | created_at
-- INC-2026-000001 | SSH Brute Force Attack (11...) | Medium   | New    | 2026-03-10 12:30:25
-- INC-2026-000002 | Web Attack Campaign (23...)    | High     | New    | 2026-03-10 12:28:15
-- INC-2026-000003 | Windows Auth Failure (8...)    | Low      | New    | 2026-03-10 12:25:45
```

### Check Incident Alerts Linkage

```sql
-- Verify alerts are linked to incidents
SELECT i.incident_id, COUNT(ia.alert_id) as alert_count
FROM incident i
LEFT JOIN incident_alert ia ON i.incident_id = ia.incident_id
GROUP BY i.incident_id
ORDER BY alert_count DESC;

-- Result:
-- incident_id    | alert_count
-- INC-2026-000001 | 15
-- INC-2026-000002 | 23
-- INC-2026-000003 | 8
```

### Check Timeline Entries

```sql
-- Verify timeline entries are created
SELECT incident_id, event_type, description, timestamp
FROM incident_timeline
WHERE incident_id = 'INC-2026-000001'
ORDER BY timestamp;

-- Result:
-- incident_id    | event_type       | description                    | timestamp
-- INC-2026-000001 | incident_created | Incident created from 15 alerts | 2026-03-10 12:30:25
```

---

## Frontend Verification

### Incidents Page Should Show

```
Active Incidents: 3
Critical: 0
High Severity: 1
Avg Response Time: 15m

[Incident List]
├─ INC-2026-000001: SSH Brute Force Attack (11 attempts)
│  Status: New | Severity: Medium | Risk: 54
│  Related Alerts: 15 | Source IPs: 3 | Affected Hosts: 2
│
├─ INC-2026-000002: Web Attack Campaign (23 requests)
│  Status: New | Severity: High | Risk: 78
│  Related Alerts: 23 | Source IPs: 5 | Affected Hosts: 1
│
└─ INC-2026-000003: Windows Auth Failure (8 attempts)
   Status: New | Severity: Low | Risk: 32
   Related Alerts: 8 | Source IPs: 1 | Affected Hosts: 4
```

---

## API Response Verification

### GET /api/incidents/active

```json
{
  "success": true,
  "incidents": [
    {
      "incident_id": "INC-2026-000001",
      "title": "SSH Brute Force Attack (11 attempts)",
      "description": "SSH brute force attack campaign detected with 11 authentication attempts from 3 source IP(s) targeting 2 host(s)",
      "severity": "Medium",
      "priority": "Medium",
      "status": "New",
      "risk_score": 54,
      "confidence_score": 85,
      "alert_count": 15,
      "created_at": "2026-03-10T12:30:25.840729",
      "updated_at": "2026-03-10T12:30:25.840729"
    }
  ],
  "pagination": {
    "page": 1,
    "page_size": 50,
    "total_count": 3,
    "total_pages": 1
  }
}
```

### GET /api/incidents/INC-2026-000001

```json
{
  "success": true,
  "incident": {
    "incident_id": "INC-2026-000001",
    "title": "SSH Brute Force Attack (11 attempts)",
    "status": "New",
    "severity": "Medium",
    "risk_score": 54,
    "alert_count": 15,
    "mitre_techniques": ["T1110.001"],
    "mitre_tactics": ["Credential Access"]
  },
  "timeline": [
    {
      "event_type": "incident_created",
      "description": "Incident created from 15 alerts",
      "timestamp": "2026-03-10T12:30:25.840729"
    }
  ],
  "alert_ids": ["alert-001", "alert-002", ...],
  "alert_count": 15
}
```

---

## Troubleshooting

### If You Don't See Incidents

1. **Check if alerts are being generated**
   ```bash
   # Check Wazuh for recent alerts
   curl http://localhost:55000/api/events?pretty
   ```

2. **Check if correlation engine is running**
   ```bash
   # Look for correlation logs
   grep "correlate_alerts" backend.log
   ```

3. **Check if database connection is working**
   ```bash
   # Test database
   python -c "from backend.database.db_config import get_db_session; from backend.database.models import Incident; session = get_db_session(); print(session.query(Incident).count())"
   ```

4. **Check if incident_manager is initialized**
   ```bash
   # Look for incident manager logs
   grep "IncidentManager" backend.log
   ```

---

## Summary

After the fix, you should see:

✅ Incidents being created and persisted  
✅ Escalation checks running on real incidents  
✅ Auto-closure checks running on real incidents  
✅ Frontend displaying incidents  
✅ API endpoints returning incidents  
✅ Database containing incident records  

If you see these logs and data, **your incident management system is working correctly!**
