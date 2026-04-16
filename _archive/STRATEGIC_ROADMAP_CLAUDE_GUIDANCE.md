# Strategic Roadmap - Following Claude's Guidance

## Key Insight
Your SOC platform's value is NOT in duplicating Wazuh's capabilities. It's in solving the problem Wazuh can't: **"What do I do with 22,795 low-severity alerts per day?"**

---

## What Wazuh Already Does Well (Don't Rebuild)
- ✅ Severity bucketing (Critical/High/Medium/Low)
- ✅ MITRE ATT&CK mapping
- ✅ Compliance frameworks (PCI DSS, GDPR, HIPAA, NIST 800-53)
- ✅ File integrity monitoring
- ✅ Malware detection
- ✅ Vulnerability detection

**Action**: Consume these results, don't rebuild them.

---

## Where Your Platform Adds Real Value

### 1. NOISE ANALYSIS & ML SUPPRESSION (HIGHEST PRIORITY)
**Why**: With 22k+ low-severity alerts daily, this is the only way to make triage workable.

**What it does**:
- Learns that "rule X fires 500 times/day on asset Y and never leads to incidents"
- Suppresses those patterns intelligently
- Reduces alert fatigue by 80%+

**Status**: Already built, needs tuning
**Action**: Focus on making this work perfectly before anything else

---

### 2. FORENSIC SCORING ENGINE (HIGH PRIORITY)
**Why**: Wazuh scores rules in isolation. Your engine adds context.

**Example**:
- Wazuh: "Medium alert - failed login"
- Your engine: "Medium alert on CRITICAL asset + unpatched CVE + anomalous 2am login = 90/100 risk"

**Status**: Already built, needs refinement
**Action**: Ensure it's scoring alerts correctly

---

### 3. CORRELATION ENGINE (HIGH PRIORITY)
**Why**: Wazuh's basic correlation misses multi-step attacks.

**What it does**:
- Port scan → Failed logins → Successful login → Lateral movement = Single incident narrative
- Groups related alerts into campaigns
- Tracks fingerprints across time

**Status**: Already built
**Action**: Verify it's correlating correctly

---

## What NOT to Prioritize

### ❌ MITRE ATT&CK Module
**Why**: Wazuh already does this natively and well.

**Unless your module adds**:
- Cross-incident technique clustering
- Campaign tracking over time
- Threat actor profiling

**Recommendation**: Deep-link to Wazuh's MITRE view instead. Spend effort on suppression/correlation.

---

### ❌ Compliance Modules (PCI DSS, GDPR, HIPAA, NIST 800-53)
**Why**: Wazuh already maps rules to these frameworks.

**What to do instead**:
- Pull Wazuh's compliance mapping via API
- Enrich with your own evidence collection
- Track gaps and remediation
- Don't rebuild the mapping from scratch

---

### ❌ Vulnerability Detection
**Why**: Wazuh already does this.

**What to do instead**:
- Query Wazuh's vulnerability data
- Correlate with your forensic scores
- Track remediation timeline

---

## Data Source Strategy

### Current Setup (Good)
```
Wazuh Elasticsearch Index (wazuh-alerts-*)
    ↓
Your Application Queries It
    ↓
Alert Triage (with noise suppression)
```

### Improvement (Better)
```
Wazuh Elasticsearch Index (wazuh-alerts-*)
    ├─ Direct query for bulk ingestion (faster, already parsed)
    └─ Webhook for real-time triggers (ossec.conf forwarding)
    ↓
Your Application
    ├─ Noise Analysis (learns patterns)
    ├─ ML Suppression (suppresses intelligently)
    ├─ Forensic Scoring (adds context)
    ├─ Correlation Engine (groups related alerts)
    └─ False Positive Training (learns from analyst markings)
    ↓
Alert Triage (clean, actionable queue)
```

**Action**: Query `wazuh-alerts-*` directly via Elasticsearch API for historical analysis. Keep ossec.conf forwarding for real-time webhooks.

---

## Immediate Priority Order

### Phase 1: Make Triage Workable (This Week)
1. **Noise Analysis**: Tune to suppress known noise patterns
2. **ML Suppression**: Ensure it's learning from analyst actions
3. **False Positive Training**: Verify it's working when analysts mark FP

**Goal**: Reduce 22k daily alerts to ~500 actionable alerts

### Phase 2: Add Intelligence (Next Week)
1. **Forensic Scoring**: Ensure context-aware scoring
2. **Correlation Engine**: Verify multi-step attack detection
3. **Alert Triage**: Show scored, correlated, suppressed alerts

**Goal**: Analysts see high-risk incidents first

### Phase 3: Compliance & Reporting (Later)
1. **Compliance Module**: Pull Wazuh mappings, add evidence tracking
2. **Gap Analysis**: Track remediation
3. **Reporting**: Show compliance posture over time

**Goal**: Compliance dashboard with evidence

### Phase 4: Don't Build (Unless Needed)
- ❌ MITRE ATT&CK module (use Wazuh's)
- ❌ Vulnerability detection (use Wazuh's)
- ❌ Malware detection (use Wazuh's)
- ❌ File integrity (use Wazuh's)

---

## Current Status

✅ **Alert Triage**: Working with Wazuh-segregated alerts
✅ **Noise Analysis**: Built, needs tuning
✅ **ML Suppression**: Built, needs tuning
✅ **Forensic Scoring**: Built, needs refinement
✅ **Correlation Engine**: Built, needs verification
✅ **False Positive Training**: Built, needs verification

---

## What This Means for Your Architecture

```
Your SOC Platform = Wazuh's Intelligence Layer

Wazuh provides:
- Raw alerts
- Severity bucketing
- MITRE mapping
- Compliance mapping
- Vulnerability data

Your platform adds:
- Noise suppression (80% reduction)
- Forensic scoring (context-aware risk)
- Correlation (multi-step attacks)
- Analyst workflow (triage, incident creation)
- False positive training (continuous learning)
```

---

## Success Metrics

**Phase 1 Success**: 
- 22,795 daily alerts → 500 actionable alerts
- Analyst can review all in 2 hours

**Phase 2 Success**:
- Forensic scores correlate with analyst decisions
- Correlation engine catches 80%+ of multi-step attacks

**Phase 3 Success**:
- Compliance dashboard shows real-time posture
- Gap tracking shows remediation progress

---

## Summary

**Don't try to be Wazuh 2.0.** Be the layer that makes Wazuh's output actionable.

Focus on:
1. Noise suppression (makes triage possible)
2. Forensic scoring (adds intelligence)
3. Correlation (finds real attacks)
4. Analyst workflow (incident creation, tracking)

Everything else should either consume Wazuh's data or deep-link to Wazuh's UI.
