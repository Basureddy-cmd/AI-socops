# Incident Management System - Verification Checklist

## Pre-Deployment Checklist

### Code Changes
- [x] Modified `backend/processors/correlation_engine.py`
- [x] Added incident persistence logic
- [x] No syntax errors
- [x] All imports present
- [x] incident_manager is initialized
- [x] Backward compatible (no breaking changes)

### Testing
- [x] Created `test_incident_persistence.py`
- [x] Test passes successfully
- [x] Incidents are persisted to database
- [x] Incident IDs are generated correctly
- [x] Alert linkage works
- [x] Timeline entries are created

### Documentation
- [x] INCIDENT_PERSISTENCE_FIX.md - Detailed fix documentation
- [x] EXPECTED_LOGS_AFTER_FIX.md - Expected log output
- [x] CODE_CHANGE_DETAILS.md - Code change details
- [x] CROSS_VERIFICATION_SUMMARY.md - Summary
- [x] VERIFICATION_CHECKLIST.md - This checklist

---

## Post-Deployment Verification

### Step 1: Restart Backend
```bash
# Stop current backend
# Start new backend
python backend/app.py
```

**Verification:**
- [ ] Backend starts without errors
- [ ] No import errors
- [ ] No database connection errors
- [ ] Scheduler starts (see "Background task scheduler started" in logs)

### Step 2: Check Logs for Startup Messages
```bash
# Look for these messages in logs:
grep "Background task scheduler started" backend.log
grep "Escalation check" backend.log
grep "Auto-closure check" backend.log
```

**Expected:**
```
Background task scheduler started (escalation: 5min, auto-closure: 1hr)
```

**Verification:**
- [ ] Scheduler started successfully
- [ ] No errors in startup

### Step 3: Generate Test Alerts
```bash
# Option A: Run test script
python test_incident_persistence.py

# Option B: Generate alerts in Wazuh
# Create some security events in your monitored systems
```

**Verification:**
- [ ] Test script runs successfully
- [ ] Test shows "SUCCESS: 1 incident(s) persisted to database!"
- [ ] Or: Wazuh alerts are generated

### Step 4: Check Database for Incidents
```bash
# Connect to PostgreSQL
psql -U soc_user -d soc_db

# Check incident count
SELECT COUNT(*) FROM incident;

# View recent incidents
SELECT incident_id, title, severity, status, created_at 
FROM incident 
ORDER BY created_at DESC 
LIMIT 5;
```

**Expected:**
```
count
-----
  1 (or more)

incident_id    | title                          | severity | status | created_at
INC-2026-000001 | SSH Brute Force Attack (11...) | Medium   | New    | 2026-03-10 12:30:25
```

**Verification:**
- [ ] Incident count > 0 (not 0)
- [ ] Recent incidents are visible
- [ ] Timestamps are recent

### Step 5: Check Incident-Alert Linkage
```sql
-- Verify alerts are linked to incidents
SELECT i.incident_id, COUNT(ia.alert_id) as alert_count
FROM incident i
LEFT JOIN incident_alert ia ON i.incident_id = ia.incident_id
GROUP BY i.incident_id
ORDER BY alert_count DESC;
```

**Expected:**
```
incident_id    | alert_count
INC-2026-000001 | 15
```

**Verification:**
- [ ] Incidents have linked alerts
- [ ] Alert counts match expected values

### Step 6: Check Timeline Entries
```sql
-- Verify timeline entries are created
SELECT incident_id, event_type, description, timestamp
FROM incident_timeline
WHERE incident_id = 'INC-2026-000001'
ORDER BY timestamp;
```

**Expected:**
```
incident_id    | event_type       | description                    | timestamp
INC-2026-000001 | incident_created | Incident created from 15 alerts | 2026-03-10 12:30:25
```

**Verification:**
- [ ] Timeline entries exist
- [ ] Event type is "incident_created"
- [ ] Description is correct

### Step 7: Check Frontend Display
```
1. Open browser
2. Navigate to http://localhost:3000/incidents
3. Check if incidents are displayed
```

**Expected:**
```
Active Incidents: 1
Critical: 0
High Severity: 0

[Incident List]
├─ INC-2026-000001: SSH Brute Force Attack (11 attempts)
   Status: New | Severity: Medium | Risk: 54
   Related Alerts: 15 | Source IPs: 3 | Affected Hosts: 2
```

**Verification:**
- [ ] Incidents page loads
- [ ] Incidents are displayed (not empty)
- [ ] Incident details are correct
- [ ] Alert counts match database

### Step 8: Check API Endpoints
```bash
# Get active incidents
curl http://localhost:5000/api/incidents/active

# Get specific incident
curl http://localhost:5000/api/incidents/INC-2026-000001

# Search incidents
curl "http://localhost:5000/api/incidents/search?severity=Medium"
```

**Expected:**
```json
{
  "success": true,
  "incidents": [
    {
      "incident_id": "INC-2026-000001",
      "title": "SSH Brute Force Attack (11 attempts)",
      "severity": "Medium",
      "status": "New",
      "risk_score": 54,
      "alert_count": 15
    }
  ]
}
```

**Verification:**
- [ ] API returns incidents (not empty list)
- [ ] Incident data is correct
- [ ] Pagination works

### Step 9: Check Escalation Engine
```bash
# Wait 5 minutes for escalation check to run
# Check logs for escalation messages
grep "Running automatic escalation check" backend.log
grep "Escalation check complete" backend.log
```

**Expected:**
```
Running automatic escalation check...
Escalation check complete. Triggered: 0, Errors: 0
```

**Verification:**
- [ ] Escalation check runs
- [ ] No errors
- [ ] Processes incidents (if any meet escalation criteria)

### Step 10: Check Auto-Closure Engine
```bash
# Wait 1 hour for auto-closure check to run
# Or check logs for auto-closure messages
grep "Running automatic incident closure check" backend.log
grep "Auto-closure check complete" backend.log
```

**Expected:**
```
Running automatic incident closure check...
Auto-closure check complete. Resolved: 0, Closed: 0, Errors: 0
```

**Verification:**
- [ ] Auto-closure check runs
- [ ] No errors
- [ ] Processes incidents (if any meet closure criteria)

---

## Troubleshooting

### Issue: No Incidents in Database

**Check:**
1. Are alerts being generated?
   ```bash
   grep "Enriched" backend.log | tail -5
   ```

2. Is correlation engine running?
   ```bash
   grep "correlate_alerts" backend.log | tail -5
   ```

3. Is database connection working?
   ```bash
   python -c "from backend.database.db_config import get_db_session; from backend.database.models import Incident; session = get_db_session(); print(session.query(Incident).count())"
   ```

4. Check for errors in logs
   ```bash
   grep "ERROR" backend.log | tail -10
   ```

### Issue: Incidents in Memory but Not in Database

**Check:**
1. Is incident_manager initialized?
   ```bash
   grep "IncidentManager" backend.log
   ```

2. Is create_incident being called?
   ```bash
   grep "Created and persisted incident" backend.log
   ```

3. Check for database errors
   ```bash
   grep "Failed to persist incident" backend.log
   ```

### Issue: Frontend Shows Empty Incidents

**Check:**
1. Is API returning incidents?
   ```bash
   curl http://localhost:5000/api/incidents/active
   ```

2. Is frontend making API calls?
   ```bash
   # Check browser console for errors
   # Check network tab for API responses
   ```

3. Is frontend code correct?
   ```bash
   grep "getActiveIncidents" frontend/src/pages/Incidents.jsx
   ```

---

## Performance Verification

### Database Query Performance
```sql
-- Check incident query performance
EXPLAIN ANALYZE
SELECT * FROM incident 
WHERE status IN ('New', 'Investigating')
ORDER BY created_at DESC
LIMIT 50;
```

**Expected:**
- Query time < 100ms
- Uses index on status and created_at

### API Response Time
```bash
# Check API response time
time curl http://localhost:5000/api/incidents/active
```

**Expected:**
- Response time < 500ms
- Status 200

---

## Rollback Plan

If issues occur:

1. **Revert Code Change**
   ```bash
   git checkout backend/processors/correlation_engine.py
   ```

2. **Restart Backend**
   ```bash
   python backend/app.py
   ```

3. **Verify Rollback**
   ```bash
   grep "Created and persisted incident" backend.log
   # Should not appear
   ```

---

## Sign-Off

### Deployment Checklist
- [ ] All pre-deployment checks passed
- [ ] Code changes reviewed
- [ ] Tests passed
- [ ] Documentation complete

### Post-Deployment Checklist
- [ ] Backend restarted successfully
- [ ] Incidents persisted to database
- [ ] Frontend displays incidents
- [ ] API endpoints return incidents
- [ ] Escalation engine processes incidents
- [ ] Auto-closure engine processes incidents
- [ ] No errors in logs
- [ ] Performance acceptable

### Final Verification
- [ ] System is ready for production
- [ ] All components working correctly
- [ ] Incident management is fully functional

---

## Summary

**Status:** ✅ **READY FOR DEPLOYMENT**

**Changes:**
- 1 file modified: `backend/processors/correlation_engine.py`
- 1 critical bug fixed: Incident persistence
- 0 breaking changes
- 0 database schema changes

**Impact:**
- Incidents now persisted to database
- Escalation engine functional
- Auto-closure engine functional
- Frontend functional
- API functional

**Next Steps:**
1. Deploy changes
2. Restart backend
3. Monitor logs
4. Verify incidents are created
5. Verify escalation/auto-closure work

**Questions?** See:
- `INCIDENT_PERSISTENCE_FIX.md` - Detailed fix
- `CODE_CHANGE_DETAILS.md` - Code changes
- `EXPECTED_LOGS_AFTER_FIX.md` - Expected logs
