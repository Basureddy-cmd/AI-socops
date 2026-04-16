# Incident Manager Service

## Overview

The `incident_manager.py` service is the core business logic layer for incident lifecycle management in the SOC Intelligence Platform. It sits between the Correlation Engine and the REST API, providing comprehensive incident management capabilities.

## Architecture

```
┌─────────────────────┐
│ Correlation Engine  │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ Incident Manager    │ ◄── Core Service Layer
│  - CRUD Operations  │
│  - Lifecycle Mgmt   │
│  - Risk Scoring     │
│  - Timeline Mgmt    │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ PostgreSQL Database │
│  - 10 Tables        │
│  - SQLAlchemy ORM   │
└─────────────────────┘
```

## Core Components

### 1. Data Transfer Objects (Dataclasses)

#### IncidentData
Primary incident data structure containing all incident fields:
- `incident_id`: Unique identifier (INC-YYYY-NNNNNN format)
- `title`, `description`: Incident details
- `attack_type`: Type of attack (ssh_brute_force, web_attack, etc.)
- `attack_fingerprint`: SHA256 hash for campaign tracking
- `severity`, `priority`: Risk levels (Critical/High/Medium/Low)
- `confidence_score`, `risk_score`: Numerical scores (0-100)
- `status`: Lifecycle state (New/Investigating/Resolved/FalsePositive/Closed)
- `mitre_techniques`, `mitre_tactics`: MITRE ATT&CK mappings
- Timestamps: `created_at`, `updated_at`, `first_alert_at`, `last_alert_at`, `closed_at`

#### TimelineEntryData
Timeline event structure:
- `event_type`: Type of event (incident_created, state_change, note_added, etc.)
- `description`: Human-readable description
- `actor`: User or system that triggered the event
- `details`: Additional structured data (JSON)
- `timestamp`: When the event occurred

#### IncidentNoteData
Analyst note structure:
- `analyst`: Username of the analyst
- `note`: Note content
- `timestamp`: When the note was added

#### ThreatIntelligenceData
Threat intelligence enrichment:
- `ip_reputation`, `malware_hash_score`, `domain_reputation`: Scores (0-100)
- `threat_actor`, `campaign_name`: Attribution data
- `intel_source`: Source of intelligence (virustotal, abuseipdb, etc.)

#### PlaybookExecutionData
Playbook execution tracking:
- `playbook_id`: Playbook identifier
- `status`: Execution status (in_progress, completed, failed)
- `steps_completed`: Number of steps completed

### 2. IncidentManager Class

Main service class providing all incident management operations.

#### Database Session Management

```python
with incident_manager.get_session() as session:
    # Database operations
    pass
```

Uses context manager pattern for safe session handling with automatic commit/rollback.

#### Incident ID Generation

```python
incident_id = incident_manager.generate_incident_id(session)
# Returns: "INC-2026-000001"
```

Generates globally unique IDs with format `INC-YYYY-NNNNNN`:
- `YYYY`: Current year
- `NNNNNN`: Sequential 6-digit number (resets each year)
- Thread-safe for concurrent incident creation

### 3. CRUD Operations

#### Create Incident

```python
incident_data = {
    'title': 'SSH Brute Force Attack',
    'description': 'Multiple failed login attempts detected',
    'attack_type': 'ssh_brute_force',
    'attack_fingerprint': 'abc123...',
    'severity': 'High',
    'priority': 'High',
    'confidence_score': 85,
    'risk_score': 75,
    'first_alert_at': datetime.utcnow(),
    'last_alert_at': datetime.utcnow(),
    'mitre_techniques': ['T1110.001'],
    'mitre_tactics': ['Credential Access']
}

alert_ids = ['alert-001', 'alert-002', 'alert-003']

incident = incident_manager.create_incident(incident_data, alert_ids)
```

**Features:**
- Generates unique incident ID
- Links alerts to incident
- Creates initial timeline entry
- Returns IncidentData object

#### Get Incident

```python
incident = incident_manager.get_incident('INC-2026-000001')
```

Returns complete incident data or `None` if not found.

#### Update Incident

```python
updates = {
    'severity': 'Critical',
    'priority': 'Critical',
    'assigned_to': 'john.doe',
    'status': 'Investigating'
}

incident = incident_manager.update_incident('INC-2026-000001', updates)
```

**Allowed fields:**
- `title`, `description`
- `severity`, `priority`, `status`
- `assigned_to`
- `risk_score`, `confidence_score`
- `mitre_techniques`, `mitre_tactics`

#### List Incidents

```python
result = incident_manager.list_incidents(
    filters={
        'status': 'New',
        'severity': 'Critical',
        'created_after': datetime(2026, 1, 1)
    },
    page=1,
    page_size=50
)

# Returns:
# {
#     'incidents': [IncidentData, ...],
#     'total_count': 150,
#     'page': 1,
#     'page_size': 50,
#     'total_pages': 3
# }
```

**Supported filters:**
- `status`, `severity`, `priority`
- `attack_type`, `assigned_to`
- `created_after`, `created_before`

#### Delete Incident (Soft Delete)

```python
success = incident_manager.delete_incident('INC-2026-000001')
```

Marks incident as `Closed` instead of hard delete. Adds timeline entry.

### 4. Helper Methods

#### Add Timeline Entry

```python
timeline_entry = incident_manager.add_timeline_entry(
    incident_id='INC-2026-000001',
    event_type='state_change',
    description='Status changed from New to Investigating',
    actor='john.doe',
    details={'old_status': 'New', 'new_status': 'Investigating'}
)
```

**Common event types:**
- `incident_created`
- `state_change`
- `assignment`
- `note_added`
- `tag_added`
- `alert_linked`
- `escalation`
- `playbook_step`

#### Add Note

```python
note = incident_manager.add_note(
    incident_id='INC-2026-000001',
    analyst='john.doe',
    note='Initial investigation shows brute force from 45.142.212.61'
)
```

Automatically creates timeline entry.

#### Add Tag

```python
incident_manager.add_tag(
    incident_id='INC-2026-000001',
    tag='APT',
    created_by='john.doe'
)
```

Tags for categorization: `APT`, `Insider Threat`, `False Positive`, etc.

#### Link Alert

```python
incident_manager.link_alert(
    incident_id='INC-2026-000001',
    alert_id='alert-004'
)
```

Links additional alert to existing incident. Updates alert count and last_alert_at.

#### Get Incident Alerts

```python
alert_ids = incident_manager.get_incident_alerts('INC-2026-000001')
# Returns: ['alert-001', 'alert-002', 'alert-003', 'alert-004']
```

## Integration Points

### 1. Correlation Engine Integration

The Correlation Engine calls `create_incident()` when alerts are correlated:

```python
from backend.services.incident_manager import incident_manager

# After correlation
incident_data = {
    'title': f'{attack_type} detected from {source_ip}',
    'attack_type': attack_type,
    'attack_fingerprint': generate_fingerprint(alerts),
    'severity': calculate_severity(alerts),
    'priority': calculate_priority(alerts),
    'confidence_score': confidence_score,
    'risk_score': risk_score,
    # ... other fields
}

incident = incident_manager.create_incident(incident_data, alert_ids)
```

### 2. REST API Integration

API endpoints use the incident manager for all operations:

```python
from flask import Blueprint, request, jsonify
from backend.services.incident_manager import incident_manager

incidents_api = Blueprint('incidents', __name__)

@incidents_api.route('/api/incidents/<incident_id>', methods=['GET'])
def get_incident(incident_id):
    incident = incident_manager.get_incident(incident_id)
    if not incident:
        return jsonify({'error': 'Incident not found'}), 404
    return jsonify(asdict(incident))

@incidents_api.route('/api/incidents/<incident_id>/notes', methods=['POST'])
def add_note(incident_id):
    data = request.json
    note = incident_manager.add_note(
        incident_id=incident_id,
        analyst=data['analyst'],
        note=data['note']
    )
    return jsonify(asdict(note)), 201
```

### 3. Database Models

Uses SQLAlchemy models from `backend/database/models.py`:
- `Incident` - Main incident table
- `IncidentAlert` - Alert linkage
- `IncidentTimeline` - Audit trail
- `IncidentNote` - Analyst notes
- `IncidentTag` - Tags
- `IncidentThreatIntel` - Threat intelligence
- `IncidentCampaignLink` - Campaign tracking
- `IncidentFalsePositive` - False positive tracking
- `IncidentEscalation` - Escalation tracking

## Usage Examples

### Example 1: Create Incident from Correlation

```python
from datetime import datetime
from backend.services.incident_manager import incident_manager

# Correlated alerts
alert_ids = ['alert-001', 'alert-002', 'alert-003']

# Incident data
incident_data = {
    'title': 'SSH Brute Force Attack from 45.142.212.61',
    'description': 'Multiple failed SSH login attempts detected',
    'attack_type': 'ssh_brute_force',
    'attack_fingerprint': 'a3f5b2c8d9e1f4a7b6c3d2e5f8a1b4c7',
    'severity': 'High',
    'priority': 'High',
    'confidence_score': 85,
    'risk_score': 75,
    'first_alert_at': datetime(2026, 1, 15, 8, 23, 15),
    'last_alert_at': datetime(2026, 1, 15, 8, 45, 32),
    'mitre_techniques': ['T1110.001', 'T1078'],
    'mitre_tactics': ['Credential Access', 'Initial Access']
}

# Create incident
incident = incident_manager.create_incident(incident_data, alert_ids)
print(f"Created incident: {incident.incident_id}")
```

### Example 2: Analyst Investigation Workflow

```python
from backend.services.incident_manager import incident_manager

incident_id = 'INC-2026-000001'

# Assign to analyst
incident_manager.update_incident(incident_id, {
    'assigned_to': 'john.doe',
    'status': 'Investigating'
})

# Add investigation note
incident_manager.add_note(
    incident_id=incident_id,
    analyst='john.doe',
    note='Confirmed brute force attack. Source IP is known malicious actor.'
)

# Add tags
incident_manager.add_tag(incident_id, 'APT', created_by='john.doe')
incident_manager.add_tag(incident_id, 'Blocked', created_by='john.doe')

# Update severity after investigation
incident_manager.update_incident(incident_id, {
    'severity': 'Critical',
    'priority': 'Critical'
})

# Resolve incident
incident_manager.update_incident(incident_id, {
    'status': 'Resolved'
})
```

### Example 3: Query Active Incidents

```python
from datetime import datetime, timedelta
from backend.services.incident_manager import incident_manager

# Get all critical incidents from last 24 hours
result = incident_manager.list_incidents(
    filters={
        'severity': 'Critical',
        'status': 'New',
        'created_after': datetime.utcnow() - timedelta(hours=24)
    },
    page=1,
    page_size=20
)

print(f"Found {result['total_count']} critical incidents")
for incident in result['incidents']:
    print(f"  {incident.incident_id}: {incident.title}")
```

## Requirements Coverage

This implementation covers the following requirements from the spec:

**Requirement 22 (Incident Manager Core Operations):**
- ✅ 22.1: Core dataclasses (Incident, TimelineEntry, IncidentNote, ThreatIntelligence, PlaybookExecution)
- ✅ 22.2: Database connection management with SQLAlchemy
- ✅ 22.3: Context managers for safe session handling
- ✅ 22.4: Connection pooling (configured in db_config.py)
- ✅ 22.5: create_incident() - Create new incident with timeline entry
- ✅ 22.6: get_incident() - Retrieve incident with all related data
- ✅ 22.7: update_incident() - Update incident fields
- ✅ 22.8: list_incidents() - Query incidents with filtering and pagination
- ✅ 22.9: delete_incident() - Soft delete (mark as Closed)
- ✅ 22.10: add_timeline_entry() - Add timeline events
- ✅ 22.11: add_note() - Add analyst notes
- ✅ 22.12: add_tag() - Add tags for categorization
- ✅ 22.13: link_alert() - Link alerts to incidents
- ✅ 22.14: get_incident_alerts() - Retrieve incident alerts
- ✅ 22.15: Globally unique incident ID generation (INC-YYYY-NNNNNN format)

## Testing

Run the unit tests:

```bash
python backend/services/test_incident_manager.py
```

Tests cover:
- Dataclass instantiation
- IncidentManager initialization
- Incident ID format validation
- Basic CRUD operations (requires database)

## Next Steps

The following features will be implemented in subsequent tasks:

1. **Risk Score Calculation** (Task 2.3)
   - Unified risk scoring algorithm
   - Asset criticality integration
   - Threat intelligence integration

2. **Lifecycle State Machine** (Task 2.4)
   - State transition validation
   - Auto-closure logic
   - Escalation engine

3. **Campaign Tracking** (Task 2.5)
   - Attack fingerprint correlation
   - 30-day correlation memory
   - Campaign metrics

4. **REST API Endpoints** (Phase 4)
   - 30+ API endpoints
   - Full incident management UI support

## Performance Considerations

- **Connection Pooling**: Configured in db_config.py (pool_size=10, max_overflow=20)
- **Session Management**: Context managers ensure proper cleanup
- **Pagination**: Default page_size=50 to prevent large result sets
- **Indexes**: Database models include indexes on frequently queried fields
- **Lazy Loading**: Related data loaded on-demand

## Error Handling

All methods use try-except blocks with automatic rollback:

```python
try:
    # Database operations
    session.commit()
except Exception as e:
    session.rollback()
    logger.error(f"Database error: {str(e)}")
    raise
finally:
    session.close()
```

## Logging

All operations are logged for audit and debugging:

```python
logger.info(f"Created incident {incident_id} with {len(alert_ids)} alerts")
logger.info(f"Updated incident {incident_id}")
logger.info(f"Added note to incident {incident_id} by {analyst}")
```

## Module-Level Instance

A singleton instance is provided for easy import:

```python
from backend.services.incident_manager import incident_manager

# Use directly
incident = incident_manager.get_incident('INC-2026-000001')
```

Or create your own instance:

```python
from backend.services.incident_manager import IncidentManager

manager = IncidentManager()
incident = manager.get_incident('INC-2026-000001')
```
