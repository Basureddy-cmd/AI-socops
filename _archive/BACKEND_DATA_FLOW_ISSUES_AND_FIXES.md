# Backend Data Flow Issues and Fixes

## SUMMARY OF FINDINGS

### What's Working ✓
- Backend is running
- Alert API endpoints work
- Database has 1,596 alerts
- Routes are registered in app.py

### What's Broken ❌
1. Dashboard endpoint returns incomplete data
2. Alert filtering logic has bugs
3. Alert stats show inconsistent data
4. Multiple pages show 404 errors

---

## ISSUE 1: Dashboard Returns Incomplete Data

**File**: `backend/routes/dashboard_api.py`
**Function**: `get_dashboard_overview()`
**Problem**: Response is incomplete - missing required fields

**Current Response**:
```json
{
  "status": "success",
  "data": {
    "total_alerts": 0,
    "unprocessed_alerts": 0,
    ...
  }
}
```

**Expected Response**:
```json
{
  "status": "success",
  "data": {
    "total_alerts": 1596,
    "critical_alerts": 3,
    "active_incidents": 5,
    "alert_timeline": [...],
    "severity_distribution": {...},
    "top_affected_hosts": [...],
    "top_alert_rules": [...]
  }
}
```

**Root Cause**: 
- `unified_alert_service.get_alert_metrics()` returns 0 for all metrics
- Service not properly connected to Wazuh data

**Fix**: 
- Check UnifiedAlertService implementation
- Verify it's querying Wazuh correctly
- Ensure metrics are calculated properly

---

## ISSUE 2: Alert Filtering Logic Has Bugs

**File**: `backend/routes/alert_api.py`
**Function**: `_get_wazuh_alerts()`
**Problem**: Status and severity filters not working correctly

**Current Behavior**:
- All returned alerts have severity="High"
- All returned alerts have status="new"
- Stats show 0 new alerts but list shows 50 new alerts
- Critical alerts (3) not appearing in list

**Root Cause**:
The new filter logic we added has a bug:

```python
# PROBLEM: This filters OUT new alerts when no status filter specified
if read_status:
    # ... handle read alerts ...
else:
    # Alert is unread (new)
    if filters.get('status') and filters['status'] != 'new':
        # Skip if filtering for non-new status
        continue
```

When no status filter is specified, it should return ALL alerts, not just new ones.

**Fix Needed**:
```python
# CORRECT: Only filter if status filter is specified
if filters.get('status'):
    # Apply status filter
    if alert_status != filters['status']:
        continue
# Otherwise, include all alerts (no filtering)
```

---

## ISSUE 3: Alert Stats Show Inconsistent Data

**Endpoint**: `/api/alerts/stats`
**Data**:
- Total Alerts: 1,596
- New Alerts: 0
- Assigned: 0
- Critical: 3

**Problem**:
- Stats say 0 new alerts
- But alert list shows 50 new alerts
- Inconsistency between stats and list

**Root Cause**:
The stats endpoint queries database for read_status records, but most alerts don't have read_status records yet (they're new).

**Fix Needed**:
- Stats should count alerts WITHOUT read_status records as "new"
- Currently only counting alerts WITH read_status records

---

## ISSUE 4: Multiple Pages Show 404

**Endpoints Returning 404**:
- `/api/incidents` - Should work (route registered)
- `/api/security-posture/overview` - Should work (route registered)
- `/api/vulnerabilities` - Should work (route registered)
- `/api/assets` - Should work (route registered)
- `/api/alerts/suppression-stats` - Should work (route registered)

**Root Cause**:
- Routes ARE registered in app.py
- But endpoints may not be implemented correctly
- Or endpoints have different URL paths than expected

**Fix Needed**:
- Check each route file for correct endpoint paths
- Verify endpoints are implemented
- Test each endpoint individually

---

## PRIORITY FIXES

### Priority 1: Fix Alert Filtering (CRITICAL)
**Impact**: Affects all alert filtering on Alerts page
**Effort**: Low (1 function fix)
**File**: `backend/routes/alert_api.py`

### Priority 2: Fix Alert Stats (HIGH)
**Impact**: Affects metrics cards on Alerts page
**Effort**: Low (1 function fix)
**File**: `backend/routes/alert_api.py`

### Priority 3: Fix Dashboard Data (HIGH)
**Impact**: Dashboard shows no data
**Effort**: Medium (debug UnifiedAlertService)
**File**: `backend/routes/dashboard_api.py` or `backend/services/unified_alert_service.py`

### Priority 4: Verify Other Endpoints (MEDIUM)
**Impact**: Other pages may not work
**Effort**: Medium (test each endpoint)
**Files**: Multiple route files

---

## RECOMMENDED ACTION PLAN

1. **Immediately**: Fix alert filtering logic in `_get_wazuh_alerts()`
2. **Immediately**: Fix alert stats calculation
3. **Next**: Debug dashboard data aggregation
4. **Next**: Test all other endpoints
5. **Finally**: Verify data consistency across all pages

---

## TESTING AFTER FIXES

```bash
# Test alert filtering
curl "http://localhost:5000/api/alerts?page=1&page_size=50"
# Should return mix of severities and statuses

# Test alert stats
curl "http://localhost:5000/api/alerts/stats"
# Should show correct counts

# Test dashboard
curl "http://localhost:5000/api/dashboard/overview"
# Should return complete data

# Test other endpoints
curl "http://localhost:5000/api/incidents?page=1&page_size=50"
curl "http://localhost:5000/api/security-posture/overview"
curl "http://localhost:5000/api/vulnerabilities?page=1&page_size=50"
curl "http://localhost:5000/api/assets?page=1&page_size=50"
```

---

## NEXT STEPS

1. Review the alert filtering logic we added
2. Identify and fix the bugs
3. Test each endpoint
4. Verify data consistency
5. Document findings
