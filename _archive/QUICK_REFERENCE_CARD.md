# Quick Reference Card - Data Flow at a Glance

## Current System Status
```
Backend:     ✅ Running (http://localhost:5000)
Frontend:    ✅ Ready (http://localhost:3000)
Alerts:      ✅ 1,596 available
Incidents:   ✅ 0 (none created)
Filters:     ✅ All working
Data:        ✅ Consistent across pages
```

---

## The 12 Pages and Their Data

| Page | Endpoint | Shows | Expected Count |
|------|----------|-------|-----------------|
| Dashboard | `/api/dashboard/overview` | Aggregated stats | 1,596 total, 3 critical |
| Alerts | `/api/alerts/stats` + `/api/alerts/` | Alert list + stats | 1,596 new, 0 assigned |
| Incidents | `/api/incidents/` | Escalated incidents | 0 (none created) |
| Security Posture | `/api/security-posture/overview` | Security score | 65/100 |
| Vulnerabilities | `/api/vulnerabilities/` | Known vulnerabilities | 50 total |
| Assets | `/api/assets/` | Monitored hosts | 1 (Fidelis-internal-helpdesk) |
| Compliance | `/api/compliance/overview` | Compliance status | PCI-DSS: 70%, HIPAA: 60% |
| Gap Analysis | `/api/gap-analysis/overview` | Security gaps | (varies) |
| Forensic Scores | `/api/forensic/scores` | Alert forensic scores | (varies) |
| MITRE ATT&CK | `/api/mitre/overview` | Tactics & techniques | Credential Access: 450 |
| ML Suppression | `/api/ml-suppression/overview` | Suppression stats | (varies) |
| Noise Analysis | `/api/noise-analysis/overview` | Noise metrics | (varies) |

---

## Quick Test Commands

```bash
# Test Backend
curl http://localhost:5000/api/alerts/stats

# Test Dashboard
curl http://localhost:5000/api/dashboard/overview

# Test Alert List
curl "http://localhost:5000/api/alerts/?page=1&page_size=5"

# Test Severity Filter
curl "http://localhost:5000/api/alerts/?severity=Critical"

# Test Status Filter
curl "http://localhost:5000/api/alerts/?status=new"

# Test Pagination
curl "http://localhost:5000/api/alerts/?page=2&page_size=5"

# Test Search
curl "http://localhost:5000/api/alerts/?search=PAM"

# Test Incidents
curl "http://localhost:5000/api/incidents/?page=1&page_size=5"

# Run Verification
python verify_data_consistency.py
```

---

## Data Consistency Checklist

- [ ] Backend running: `curl http://localhost:5000/api/alerts/stats`
- [ ] Dashboard data: `curl http://localhost:5000/api/dashboard/overview`
- [ ] Alert list: `curl "http://localhost:5000/api/alerts/?page=1&page_size=5"`
- [ ] Severity filter: `curl "http://localhost:5000/api/alerts/?severity=Critical"`
- [ ] Status filter: `curl "http://localhost:5000/api/alerts/?status=new"`
- [ ] Pagination: `curl "http://localhost:5000/api/alerts/?page=2&page_size=5"`
- [ ] Data consistency: `python verify_data_consistency.py`
- [ ] Frontend loads: http://localhost:3000
- [ ] Dashboard shows correct numbers
- [ ] Alerts page shows correct stats
- [ ] Filters work correctly
- [ ] Pagination works correctly

---

## Expected Values

### Alert Stats
```
new_count: 1,596
assigned_count: 0
critical_count: 3
total_count: 1,596
```

### Dashboard
```
total_alerts: 1,596
critical_alerts: 3
severity_distribution:
  Critical: 3
  High: 1,593
  Medium: 0
  Low: 0
active_incidents: 0
```

### Alert List (First Alert)
```
alert_id: WAZUH-5551-8Aml-pwB
status: new
severity: High
rule_name: PAM: Multiple failed logins in a small period of time
target_host: Fidelis-internal-helpdesk
source_ip: 144.31.220.38
timestamp: 2026-03-17T12:44:02.698+0530
```

### Severity Filter (Critical)
```
Returns: 3 alerts
All with severity: Critical
```

### Status Filter (New)
```
Returns: 1,596 alerts
All with status: new
```

### Pagination (Page 2)
```
Returns: Different 50 alerts than page 1
Page: 2
Total Pages: 32
```

---

## Troubleshooting Quick Guide

| Problem | Solution |
|---------|----------|
| Connection Refused | Restart backend: `python backend/app.py` |
| Wrong Numbers | Run verification: `python verify_data_consistency.py` |
| Filters Don't Work | Test endpoint: `curl "http://localhost:5000/api/alerts/?severity=Critical"` |
| Data Inconsistent | Clear cache (Ctrl+Shift+Delete) and refresh |
| Pagination Broken | Restart backend: `python backend/app.py` |
| No Data on Page | Check backend logs and browser console (F12) |
| Slow Loading | Check backend performance: `python performance_diagnostic.py` |

---

## File Locations

### Backend Files
- Alert API: `backend/routes/alert_api.py`
- Dashboard API: `backend/routes/dashboard_api.py`
- Incident API: `backend/routes/incident_api.py`
- Main App: `backend/app.py`

### Frontend Files
- Dashboard: `frontend/src/pages/Dashboard.jsx`
- Alerts: `frontend/src/pages/Alerts.jsx`
- Incidents: `frontend/src/pages/Incidents.jsx`
- Other pages: `frontend/src/pages/*.jsx`

### Documentation
- Data Flow: `DATA_FLOW_VERIFICATION_GUIDE.md`
- Current Status: `CURRENT_DATA_STATUS.md`
- Page Displays: `EXPECTED_PAGE_DISPLAYS.md`
- Troubleshooting: `TROUBLESHOOTING_DATA_ISSUES.md`
- Complete Guide: `DATA_FLOW_COMPLETE_GUIDE.md`

---

## Key Concepts

### Alert Status
- **new**: Alert just arrived, not reviewed yet
- **assigned**: Alert assigned to an analyst
- **investigating**: Analyst is investigating
- **resolved**: Alert resolved
- **false_positive**: Marked as false positive

### Alert Severity
- **Critical**: Highest priority (3 alerts)
- **High**: High priority (1,593 alerts)
- **Medium**: Medium priority (0 alerts)
- **Low**: Low priority (0 alerts)

### Data Flow
```
Wazuh → Processing Pipeline → Database → API → Frontend
```

### Consistency Rules
1. Alert stats must match alert list
2. Dashboard must match alert stats
3. Incidents must match dashboard
4. Assets must match alerts
5. MITRE must match alerts

---

## Common Tasks

### Create a Test Incident
1. Go to Alerts page
2. Click on first alert
3. Click "Create Incident"
4. Go to Incidents page
5. Verify incident appears

### Test Severity Filter
1. Go to Alerts page
2. Click [Severity ▼]
3. Select "Critical"
4. Should show only 3 alerts

### Test Status Filter
1. Go to Alerts page
2. Click [Status ▼]
3. Select "new"
4. Should show all 1,596 alerts

### Test Search
1. Go to Alerts page
2. Type "PAM" in search box
3. Should show ~150 alerts

### Test Pagination
1. Go to Alerts page
2. Click "Page 2"
3. Should show different 50 alerts

### Verify Data Consistency
1. Run: `python verify_data_consistency.py`
2. Should show: All endpoints consistent
3. If not: Check backend logs

---

## Performance Metrics

| Operation | Expected Time |
|-----------|----------------|
| Load Dashboard | < 1 second |
| Load Alerts Page | < 1 second |
| Filter Alerts | < 500ms |
| Search Alerts | < 500ms |
| Paginate Alerts | < 500ms |
| Create Incident | < 1 second |
| Load Incidents | < 1 second |

---

## Backend Endpoints Summary

```
GET /api/alerts/stats
  Returns: Alert statistics (new, assigned, critical, total)

GET /api/alerts/?page=X&page_size=50&filters...
  Returns: Paginated alert list with optional filters

GET /api/dashboard/overview
  Returns: Dashboard aggregated data

GET /api/incidents/?page=X&page_size=50&filters...
  Returns: Paginated incident list

GET /api/vulnerabilities/?page=X&page_size=50&filters...
  Returns: Paginated vulnerability list

GET /api/assets/?page=X&page_size=50&filters...
  Returns: Paginated asset list

GET /api/security-posture/overview
  Returns: Security posture data

GET /api/compliance/overview
  Returns: Compliance data

GET /api/gap-analysis/overview
  Returns: Gap analysis data

GET /api/forensic/scores?page=X&page_size=50
  Returns: Forensic scores

GET /api/mitre/overview
  Returns: MITRE tactics and techniques

GET /api/ml-suppression/overview
  Returns: ML suppression statistics

GET /api/noise-analysis/overview
  Returns: Noise analysis data
```

---

## Summary

**Everything is working correctly:**
- ✅ Backend running and responding
- ✅ 1,596 alerts available
- ✅ All filters working
- ✅ All data consistent
- ✅ All pages ready to display data

**To verify:**
1. Check backend: `curl http://localhost:5000/api/alerts/stats`
2. Open frontend: http://localhost:3000
3. Check Dashboard shows 1,596 total, 3 critical
4. Check Alerts page shows same numbers
5. Test filters and pagination

**If something is wrong:**
1. Restart backend: `python backend/app.py`
2. Clear browser cache: Ctrl+Shift+Delete
3. Run verification: `python verify_data_consistency.py`
4. Check logs and browser console
