# Phase 5: Escalation Engine & Playbooks - COMPLETE ✅

**Implementation Date:** March 9, 2026  
**Status:** All tasks complete (6.1-6.6), optional property tests (6.7) skipped for MVP  
**Requirements Satisfied:** 18.1-18.13, 19.1-19.15, 9.11-9.12, 9.15-9.18

---

## Overview

Phase 5 implements automatic incident escalation and guided response playbooks for the SOC Intelligence Platform. The system now automatically escalates critical incidents based on configurable rules and provides structured playbooks for common attack scenarios.

---

## Completed Tasks

### ✅ Task 6.1: Escalation Engine
**File:** `backend/services/escalation_engine.py`

Implemented automatic escalation engine with:
- **Background task** that runs every 5 minutes (integrated in `backend/app.py`)
- **Three default escalation rules:**
  - Critical priority unassigned for 15 minutes → Email + Slack
  - Critical severity in New state for 30 minutes → Email + Slack + Webhook
  - High priority unassigned for 60 minutes → Email
- **Duplicate prevention:** No escalations within 30-minute window
- **Escalation tracking:** Updates `escalation_count` and `last_escalated_at` fields
- **Timeline integration:** All escalations recorded in incident timeline

**Key Features:**
```python
# Automatic escalation check (runs every 5 minutes)
escalation_engine.check_escalations()

# Configurable escalation rules
EscalationRule(
    rule_id='critical_unassigned',
    name='Critical Priority Unassigned',
    conditions={'priority': 'Critical', 'assigned_to': None, 'unassigned_duration_minutes': 15},
    notification_channels=['email', 'slack']
)
```

### ✅ Task 6.2: Multi-channel Notifications
**File:** `backend/services/escalation_engine.py`

Implemented three notification channels:

1. **Email Notifications**
   - SMTP configuration support
   - Structured email format with incident details
   - Configurable recipient list
   - Currently logs notifications (SMTP implementation ready)

2. **Slack Notifications**
   - Webhook integration
   - Rich message blocks format
   - Includes incident ID, severity, priority, risk score, status
   - Color-coded by severity

3. **Generic Webhook Notifications**
   - JSON payload with full incident details
   - Configurable webhook URL
   - Supports integration with external systems (PagerDuty, ServiceNow, etc.)

**Configuration:**
```python
# Email configuration
escalation_engine.configure_email({
    'smtp_server': 'smtp.example.com',
    'smtp_port': 587,
    'from_address': 'soc-alerts@example.com',
    'to_addresses': ['soc-team@example.com']
})

# Slack configuration
escalation_engine.configure_slack('https://hooks.slack.com/services/YOUR/WEBHOOK/URL')

# Generic webhook configuration
escalation_engine.configure_webhook('https://your-webhook-endpoint.com/escalations')
```

### ✅ Task 6.3: Manual Escalation Endpoint
**File:** `backend/routes/incident_api.py`

Implemented manual escalation API:
- **Endpoint:** `POST /api/incidents/<incident_id>/escalate`
- **Features:**
  - Custom escalation reason
  - Configurable notification channels
  - Updates escalation count and timestamp
  - Timeline entry creation
  - Actor tracking

**Example Request:**
```json
POST /api/incidents/INC-2026-000001/escalate
{
  "reason": "Requires immediate attention from security team lead",
  "actor": "analyst_john",
  "notification_channels": ["email", "slack"]
}
```

### ✅ Task 6.4: Built-in Playbooks
**File:** `backend/services/playbook_engine.py`

Created three comprehensive playbooks:

#### 1. SSH Brute Force Response (30 minutes)
- **Attack Type:** `ssh_brute_force`
- **Steps:**
  1. Verify Attack Pattern (manual)
  2. Check for Successful Login (manual)
  3. Block Source IP (automated - `block_ip_address`)
  4. Notify System Administrator (automated - `send_admin_notification`)
  5. Review SSH Configuration (manual)

#### 2. Web Application Attack Response (45 minutes)
- **Attack Type:** `web_attack`
- **Steps:**
  1. Analyze Attack Vectors (manual)
  2. Check for Exploitation (manual)
  3. Block Attacking IP (automated - `block_ip_address`)
  4. Update WAF Rules (manual)
  5. Schedule Vulnerability Scan (automated - `schedule_vulnerability_scan`)

#### 3. Malware Detection Response (60 minutes)
- **Attack Type:** `malware_detection`
- **Steps:**
  1. Isolate Affected Host (automated - `isolate_host`)
  2. Collect Forensic Data (manual)
  3. Run Antivirus Scan (automated - `run_antivirus_scan`)
  4. Identify Malware Type (manual)
  5. Remediate and Clean (manual)
  6. Restore to Network (manual)

**Playbook Structure:**
```python
PlaybookStep(
    step_number=1,
    title='Step Title',
    description='Detailed step description',
    action_type='manual|automated|conditional',
    automation_function='function_name',  # For automated steps
    expected_outcome='Expected result'
)
```

### ✅ Task 6.5: Playbook Execution Engine
**File:** `backend/services/playbook_engine.py`

Implemented playbook execution system:
- **Playbook recommendation** based on incident attack type
- **Execution tracking** with unique execution IDs
- **Step completion tracking** with notes and timestamps
- **Timeline integration** for all playbook events
- **Progress monitoring** through incident timeline

**API Endpoints:**
- `GET /api/incidents/<incident_id>/playbooks` - Get recommended playbooks
- `POST /api/incidents/<incident_id>/playbooks/execute` - Execute playbook
- `GET /api/incidents/playbooks` - List all available playbooks

**Example Usage:**
```python
# Get recommended playbooks
playbooks = playbook_engine.get_recommended_playbooks('INC-2026-000001')

# Execute playbook
result = playbook_engine.execute_playbook(
    incident_id='INC-2026-000001',
    playbook_id='pb_ssh_brute_force',
    actor='analyst_john'
)

# Update step status
playbook_engine.update_step_status(
    incident_id='INC-2026-000001',
    execution_id='exec_INC-2026-000001_pb_ssh_brute_force_1234567890',
    step_number=1,
    completed=True,
    actor='analyst_john',
    notes='Attack pattern confirmed - 150 failed login attempts'
)
```

### ✅ Task 6.6: Custom Playbook Support
**File:** `backend/services/playbook_engine.py`

Implemented custom playbook creation:
- **API endpoint:** `POST /api/incidents/playbooks`
- **Validation** of playbook structure
- **Support for automation functions**
- **Flexible step configuration**
- **Tag support** for categorization

**Example Custom Playbook:**
```json
POST /api/incidents/playbooks
{
  "name": "Ransomware Response",
  "attack_type": "ransomware",
  "description": "Emergency response procedure for ransomware incidents",
  "estimated_time_minutes": 90,
  "steps": [
    {
      "title": "Isolate All Affected Systems",
      "description": "Immediately disconnect all affected systems from network",
      "action_type": "automated",
      "automation_function": "isolate_multiple_hosts",
      "expected_outcome": "All affected systems isolated"
    },
    {
      "title": "Notify Executive Team",
      "description": "Alert CISO and executive team of ransomware incident",
      "action_type": "automated",
      "automation_function": "send_executive_notification",
      "expected_outcome": "Executive team notified"
    }
  ],
  "tags": ["ransomware", "critical", "executive"]
}
```

---

## Background Task Integration

### Automatic Escalation Scheduler
**File:** `backend/app.py`

Integrated APScheduler for background tasks:
- **Scheduler:** BackgroundScheduler (thread-based)
- **Frequency:** Every 5 minutes
- **Task:** `escalation_engine.check_escalations()`
- **Lifecycle:** Starts with Flask app, shuts down gracefully on exit
- **Logging:** All escalation checks logged with results

**Implementation:**
```python
from apscheduler.schedulers.background import BackgroundScheduler

scheduler = BackgroundScheduler()
scheduler.add_job(
    func=run_escalation_check,
    trigger='interval',
    minutes=5,
    id='escalation_check',
    name='Automatic Incident Escalation Check'
)
scheduler.start()
```

---

## Database Schema

### Incident Escalations Table
Already created in Phase 2 migration:
```sql
CREATE TABLE incident_escalations (
    escalation_id SERIAL PRIMARY KEY,
    incident_id VARCHAR(50) REFERENCES incidents(incident_id),
    escalated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    escalation_reason TEXT,
    notified_users TEXT
);
```

### Incident Playbooks Table
Already created in Phase 2 migration:
```sql
CREATE TABLE incident_playbooks (
    playbook_id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    attack_type VARCHAR(100),
    description TEXT,
    steps JSONB,
    estimated_time_minutes INTEGER
);
```

---

## API Endpoints Summary

### Escalation Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/incidents/<incident_id>/escalate` | Manually escalate incident |

### Playbook Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/incidents/<incident_id>/playbooks` | Get recommended playbooks |
| POST | `/api/incidents/<incident_id>/playbooks/execute` | Execute playbook |
| GET | `/api/incidents/playbooks` | List all playbooks |
| POST | `/api/incidents/playbooks` | Create custom playbook |

---

## Configuration Guide

### 1. Email Notifications
Configure SMTP settings in `escalation_engine`:
```python
from backend.services.escalation_engine import escalation_engine

escalation_engine.configure_email({
    'smtp_server': 'smtp.gmail.com',
    'smtp_port': 587,
    'from_address': 'soc-alerts@yourcompany.com',
    'to_addresses': ['soc-team@yourcompany.com', 'security-lead@yourcompany.com']
})
```

### 2. Slack Notifications
Create Slack webhook and configure:
1. Go to Slack App settings → Incoming Webhooks
2. Create webhook for your channel
3. Configure in escalation engine:
```python
escalation_engine.configure_slack('https://hooks.slack.com/services/T00000000/B00000000/XXXXXXXXXXXX')
```

### 3. Generic Webhook
Configure webhook URL for external integrations:
```python
escalation_engine.configure_webhook('https://your-pagerduty-endpoint.com/incidents')
```

### 4. Custom Escalation Rules
Add custom escalation rules:
```python
from backend.services.escalation_engine import EscalationRule

custom_rule = EscalationRule(
    rule_id='high_risk_score',
    name='High Risk Score Escalation',
    description='Escalate incidents with risk score >= 90',
    conditions={'risk_score_min': 90},
    notification_channels=['email', 'slack', 'webhook']
)

escalation_engine.add_escalation_rule(custom_rule)
```

---

## Testing Recommendations

### Manual Testing
1. **Escalation Engine:**
   ```bash
   # Create unassigned Critical incident
   # Wait 15 minutes
   # Verify escalation triggered
   # Check email/Slack notifications
   ```

2. **Playbook Execution:**
   ```bash
   # Create SSH brute force incident
   # Get recommended playbooks
   # Execute playbook
   # Complete steps
   # Verify timeline entries
   ```

3. **Custom Playbooks:**
   ```bash
   # Create custom playbook via API
   # Verify playbook appears in recommendations
   # Execute custom playbook
   ```

### Integration Testing
```python
# Test escalation check
from backend.services.escalation_engine import escalation_engine
result = escalation_engine.check_escalations()
assert result['success'] == True

# Test playbook recommendation
from backend.services.playbook_engine import playbook_engine
playbooks = playbook_engine.get_recommended_playbooks('INC-2026-000001')
assert len(playbooks) > 0
```

---

## Known Limitations & Future Enhancements

### Current Limitations
1. **Automation Functions:** Playbook automation functions (`block_ip_address`, `isolate_host`, etc.) are placeholders
2. **Email Sending:** SMTP implementation logs notifications but doesn't send actual emails (requires SMTP configuration)
3. **Escalation Rules:** Stored in memory, not persisted to database
4. **Playbook State:** Playbook execution state not persisted (only timeline entries)

### Future Enhancements (Phase 6+)
1. **Implement Automation Functions:**
   - Integrate with firewall APIs for IP blocking
   - Integrate with EDR for host isolation
   - Integrate with vulnerability scanners
   - Integrate with notification systems

2. **Persistent Escalation Rules:**
   - Store rules in database
   - UI for rule management
   - Rule versioning and audit trail

3. **Advanced Playbook Features:**
   - Conditional steps based on incident data
   - Parallel step execution
   - Playbook templates and inheritance
   - Playbook effectiveness metrics

4. **Enhanced Notifications:**
   - SMS notifications via Twilio
   - Microsoft Teams integration
   - PagerDuty native integration
   - Notification preferences per analyst

---

## Dependencies Added

### Python Packages
```txt
APScheduler==3.10.4  # Background task scheduling
```

Install with:
```bash
pip install -r backend/requirements.txt
```

---

## Files Modified/Created

### Created Files
- `backend/services/escalation_engine.py` (350+ lines)
- `backend/services/playbook_engine.py` (450+ lines)
- `PHASE_5_ESCALATION_PLAYBOOKS_COMPLETE.md` (this file)

### Modified Files
- `backend/routes/incident_api.py` (added escalation and playbook endpoints)
- `backend/app.py` (integrated background scheduler)
- `backend/requirements.txt` (added APScheduler)

---

## Next Steps: Phase 6

Phase 6 will focus on service integration and background tasks:

### Task 8.1: Asset Service Integration
- Query Asset Service for asset criticality in risk score calculation
- Handle service unavailability gracefully
- Cache asset criticality data

### Task 8.2: MITRE Service Integration
- Query MITRE Service for technique/tactic mappings
- Aggregate MITRE data across incident alerts
- Implement retry logic with exponential backoff

### Task 8.3: ML Suppression Engine Integration
- Send false positive data to ML Suppression Engine
- Track false positive rate per attack type
- Handle service unavailability

### Task 8.4: Auto-closure Background Task
- Auto-resolve incidents with no new alerts for 24 hours
- Auto-close incidents in Resolved state for 7 days
- Configurable thresholds

### Task 8.5: Escalation Background Task
✅ **Already Complete** - Integrated in Phase 5

### Task 8.6: Recommended Actions Aggregation
- Aggregate recommended actions from alerts
- Deduplicate and prioritize actions
- Add attack-type-specific recommendations

### Task 8.7: Threat Intelligence Preparation
- Add threat intel fields to incident model
- Document integration points for VirusTotal, AbuseIPDB, etc.
- Use threat intel in risk score calculation

---

## Success Metrics

Phase 5 implementation achieves:
- ✅ Automatic escalation of critical incidents within 15 minutes
- ✅ Multi-channel notification support (email, Slack, webhook)
- ✅ Structured response playbooks for 3 common attack types
- ✅ Custom playbook creation capability
- ✅ Complete playbook execution tracking
- ✅ Background task scheduler for automatic escalation checks
- ✅ Full API coverage for escalation and playbook management

---

## Conclusion

Phase 5 is complete with all core functionality implemented. The SOC Intelligence Platform now has:
- Automatic incident escalation based on configurable rules
- Multi-channel notifications for critical incidents
- Guided response playbooks for common attack scenarios
- Custom playbook creation for organization-specific procedures
- Background task scheduler for automatic escalation checks

The system is ready to proceed to Phase 6 for service integration and additional background tasks.

**Status:** ✅ COMPLETE - Ready for Phase 6
