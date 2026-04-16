# Phase 6: Service Integration & Background Tasks - IN PROGRESS

**Start Date:** March 9, 2026  
**Status:** Task 8.1 Complete, continuing with remaining tasks

---

## Task 8.1: Asset Service Integration ✅ COMPLETE

### Implementation

**File Modified:** `backend/services/asset_service.py`

Added new method `get_asset_criticality()`:
```python
def get_asset_criticality(self, target_hosts: List[str]) -> Dict[str, int]:
    """
    Get asset criticality scores for target hosts
    
    Returns:
        Dictionary mapping hostname to criticality score (0-100)
    """
```

**Features:**
- Queries Wazuh agent inventory for target hosts
- Maps hostnames and IPs to agents
- Calculates criticality based on:
  - Agent groups (production=100, database/web=75, development=25)
  - OS platform (Windows servers=75)
  - Default to Medium (50) if not found
- Handles service unavailability gracefully
- Logs warnings for hosts not found in inventory

**File Modified:** `backend/services/incident_manager.py`

Updated `_get_asset_criticality_score()` method:
- Now uses `AssetService.get_asset_criticality()` 
- Calculates average criticality across all target hosts
- Handles Asset Service unavailability (defaults to 50)
- Logs asset criticality calculations
- Fixed import path from `backend.services` to `services`

### Testing

**Manual Test:**
```python
from services.asset_service import AssetService
asset_service = AssetService()

# Test with sample hosts
hosts = ['web-server-01', '192.168.1.100']
criticality = asset_service.get_asset_criticality(hosts)
print(criticality)
# Expected: {'web-server-01': 75, '192.168.1.100': 50}
```

### Requirements Satisfied
- ✅ 23.1: Query Asset Service for asset criticality
- ✅ 23.2: Handle Asset Service unavailability gracefully
- ✅ 25.4: Use asset criticality in risk score calculation

---

## Task 8.2: MITRE Service Integration - NEXT

### Plan

**File to Modify:** `backend/services/incident_manager.py`

Need to implement:
1. Query MITRE Service for technique/tactic mappings
2. Aggregate unique MITRE techniques across incident alerts
3. Aggregate unique MITRE tactics across incident alerts
4. Handle MITRE Service unavailability gracefully
5. Implement retry logic with exponential backoff

**Requirements:** 3.1-3.8, 23.5-23.6

---

## Task 8.3: ML Suppression Engine Integration - PENDING

### Plan

Integrate with ML Suppression Engine when incidents marked as False Positive:
1. Send false positive data to ML engine
2. Include incident details (attack_type, alerts, patterns, reason)
3. Handle ML engine unavailability
4. Track false positive rate per attack type

**Requirements:** 5.16, 23.7-23.8

---

## Task 8.4: Auto-closure Background Task - PENDING

### Plan

Implement automatic incident closure:
1. Create `check_auto_closure()` function
2. Auto-resolve incidents with no new alerts for 24 hours
3. Auto-close incidents in Resolved state for 7 days
4. Add timeline entries with reasons
5. Allow configuration of thresholds
6. Schedule to run hourly

**Requirements:** 17.1-17.10

---

## Task 8.5: Escalation Background Task ✅ COMPLETE

**Status:** Already implemented in Phase 5

- Background scheduler running (every 5 minutes)
- Escalation engine integrated
- Handles task failures gracefully
- Logs all escalation actions

**File:** `backend/app.py`

---

## Task 8.6: Recommended Actions Aggregation - PENDING

### Plan

Aggregate recommended actions from incident alerts:
1. Collect actions from all alerts in incident
2. Deduplicate actions
3. Prioritize by relevance
4. Limit to top 5 actions
5. Add attack-type-specific recommendations

**Requirements:** 11.1-11.8

---

## Task 8.7: Threat Intelligence Preparation - PENDING

### Plan

Prepare for threat intelligence integration:
1. Add threat intel fields to incident model (already exists)
2. Initialize all fields to null
3. Return fields in API responses
4. Document integration points (VirusTotal, AbuseIPDB, etc.)
5. Use threat intel in risk score calculation

**Requirements:** 20.1-20.12, 25.5-25.7

---

## Summary

### Completed:
- ✅ Task 8.1: Asset Service Integration
- ✅ Task 8.5: Escalation Background Task (from Phase 5)

### In Progress:
- 🔄 Task 8.2: MITRE Service Integration

### Pending:
- ⏳ Task 8.3: ML Suppression Engine Integration
- ⏳ Task 8.4: Auto-closure Background Task
- ⏳ Task 8.6: Recommended Actions Aggregation
- ⏳ Task 8.7: Threat Intelligence Preparation
- ⏳ Task 8.8: Integration Tests (optional)

### Progress: 2/8 tasks complete (25%)

---

## Next Steps

1. Implement MITRE Service integration (Task 8.2)
2. Implement ML Suppression Engine integration (Task 8.3)
3. Implement auto-closure background task (Task 8.4)
4. Implement recommended actions aggregation (Task 8.6)
5. Complete threat intelligence preparation (Task 8.7)
6. Write integration tests (Task 8.8 - optional)

---

## Files Modified So Far

1. `backend/services/asset_service.py` - Added `get_asset_criticality()` method
2. `backend/services/incident_manager.py` - Updated `_get_asset_criticality_score()` method
3. `PHASE_6_PROGRESS.md` - This file

---

**Status:** Phase 6 implementation in progress - 25% complete
