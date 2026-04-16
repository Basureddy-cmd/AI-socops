# Architecture Correction Plan

## The Problem
We've been doing custom analysis and recreating Wazuh's functionality in multiple pages. This violates the principle: **Just fetch and show Wazuh data for dashboard pages**.

## The Principle
- **Dashboard Pages** (Dashboard, Security Posture, Vulnerabilities, Assets, Compliance, Gap Analysis): Just fetch Wazuh data via API and show it
- **Alert Triage Page**: Add intelligence (noise suppression, ML, forensic scoring, correlation)
- **Other Pages** (Threat Detection, Forensic Scores, MITRE, Noise Analysis, ML Suppression): Process forwarded logs for AI/ML

## Pages That Need Correction

### 1. Dashboard API (`backend/routes/dashboard_api.py`)
**Current Issue**: Doing custom campaign detection, attack analysis
**Fix**: Just fetch Wazuh data and aggregate it
- Remove: `_detect_attack_campaigns()`, `_generate_campaign_description()`, `_get_attack_sources()`, `_get_targeted_hosts()`
- Keep: Basic aggregation (total alerts, critical count, severity distribution)

### 2. Security Posture API (`backend/routes/security_posture_api.py`)
**Current Issue**: Calculating custom risk scores, generating recommendations
**Fix**: Just fetch Wazuh security posture data
- Remove: `_calculate_overall_risk()`, `_generate_recommendations_enhanced()`, `_generate_recommendations()`
- Keep: Just show Wazuh's security posture score

### 3. Compliance API (`backend/routes/compliance_api.py`)
**Current Issue**: Analyzing compliance with hardcoded requirements
**Fix**: Just fetch Wazuh's compliance mappings
- Remove: `ComplianceMapper` analysis
- Keep: Just fetch and show Wazuh's compliance data

### 4. Gap Analysis API (`backend/routes/gap_analyzer.py`)
**Current Issue**: Custom gap analysis logic
**Fix**: Just fetch Wazuh's gap analysis
- Remove: Custom gap detection logic
- Keep: Just show Wazuh's gaps

### 5. Vulnerability API (`backend/routes/vulnerability_api.py`)
**Current Issue**: Custom vulnerability analysis
**Fix**: Just fetch Wazuh's vulnerability data
- Keep: Basic filtering (Critical/High details, Medium/Low counts)
- Remove: Custom statistics calculations

## What Should Happen

```
Wazuh API
  ├─ Dashboard Overview → Fetch and show
  ├─ Security Posture → Fetch and show
  ├─ Compliance Mappings → Fetch and show
  ├─ Gap Analysis → Fetch and show
  ├─ Vulnerabilities → Fetch and show
  ├─ Assets → Fetch and show
  └─ MITRE Mappings → Fetch and show

Alert Triage (Different)
  ├─ Fetch Wazuh alerts
  ├─ Apply analyst markings
  ├─ Show with status (new, false_positive, resolved, etc.)
  └─ NO custom analysis here either - just show Wazuh alerts + markings

Forwarded Logs (AI/ML)
  ├─ Noise Analysis → Process logs
  ├─ ML Suppression → Process logs
  ├─ Forensic Scoring → Process logs
  ├─ Correlation Engine → Process logs
  └─ Threat Detection → Process logs
```

## Implementation Steps

1. **Dashboard API**: Simplify to just aggregate Wazuh data
2. **Security Posture API**: Simplify to just fetch Wazuh data
3. **Compliance API**: Simplify to just fetch Wazuh compliance mappings
4. **Gap Analysis API**: Simplify to just fetch Wazuh gaps
5. **Vulnerability API**: Keep simple filtering, remove custom analysis
6. **Alert Triage**: Keep as-is (already correct - just shows Wazuh alerts + analyst markings)

## Expected Result

All dashboard pages will be simple pass-throughs to Wazuh API, showing Wazuh's native data without custom analysis or recreation.

Only Alert Triage will have custom logic (analyst markings).
Only AI/ML pages will process forwarded logs.
