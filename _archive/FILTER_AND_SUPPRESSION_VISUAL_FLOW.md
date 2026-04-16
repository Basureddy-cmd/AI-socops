# Alert Filter and Suppression - Visual Flow Diagrams

## 1. ALERT RETRIEVAL FLOW (After Fix)

```
┌─────────────────────────────────────────────────────────────────┐
│ User Request: /api/alerts?status=new&severity=High&page=1      │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ Backend: _get_wazuh_alerts()                                    │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ Step 1: Query Wazuh for high-level alerts (rule.level >= 7)    │
│ - Time range: last 24 hours                                     │
│ - Sort: newest first                                            │
│ - Pagination: page 1, 50 per page                              │
└─────────────────────────────────────────────────────────────────┘
                              ↓
                    ┌─────────────────┐
                    │ Wazuh Returns   │
                    │ 50 alerts       │
                    └─────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ Step 2: Batch fetch read status from database                  │
│ - Query: SELECT * FROM alert_read_status WHERE alert_id IN (...) │
│ - Result: Map of alert_id → read_status record                 │
└─────────────────────────────────────────────────────────────────┘
                              ↓
                    ┌─────────────────┐
                    │ Database Returns│
                    │ 30 read records │
                    │ 20 new alerts   │
                    └─────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ Step 3: For each alert, apply filters and suppression          │
│                                                                  │
│ For each of 50 alerts:                                          │
│   a) Check status filter (if specified)                         │
│   b) Check assigned_to filter (if specified)                    │
│   c) Check false positive suppression                           │
│   d) Add to results if passes all filters                       │
└─────────────────────────────────────────────────────────────────┘
                              ↓
                    ┌─────────────────┐
                    │ Processing      │
                    │ 50 alerts       │
                    │ ~5-10ms each    │
                    └─────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ Step 4: Return filtered results                                 │
│ - Alerts: 35 (15 filtered out)                                  │
│ - Pagination: page 1, 35 results                                │
│ - Total count: 1,200 (from Wazuh)                              │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ Frontend receives 35 alerts                                     │
│ - All match: status=new AND severity=High                       │
│ - Some marked as flagged_as_fp=true                             │
│ - Displays in UI                                                │
└─────────────────────────────────────────────────────────────────┘
```

---

## 2. FILTER DECISION TREE

```
                    ┌─────────────────────┐
                    │ Alert from Wazuh    │
                    └─────────────────────┘
                              ↓
                    ┌─────────────────────┐
                    │ Has read_status?    │
                    └─────────────────────┘
                         ↙         ↘
                       YES         NO
                        ↓           ↓
            ┌──────────────────┐  ┌──────────────────┐
            │ Alert is read    │  │ Alert is new     │
            │ (processed)      │  │ (unread)         │
            └──────────────────┘  └──────────────────┘
                    ↓                      ↓
        ┌───────────────────────┐  ┌──────────────────┐
        │ Map action to status: │  │ Status = 'new'   │
        │ - resolved            │  └──────────────────┘
        │ - ignored             │          ↓
        │ - false_positive      │  ┌──────────────────┐
        │ - investigating       │  │ Check filters:   │
        └───────────────────────┘  │ - status filter? │
                    ↓              │ - assigned_to?   │
        ┌───────────────────────┐  │ - severity?      │
        │ Check status filter   │  │ - search?        │
        │ (if specified)        │  └──────────────────┘
        └───────────────────────┘          ↓
                    ↓              ┌──────────────────┐
        ┌───────────────────────┐  │ All filters pass?│
        │ Status matches?       │  └──────────────────┘
        └───────────────────────┘       ↙      ↘
                 ↙      ↘            YES       NO
               YES      NO            ↓         ↓
                ↓        ↓      ┌──────────┐  SKIP
        ┌──────────┐  SKIP     │ Check    │  (don't
        │ Check    │           │ suppres- │   return)
        │ assigned_│           │ sion     │
        │ to filter│           └──────────┘
        └──────────┘                 ↓
                ↓          ┌──────────────────┐
        ┌──────────────┐   │ Suppression      │
        │ Assigned to  │   │ action?          │
        │ analyst?     │   └──────────────────┘
        └──────────────┘        ↙    ↓    ↘
             ↙      ↘      SUPPRESS FLAG  NONE
           YES      NO        ↓      ↓      ↓
            ↓        ↓      SKIP   MARK   RETURN
        ┌──────┐  SKIP   (don't  (flag=  (normal)
        │Check │        return)  true)
        │supp- │
        │ress- │
        │ ion  │
        └──────┘
            ↓
    ┌──────────────────┐
    │ Suppression      │
    │ action?          │
    └──────────────────┘
        ↙    ↓    ↘
    SUPPRESS FLAG  NONE
        ↓      ↓      ↓
      SKIP   MARK   RETURN
    (don't  (flag=  (normal)
     return) true)
```

---

## 3. FALSE POSITIVE SUPPRESSION FLOW

```
┌──────────────────────────────────────────────────────────────┐
│ New Alert Arrives from Wazuh                                 │
│ - Rule ID: 533                                               │
│ - Source IP: 192.168.1.5                                     │
│ - Destination IP: 10.0.0.50                                  │
│ - Agent: web-server-01                                       │
└──────────────────────────────────────────────────────────────┘
                              ↓
┌──────────────────────────────────────────────────────────────┐
│ Extract Pattern Attributes                                   │
│ - rule_id: 533                                               │
│ - rule_level: 7                                              │
│ - source_ip: 192.168.1.5                                     │
│ - destination_ip: 10.0.0.50                                  │
│ - agent_name: web-server-01                                  │
└──────────────────────────────────────────────────────────────┘
                              ↓
┌──────────────────────────────────────────────────────────────┐
│ Query Pattern Database                                       │
│ - Find patterns matching rule_id=533                         │
│ - Find patterns matching source_ip=192.168.1.5               │
│ - Find patterns matching destination_ip=10.0.0.50            │
│ - Find patterns matching agent_name=web-server-01            │
└──────────────────────────────────────────────────────────────┘
                              ↓
                    ┌─────────────────┐
                    │ Matching        │
                    │ Patterns Found? │
                    └─────────────────┘
                         ↙         ↘
                       YES         NO
                        ↓           ↓
        ┌──────────────────────┐  ┌──────────────────┐
        │ Calculate confidence │  │ No match found   │
        │ for each match       │  │ Action: NONE     │
        └──────────────────────┘  │ Return normally  │
                    ↓             └──────────────────┘
        ┌──────────────────────┐
        │ Select best match    │
        │ (highest confidence) │
        └──────────────────────┘
                    ↓
        ┌──────────────────────┐
        │ Best Match:          │
        │ - Pattern ID: P-533  │
        │ - Confidence: 85%    │
        │ - Confirmations: 5   │
        └──────────────────────┘
                    ↓
        ┌──────────────────────┐
        │ Determine Action     │
        │ Based on:            │
        │ - Confidence: 85%    │
        │ - Confirmations: 5   │
        └──────────────────────┘
                    ↓
        ┌──────────────────────────────────────┐
        │ Decision Logic:                      │
        │                                      │
        │ IF confidence >= 85%                 │
        │    AND confirmations >= 5            │
        │    THEN: SUPPRESS                    │
        │                                      │
        │ ELSE IF confidence >= 60%            │
        │    THEN: FLAG                        │
        │                                      │
        │ ELSE: NONE                           │
        └──────────────────────────────────────┘
                    ↓
        ┌──────────────────────┐
        │ Action: SUPPRESS     │
        │ Confidence: 85%      │
        │ Reason: High match   │
        └──────────────────────┘
                    ↓
        ┌──────────────────────┐
        │ Backend Decision:    │
        │ Skip this alert      │
        │ (don't return)       │
        └──────────────────────┘
                    ↓
        ┌──────────────────────┐
        │ Alert hidden from    │
        │ main queue           │
        │ (moved to suppressed) │
        └──────────────────────┘
```

---

## 4. STATUS FILTER LOGIC

```
┌─────────────────────────────────────────────────────────────┐
│ User Request: /api/alerts?status=assigned                   │
└─────────────────────────────────────────────────────────────┘
                              ↓
                    ┌─────────────────┐
                    │ For each alert: │
                    │ Has read_status?│
                    └─────────────────┘
                         ↙         ↘
                       YES         NO
                        ↓           ↓
        ┌──────────────────────┐  ┌──────────────────┐
        │ Get action field:    │  │ Alert is new     │
        │ - resolved           │  │ Status: 'new'    │
        │ - ignored            │  │ Doesn't match    │
        │ - false_positive     │  │ filter 'assigned'│
        │ - promoted_to_       │  │ SKIP             │
        │   incident           │  └──────────────────┘
        └──────────────────────┘
                    ↓
        ┌──────────────────────┐
        │ Map to status:       │
        │ - resolved → resolved│
        │ - ignored → ignored  │
        │ - false_positive →   │
        │   false_positive     │
        │ - promoted_to_       │
        │   incident →         │
        │   investigating      │
        │ - (default) →        │
        │   assigned           │
        └──────────────────────┘
                    ↓
        ┌──────────────────────┐
        │ Compare with filter: │
        │ status == 'assigned' │
        └──────────────────────┘
                    ↓
                 ↙     ↘
               YES      NO
                ↓        ↓
            INCLUDE    SKIP
            (return)   (don't
                       return)
```

---

## 5. ASSIGNED_TO FILTER LOGIC

```
┌─────────────────────────────────────────────────────────────┐
│ User Request: /api/alerts?assigned_to=john_doe              │
└─────────────────────────────────────────────────────────────┘
                              ↓
                    ┌─────────────────┐
                    │ For each alert: │
                    │ Has read_status?│
                    └─────────────────┘
                         ↙         ↘
                       YES         NO
                        ↓           ↓
        ┌──────────────────────┐  ┌──────────────────┐
        │ Get read_by field:   │  │ Alert is new     │
        │ (analyst name)       │  │ Not assigned     │
        │                      │  │ Doesn't match    │
        │ Example:             │  │ filter           │
        │ read_by='john_doe'   │  │ SKIP             │
        └──────────────────────┘  └──────────────────┘
                    ↓
        ┌──────────────────────┐
        │ Compare with filter: │
        │ read_by ==           │
        │ 'john_doe'           │
        └──────────────────────┘
                    ↓
                 ↙     ↘
               YES      NO
                ↓        ↓
            INCLUDE    SKIP
            (return)   (don't
                       return)
```

---

## 6. COMBINED FILTER EXAMPLE

```
Request: /api/alerts?status=new&severity=High&assigned_to=john_doe

For each alert:

Step 1: Check status filter
        ├─ Has read_status? NO
        ├─ Status = 'new'
        ├─ Filter = 'new'
        └─ PASS ✓

Step 2: Check severity filter
        ├─ Rule level = 10
        ├─ Severity = 'High' (7-11)
        ├─ Filter = 'High'
        └─ PASS ✓

Step 3: Check assigned_to filter
        ├─ Has read_status? NO
        ├─ Alert is new (not assigned)
        ├─ Filter = 'john_doe'
        └─ FAIL ✗ (SKIP)

Result: Alert skipped (doesn't match all filters)

---

Request: /api/alerts?status=assigned&severity=High&assigned_to=john_doe

For each alert:

Step 1: Check status filter
        ├─ Has read_status? YES
        ├─ Action = 'resolved'
        ├─ Status = 'resolved'
        ├─ Filter = 'assigned'
        └─ FAIL ✗ (SKIP)

Result: Alert skipped (status doesn't match)

---

Request: /api/alerts?status=assigned&severity=High&assigned_to=john_doe

For each alert:

Step 1: Check status filter
        ├─ Has read_status? YES
        ├─ Action = 'promoted_to_incident'
        ├─ Status = 'investigating'
        ├─ Filter = 'assigned'
        └─ FAIL ✗ (SKIP)

Result: Alert skipped (status doesn't match)

---

Request: /api/alerts?status=assigned&severity=High&assigned_to=john_doe

For each alert:

Step 1: Check status filter
        ├─ Has read_status? YES
        ├─ Action = (default)
        ├─ Status = 'assigned'
        ├─ Filter = 'assigned'
        └─ PASS ✓

Step 2: Check severity filter
        ├─ Rule level = 10
        ├─ Severity = 'High' (7-11)
        ├─ Filter = 'High'
        └─ PASS ✓

Step 3: Check assigned_to filter
        ├─ Has read_status? YES
        ├─ read_by = 'john_doe'
        ├─ Filter = 'john_doe'
        └─ PASS ✓

Step 4: Check suppression
        ├─ No matching patterns
        ├─ Action = NONE
        └─ PASS ✓

Result: Alert INCLUDED (matches all filters)
```

---

## 7. PERFORMANCE FLOW

```
Request arrives
    ↓
┌─────────────────────────────────────────┐
│ Time: 0ms                               │
│ Parse parameters                        │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ Time: 1ms                               │
│ Query Wazuh (50 alerts)                 │
│ Duration: 100-150ms                     │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ Time: 101-151ms                         │
│ Batch fetch read status (50 alerts)     │
│ Duration: 5-10ms                        │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ Time: 106-161ms                         │
│ Process each alert (50 × 5-10ms)        │
│ - Apply filters                         │
│ - Check suppression                     │
│ Duration: 250-500ms                     │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ Time: 356-661ms                         │
│ Build response                          │
│ Duration: 5-10ms                        │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ Time: 361-671ms                         │
│ Return to frontend                      │
│ Total: ~400-700ms (typical)             │
└─────────────────────────────────────────┘

Breakdown:
- Wazuh query: 100-150ms (40%)
- Database query: 5-10ms (2%)
- Processing: 250-500ms (50%)
- Other: 5-10ms (2%)
- Total: 360-670ms (typical)
```

---

## 8. SUPPRESSION TIMELINE

```
Day 1, Hour 0:
  User marks 100 root check alerts as false positive
  ├─ Patterns learned: 100
  ├─ Confidence: 50% (1 confirmation each)
  ├─ Action: FLAG
  └─ Result: Alerts shown in low-priority queue

Day 1, Hour 1:
  50 new root check alerts arrive
  ├─ Patterns match
  ├─ Confidence: 60% (2 confirmations)
  ├─ Action: FLAG
  └─ Result: Still shown but marked as flagged

Day 1, Hour 2:
  50 more root check alerts arrive
  ├─ Patterns match
  ├─ Confidence: 70% (3 confirmations)
  ├─ Action: FLAG
  └─ Result: Still shown but marked as flagged

Day 1, Hour 4:
  50 more root check alerts arrive
  ├─ Patterns match
  ├─ Confidence: 78% (4 confirmations)
  ├─ Action: FLAG
  └─ Result: Still shown but marked as flagged

Day 1, Hour 5:
  50 more root check alerts arrive
  ├─ Patterns match
  ├─ Confidence: 85% (5 confirmations)
  ├─ Confirmations >= 5: YES
  ├─ Action: SUPPRESS ← THRESHOLD REACHED!
  └─ Result: Hidden from main queue

Day 1, Hour 8:
  50 more root check alerts arrive
  ├─ Patterns match
  ├─ Confidence: 90% (8 confirmations)
  ├─ Action: SUPPRESS
  └─ Result: Hidden from main queue

Result:
  ├─ Before: 50+ alerts/hour = 400+ alerts/day
  ├─ After: 0 alerts/hour = 0 alerts/day
  ├─ Reduction: 100%
  ├─ Time saved: 200+ minutes/day
  └─ Analyst can focus on real threats
```

---

These diagrams show:
1. Complete alert retrieval flow with all filters
2. Decision tree for filter logic
3. False positive suppression flow
4. Status filter logic
5. Assigned_to filter logic
6. Combined filter example
7. Performance breakdown
8. Suppression timeline
