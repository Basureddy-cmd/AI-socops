# Troubleshooting Data Issues

## Quick Diagnosis

### Problem 1: Frontend Shows "Connection Refused"
**Error**: `Failed to load resource: net::ERR_CONNECTION_REFUSED`

**Cause**: Backend is not running

**Solution**:
```bash
# Check if backend is running
curl http://localhost:5000/api/alerts/stats

# If not running, start it
python backend/app.py

# Wait 3-5 seconds for it to start
# Then refresh the frontend
```

**Verification**:
- Backend should respond with JSON data
- Frontend should load without errors
- All pages should display data

---

### Problem 2: Dashboard Shows Wrong Numbers
**Symptom**: Dashboard shows different numbers than Alerts page

**Cause**: Dashboard and Alerts endpoints are querying different data sources

**Solution**:
1. Check Dashboard endpoint:
```bash
curl http://localhost:5000/api/dashboard/overview
```

2. Check Alert Stats endpoint:
```bash
curl http://localhost:5000/api/alerts/stats
```

3. Compare the numbers:
   - Dashboard `total_alerts` should equal Alert Stats `total_count`
   - Dashboard `critical_alerts` should equal Alert Stats `critical_count`

4. If they don't match:
   - Check backend logs for errors
   - Restart backend: `python backend/app.py`
   - Clear browser cache and refresh

---

### Problem 3: Alerts Page Shows No Data
**Symptom**: Alert list is empty or shows "No alerts found"

**Cause**: Either no alerts in Wazuh, or endpoint is not returning data

**Solution**:
1. Check if alerts exist:
```bash
curl "http://localhost:5000/api/alerts/?page=1&page_size=5"
```

2. If response is empty:
   - Check if Wazuh has alerts
   - Check if alerts are being ingested
   - Check backend logs for errors

3. If response has data but frontend shows nothing:
   - Check browser console for JavaScript errors
   - Check if frontend is calling the right endpoint
   - Clear browser cache and refresh

---

### Problem 4: Filters Don't Work
**Symptom**: Selecting a filter doesn't change the alert list

**Cause**: Filter parameters not being applied correctly

**Solution**:
1. Test filter directly:
```bash
# Test severity filter
curl "http://localhost:5000/api/alerts/?severity=Critical"

# Test status filter
curl "http://localhost:5000/api/alerts/?status=new"

# Test assigned_to filter
curl "http://localhost:5000/api/alerts/?assigned_to=analyst1"
```

2. If endpoint returns filtered data:
   - Frontend is not sending filter parameters
   - Check browser Network tab to see what's being sent
   - Check frontend code in `Alerts.jsx`

3. If endpoint returns all data:
   - Backend filter logic is broken
   - Check `backend/routes/alert_api.py` function `_get_wazuh_alerts()`
   - Restart backend

---

### Problem 5: Data Inconsistent Across Pages
**Symptom**: Same data shows different values on different pages

**Cause**: Pages are querying different endpoints or caching old data

**Solution**:
1. Run verification script:
```bash
python verify_data_consistency.py
```

2. Check each endpoint manually:
```bash
# Dashboard
curl http://localhost:5000/api/dashboard/overview

# Alert Stats
curl http://localhost:5000/api/alerts/stats

# Alert List
curl "http://localhost:5000/api/alerts/?page=1&page_size=5"

# Incidents
curl "http://localhost:5000/api/incidents/?page=1&page_size=5"
```

3. Compare the numbers:
   - All should show same total_alerts
   - All should show same critical_count
   - All should show same active_incidents

4. If inconsistent:
   - Clear browser cache
   - Restart backend
   - Check backend logs for errors

---

### Problem 6: Pagination Not Working
**Symptom**: Page 2 shows same alerts as Page 1

**Cause**: Pagination offset not being calculated correctly

**Solution**:
1. Test pagination directly:
```bash
# Page 1
curl "http://localhost:5000/api/alerts/?page=1&page_size=5"

# Page 2
curl "http://localhost:5000/api/alerts/?page=2&page_size=5"

# Page 3
curl "http://localhost:5000/api/alerts/?page=3&page_size=5"
```

2. Verify each page returns different alerts
3. If all pages return same alerts:
   - Check backend pagination logic
   - Restart backend

---

### Problem 7: Search Not Working
**Symptom**: Searching for a rule name doesn't filter alerts

**Cause**: Search parameter not being applied

**Solution**:
1. Test search directly:
```bash
curl "http://localhost:5000/api/alerts/?search=PAM"
```

2. Should return only alerts with "PAM" in rule name
3. If not working:
   - Check backend search logic
   - Restart backend

---

## Data Validation Checklist

### ✓ Backend Running
```bash
curl http://localhost:5000/api/alerts/stats
# Should return: {"new_count": 1596, "assigned_count": 0, ...}
```

### ✓ Dashboard Data
```bash
curl http://localhost:5000/api/dashboard/overview
# Should return: {"total_alerts": 1596, "critical_alerts": 3, ...}
```

### ✓ Alert List
```bash
curl "http://localhost:5000/api/alerts/?page=1&page_size=5"
# Should return: 5 alerts with status, severity, rule_name, etc.
```

### ✓ Severity Filter
```bash
curl "http://localhost:5000/api/alerts/?severity=Critical"
# Should return: Only 3 alerts with severity="Critical"
```

### ✓ Status Filter
```bash
curl "http://localhost:5000/api/alerts/?status=new"
# Should return: Only alerts with status="new"
```

### ✓ Pagination
```bash
curl "http://localhost:5000/api/alerts/?page=2&page_size=5"
# Should return: Different 5 alerts than page 1
```

### ✓ Data Consistency
```bash
python verify_data_consistency.py
# Should show: All endpoints returning consistent data
```

---

## Common Issues and Fixes

### Issue: "No module named 'backend'"
**Cause**: Import paths are wrong

**Fix**: Change imports from:
```python
from backend.database.models import Alert
```
To:
```python
from database.models import Alert
```

**Files to check**:
- `backend/routes/alert_api.py`
- `backend/routes/dashboard_api.py`
- `backend/routes/incident_api.py`

---

### Issue: Alert Stats Shows 0 for Everything
**Cause**: Status filter logic is inverted

**Fix**: Check `backend/routes/alert_api.py` function `get_alert_stats()`
- Should query Wazuh for total and critical
- Should query database for assigned
- Should calculate new = total - assigned

---

### Issue: Dashboard Shows Empty Data
**Cause**: Dashboard endpoint not querying data correctly

**Fix**: Check `backend/routes/dashboard_api.py` function `get_dashboard_overview()`
- Should query Wazuh for total_alerts and critical_alerts
- Should query Wazuh for severity_distribution
- Should query Wazuh for top_rules and top_hosts
- Should query database for active_incidents

---

### Issue: Filters Return All Alerts
**Cause**: Filter logic not being applied

**Fix**: Check `backend/routes/alert_api.py` function `_get_wazuh_alerts()`
- Should check if filter parameter is provided
- Should apply filter to Wazuh query
- Should return only filtered alerts

---

## Performance Issues

### Issue: Dashboard Takes Too Long to Load
**Cause**: Too many queries or large result sets

**Solution**:
1. Check backend logs for slow queries
2. Optimize Wazuh queries (add time range, limit results)
3. Add caching for frequently accessed data
4. Check database indexes

---

### Issue: Alert List Takes Too Long to Load
**Cause**: Querying too many alerts at once

**Solution**:
1. Reduce page_size (default 50 is good)
2. Add time range filter (default 24h is good)
3. Check if Wazuh is responding slowly
4. Check database performance

---

## Debugging Steps

### Step 1: Check Backend Logs
```bash
# Look for errors in backend output
# Should see: "INFO - GET /api/alerts/stats"
# Should NOT see: "ERROR" or "Exception"
```

### Step 2: Check Browser Console
```javascript
// Open browser DevTools (F12)
// Go to Console tab
// Look for JavaScript errors
// Should see: No errors
```

### Step 3: Check Network Tab
```
// Open browser DevTools (F12)
// Go to Network tab
// Refresh page
// Check each request:
// - Status should be 200 (not 404, 500, etc.)
// - Response should be valid JSON
// - Response time should be < 1 second
```

### Step 4: Test Endpoints Directly
```bash
# Test each endpoint
curl http://localhost:5000/api/alerts/stats
curl http://localhost:5000/api/dashboard/overview
curl "http://localhost:5000/api/alerts/?page=1&page_size=5"
curl "http://localhost:5000/api/incidents/?page=1&page_size=5"

# All should return valid JSON with status: "success"
```

### Step 5: Check Data Consistency
```bash
python verify_data_consistency.py

# Should show:
# ✓ Alert stats match alert list
# ✓ Dashboard matches alert stats
# ✓ All endpoints returning data
# ✓ No inconsistencies found
```

---

## When to Restart Backend

Restart backend if:
- Frontend shows "Connection Refused"
- Endpoints return errors
- Data is inconsistent
- Changes to backend code don't take effect
- Backend logs show errors

```bash
# Stop backend (Ctrl+C in terminal)
# Start backend
python backend/app.py

# Wait 3-5 seconds for it to start
# Refresh frontend
```

---

## When to Clear Browser Cache

Clear cache if:
- Frontend shows old data
- Filters don't work
- Pages don't update
- JavaScript errors appear

```
Chrome: Ctrl+Shift+Delete
Firefox: Ctrl+Shift+Delete
Safari: Cmd+Shift+Delete
```

---

## Summary

**If data looks wrong:**
1. Check if backend is running: `curl http://localhost:5000/api/alerts/stats`
2. Check if endpoints return data: Test each endpoint
3. Check if data is consistent: `python verify_data_consistency.py`
4. Check browser console for errors: F12 → Console
5. Clear browser cache and refresh
6. Restart backend if needed: `python backend/app.py`

**If still not working:**
1. Check backend logs for errors
2. Check browser Network tab for failed requests
3. Run verification script: `python verify_data_consistency.py`
4. Check if Wazuh has alerts
5. Check if database is connected
