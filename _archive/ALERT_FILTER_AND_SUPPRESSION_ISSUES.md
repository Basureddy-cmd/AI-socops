# Alert Filter and False Positive Suppression Issues - Root Cause Analysis

## CRITICAL ISSUES IDENTIFIED

### Issue 1: Filters Not Working Properly
**Location**: `backend/routes/alert_api.py` - `_get_wazuh_alerts()` function (Line 901)

**Problem**:
The filter implementation has a critical bug in the status filter logic:

```python
# WRONG - This is checking rule.level instead of alert status
if filters.get('status'):
    status_mapping = {
        'new': 'open',
        'assigned': 'in_progress', 
        'investigating': 'in_progress',
        'resolved': 'closed'
    }
    wazuh_status = status_mapping.get(filters['status'], filters['status'])
    must_conditions.append({
        "term": {"rule.level": {"value": wazuh_status}}  # ❌ WRONG FIELD!
    })
```

**Why it fails**:
- `rule.level` is a numeric field (0-15), not a status field
- Trying to match "open", "in_progress", "closed" against numeric values always fails
- Status filter is silently ignored, no alerts are filtered

**Impact**:
- Status filter (new, assigned, investigating, resolved) doesn't work
- Severity filter works (maps to rule.level correctly)
- Search filter works (multi_match on description/IP)
- Assigned_to filter is not implemented at all

---

### Issue 2: False Positive Suppression Not Integrated
**Location**: `backend/routes/alert_api.py` - `_get_wazuh_alerts()` function

**Problem**:
The false positive engine is imported but NEVER CALLED during alert retrieval:

```python
# Line 21: Engine is imported
from services.false_positive_engine import false_positive_engine, SuppressionAction

# But in _get_wazuh_alerts() - NO SUPPRESSION CHECK!
# Alerts are returned without checking if they should be suppressed
```

**Why it fails**:
- Alerts are fetched from Wazuh
- Read status is checked (to filter out processed alerts)
- But false positive patterns are NEVER checked
- Even if an alert matches a learned false positive pattern, it's still returned

**Impact**:
- False positive training is happening (patterns are learned)
- But suppression is NOT happening (patterns are not applied)
- Users see the same false positive alerts repeatedly
- Training data is collected but not used

---

### Issue 3: Assigned_to Filter Missing
**Location**: `backend/routes/alert_api.py` - `_get_wazuh_alerts()` function

**Problem**:
The `assigned_to` filter is accepted but never applied to the query:

```python
# Frontend sends: filters['assigned_to'] = 'analyst_name'
# But there's no code to filter by this field
# The field doesn't exist in Wazuh data anyway
```

**Why it fails**:
- Assigned_to is stored in our database (AlertReadStatus table)
- But the Wazuh query doesn't know about it
- Need to fetch assignments from database and filter results

---

## SOLUTION ARCHITECTURE

### Fix 1: Correct Status Filter Logic
Replace the broken status filter with proper database lookup:

```python
# Status is stored in our database, not in Wazuh
# Need to query AlertReadStatus table for status information
```

### Fix 2: Integrate False Positive Suppression
Add suppression check after fetching alerts:

```python
# For each alert:
# 1. Check if it matches a false positive pattern
# 2. If confidence >= SUPPRESS_CONFIDENCE: skip it (don't return)
# 3. If confidence >= FLAG_CONFIDENCE: mark as flagged
# 4. Otherwise: return normally
```

### Fix 3: Implement Assigned_to Filter
Query database for assignments and filter results:

```python
# Get all assignments from database
# Filter alerts to only those assigned to the specified analyst
```

---

## IMPLEMENTATION PLAN

### Step 1: Fix Status Filter
- Remove the broken `rule.level` mapping
- Query AlertReadStatus table for actual status
- Filter results based on database status

### Step 2: Add False Positive Suppression
- After fetching alerts from Wazuh
- For each alert, call `false_positive_engine.check_false_positive(alert)`
- Filter out alerts with `SuppressionAction.SUPPRESS`
- Mark alerts with `SuppressionAction.FLAG` as flagged

### Step 3: Implement Assigned_to Filter
- Query AlertReadStatus for assignments
- Filter alerts to only those assigned to specified analyst

### Step 4: Test Each Filter
- Status filter: Test new, assigned, investigating, resolved
- Severity filter: Test Critical, High, Medium, Low
- Assigned_to filter: Test filtering by analyst name
- Search filter: Test searching by description/IP
- False positive suppression: Test that learned patterns suppress alerts

---

## EXPECTED RESULTS AFTER FIX

### Filters Working
- Status filter: ✅ Filters by alert status
- Severity filter: ✅ Already working (maps to rule.level)
- Assigned_to filter: ✅ Filters by assigned analyst
- Search filter: ✅ Already working (multi_match)

### False Positive Suppression Working
- Learned patterns: ✅ Applied to new alerts
- Suppressed alerts: ✅ Hidden from main list
- Flagged alerts: ✅ Marked as likely false positive
- Training effectiveness: ✅ Reduces noise by 25-40%

---

## FILES TO MODIFY

1. `backend/routes/alert_api.py` - Fix `_get_wazuh_alerts()` function
2. `backend/database/models.py` - Ensure AlertReadStatus has status field
3. `frontend/src/pages/Alerts.jsx` - Verify filters are sent correctly (should be OK)

---

## VERIFICATION STEPS

After implementing fixes:

1. Test status filter with each status value
2. Test severity filter with each severity level
3. Test assigned_to filter with analyst names
4. Mark 10 alerts as false positive
5. Verify those alerts are suppressed in next fetch
6. Verify suppression stats show correct counts
7. Test pagination with filters applied
8. Test bulk operations with filters applied
