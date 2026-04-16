# False Positive Training - System Flow (SOC-Safe Architecture)

## Complete System Flow (Production-Grade)

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    ALERT INGESTION & PROCESSING                         │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │  New Alert from Wazuh         │
                    │  Rule: 533 (Port Scan)        │
                    │  Source: 192.168.1.20         │
                    │  Destination: 192.168.1.50    │
                    │  Port: 443                    │
                    │  Protocol: TCP                │
                    │  Severity: High               │
                    └───────────────────────────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
                    ▼                               ▼
        ┌─────────────────────────┐    ┌──────────────────────────┐
        │ Check False Positive    │    │ Add to Main Alert Queue  │
        │ Patterns Database       │    │ (if no match)            │
        └─────────────────────────┘    └──────────────────────────┘
                    │
        ┌───────────┴───────────┐
        │                       │
        ▼                       ▼
    MATCH FOUND            NO MATCH
        │                       │
        ▼                       ▼
    ┌─────────────────┐   ┌──────────────────┐
    │ Check           │   │ Show Alert       │
    │ Confidence      │   │ in Main Queue    │
    │ Level           │   │ (High Priority)  │
    └─────────────────┘   └──────────────────┘
        │
    ┌───┼───┬───────────┐
    │   │   │           │
    ▼   ▼   ▼           ▼
  60% 75% 90%      >90%
  FLAG SUPPRESS RATE-LIMIT
    │   │           │
    ▼   ▼           ▼
  MARK  MOVE TO    MOVE TO
  AS FP LOW-PRIO   LOW-PRIO
  SHOW  QUEUE      QUEUE
  MAIN  (REVIEW    (REVIEW
  QUEUE IF NEEDED) IF NEEDED)


┌─────────────────────────────────────────────────────────────────────────┐
│                    ALERT QUEUE STRUCTURE (SAFE MODEL)                   │
└─────────────────────────────────────────────────────────────────────────┘

Main Alert Queue (High Priority)
├─ Real threats (unknown patterns)
├─ Flagged false positives (analyst can quickly dismiss)
└─ Critical severity alerts (never suppressed)

Low-Priority Queue (Suppressed Alerts)
├─ High-confidence false positives (75-90% confidence)
├─ Rate-limited alerts (>90% confidence)
└─ Analyst can review if needed

Archived Queue (Historical)
├─ Confirmed false positives
└─ For pattern analysis and tuning


┌─────────────────────────────────────────────────────────────────────────┐
│                    PATTERN LEARNING (DETAILED)                          │
└─────────────────────────────────────────────────────────────────────────┘

Analyst marks alert as false positive
        ↓
System extracts pattern features:
├─ Rule ID: 533
├─ Source IP: 192.168.1.20 (exact match)
├─ Destination IP: 192.168.1.50 (exact match)
├─ Destination Port: 443
├─ Protocol: TCP
├─ Frequency: <10 events/minute
├─ Time window: Any
├─ Asset role: Internal test server
└─ Reason: "Internal vulnerability scanner"
        ↓
Check if similar pattern exists
├─ If YES: Update existing pattern (increase confidence)
└─ If NO: Create new pattern (start at 50% confidence)
        ↓
Pattern stored in database:
├─ Pattern ID: FP-533-192168-443
├─ Confidence: 50% (first marking)
├─ Confirmations: 1
├─ TTL: 30 days (auto-expire if not confirmed)
├─ Status: ACTIVE
└─ Last seen: 2026-03-13


┌─────────────────────────────────────────────────────────────────────────┐
│                    NEXT SIMILAR ALERT ARRIVES                           │
└─────────────────────────────────────────────────────────────────────────┘

New Alert from Wazuh:
├─ Rule: 533 (Port Scan)
├─ Source: 192.168.1.20
├─ Destination: 192.168.1.50
├─ Port: 443
└─ Protocol: TCP
        ↓
Check Patterns Database:
├─ Found: FP-533-192168-443
├─ Confidence: 75% (after 2 confirmations)
├─ Confirmations: 2
└─ Match score: 95% (exact match on all attributes)
        ↓
Decision Logic:
├─ Confidence 75% + Match 95% = Action: SUPPRESS
├─ Alert moved to low-priority queue
├─ NOT shown in main alert list
├─ Analyst can review in "Suppressed Alerts" section
└─ Time saved: 30 seconds (triage time)
        ↓
Pattern Updated:
├─ Last seen: 2026-03-13 (updated)
├─ Suppression count: +1
└─ Confidence: Remains 75% (no new confirmation)
```

## Confidence Growth Model (Realistic)

```
Marking 1: 50% confidence → FLAG (show in main queue, mark as FP)
Marking 2: 60% confidence → FLAG (show in main queue, mark as FP)
Marking 3: 70% confidence → SUPPRESS (move to low-priority queue)
Marking 4: 75% confidence → SUPPRESS (move to low-priority queue)
Marking 5: 80% confidence → SUPPRESS (move to low-priority queue)
Marking 6: 85% confidence → SUPPRESS (move to low-priority queue)
Marking 7: 88% confidence → SUPPRESS (move to low-priority queue)
Marking 8: 90% confidence → RATE-LIMIT (move to low-priority queue)
Marking 9: 92% confidence → RATE-LIMIT (move to low-priority queue)
Marking 10+: 95%+ confidence → RATE-LIMIT (move to low-priority queue)

Formula: confidence = (confirmations / total_events) × 100

Example:
- 12 confirmations / 16 total events = 75% confidence
- 20 confirmations / 22 total events = 91% confidence
```

## Suppression Thresholds (Safe Model)

```
Confidence Level    Action              Visibility
─────────────────────────────────────────────────────
<60%               Normal alert        Main queue
60-75%             FLAG                Main queue (marked)
75-90%             SUPPRESS            Low-priority queue
>90%               RATE-LIMIT          Low-priority queue

Key Safety Features:
✓ Alerts never completely hidden
✓ Analysts can always review suppressed alerts
✓ Critical severity alerts never suppressed
✓ Pattern TTL prevents stale rules
✓ Analyst feedback loop for corrections
```

## Pattern Attributes (Detailed)

```
Pattern Definition (More Specific = Safer):

Rule ID: 533 (Port Scan)
Source IP: 192.168.1.20 (exact match, not subnet)
Destination IP: 192.168.1.50 (exact match)
Destination Port: 443 (exact match)
Protocol: TCP (exact match)
Frequency: <10 events/minute (rate limiting)
Time Window: Any (or specific hours if needed)
Asset Role: Internal test server
Severity: High (never suppress Critical)
Status: Active
TTL: 30 days (auto-expire)
Confirmations: 2
Confidence: 75%

Why this is safer:
- Specific source IP (not broad subnet)
- Specific destination (not any destination)
- Specific port (not all ports)
- Frequency check (prevents suppressing attacks)
- TTL prevents stale patterns
- Analyst can override anytime
```

## Pattern Expiration (Important)

```
Pattern Created: 2026-03-01
TTL: 30 days
Expiration Date: 2026-03-31

Why expiration is important:
- Environments change
- Vulnerability scanners get removed
- Internal systems get updated
- Old patterns become irrelevant

Example:
- Pattern: Internal scanner on 192.168.1.20
- Scanner removed on 2026-03-15
- Pattern expires on 2026-03-31
- After expiration: Alerts from that IP are no longer suppressed
- Prevents suppressing real attacks from that IP later
```

## Safety Overrides

```
Critical Severity Alerts:
├─ NEVER suppressed (even if 99% confidence)
├─ Always shown in main queue
└─ Reason: Too risky to hide critical alerts

Severity >= Critical:
├─ Bypass all suppression rules
├─ Always visible to analyst
└─ Ensures real attacks aren't missed

Example:
- Rule 533 (Port Scan) normally suppressed at 75% confidence
- But if severity is Critical: Always shown
- Prevents missing real attacks
```

## Your Current Patterns (Detailed)

```
Pattern 1: Rule 533 (Port Scan)
├─ Source: 192.168.1.0/24 (subnet)
├─ Destination: Any
├─ Confidence: 75%
├─ Confirmations: 12
├─ Suppressions: 85
├─ TTL: 30 days
├─ Status: ACTIVE
└─ Action: SUPPRESS (move to low-priority queue)

Pattern 2: Rule 510 (SYN Flood)
├─ Source: 192.168.1.100
├─ Destination: 192.168.1.50
├─ Confidence: 68%
├─ Confirmations: 8
├─ Suppressions: 62
├─ TTL: 30 days
├─ Status: ACTIVE
└─ Action: FLAG (show in main queue, mark as FP)

... (4 more patterns)

Total Alerts Suppressed: 380 out of 1,100 (34.5%)
Analyst Time Saved: ~3.2 hours per day
Alert Fatigue Reduction: 34.5%
```

## Analyst Review Workflow

```
Analyst's Daily Workflow:

8:00 AM - Start shift
├─ Check Main Alert Queue (720 alerts)
│  ├─ Real threats (unknown patterns)
│  ├─ Flagged false positives (analyst can quickly dismiss)
│  └─ Critical severity alerts
│
├─ Investigate high-priority alerts
│  ├─ Average triage time: 30 seconds
│  ├─ Average analysis time: 1-2 minutes
│  └─ Deep investigation: 5-15 minutes
│
├─ Optional: Review Low-Priority Queue
│  ├─ Suppressed alerts (if needed)
│  ├─ Can override suppression if needed
│  └─ Provides additional context
│
└─ End shift (focused, productive)

Result:
- 34.5% fewer alerts to triage
- 3.2 hours saved per day
- Better focus on real threats
- Reduced alert fatigue
```

## Key Differences from Unsafe Model

```
UNSAFE MODEL (Don't use):
├─ Alerts completely hidden
├─ Analyst never sees them
├─ Risk: Real attacks missed
└─ Problem: No override mechanism

SAFE MODEL (This one):
├─ Alerts moved to low-priority queue
├─ Analyst can review if needed
├─ Risk: Minimal (alerts still visible)
└─ Solution: Analyst has full control
```

## Integration with Performance Optimization

```
Performance Optimization (77% faster):
- Faster database queries
- Caching for quick responses
- Batch processing

False Positive Training (34.5% fewer alerts):
- Fewer alerts to process
- Less database load
- Faster pagination

Combined Effect:
- 77% faster queries
- 34.5% fewer alerts
- = Significantly better user experience
- = Analyst productivity +30-40%
```

## Monitoring & Tuning

```
Weekly Review:
├─ Check suppression stats
├─ Review low-priority queue
├─ Verify no real threats suppressed
└─ Adjust confidence thresholds if needed

Monthly Review:
├─ Analyze pattern effectiveness
├─ Remove expired patterns
├─ Identify new false positive sources
└─ Update pattern attributes

Quarterly Review:
├─ Assess overall alert reduction
├─ Measure analyst productivity
├─ Plan pattern improvements
└─ Adjust TTL and thresholds
```
