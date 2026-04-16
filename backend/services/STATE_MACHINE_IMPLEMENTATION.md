# Incident Lifecycle State Machine Implementation

## Overview

Task 2.3 has been successfully implemented, adding a complete incident lifecycle state machine to the Incident Manager service. The state machine ensures incidents follow a controlled lifecycle with validated transitions and special handling for terminal states and false positives.

## Implementation Details

### State Transition Configuration

The state machine defines valid transitions between incident states:

```python
VALID_TRANSITIONS = {
    'New': ['Investigating', 'FalsePositive'],
    'Investigating': ['Resolved', 'FalsePositive'],
    'Resolved': ['Closed'],
    'FalsePositive': ['Closed'],
    'Closed': []  # Terminal state - no transitions out
}
```

### State Flow Diagram

```
New
├─→ Investigating
│   ├─→ Resolved
│   │   └─→ Closed (terminal)
│   └─→ FalsePositive
│       └─→ Closed (terminal)
└─→ FalsePositive
    └─→ Closed (terminal)
```

### Key Features

#### 1. Transition Validation

The `transition_state()` method validates all state transitions:

- **Valid Transitions**: Only allows transitions defined in `VALID_TRANSITIONS`
- **Invalid Transitions**: Returns error message with valid options
- **Terminal State**: Closed state prevents any further transitions
- **Non-existent Incidents**: Handles gracefully with error message

#### 2. Timeline Recording

Every state transition is automatically recorded in the incident timeline:

- **Old State**: Previous state before transition
- **New State**: Target state after transition
- **Actor**: User or system performing the transition
- **Timestamp**: Exact time of transition
- **Reason**: Optional reason for the transition

#### 3. Special Case Handling

**False Positive Marking:**
- Records false positive in `incident_false_positives` table
- Automatically adds "False Positive" tag to incident
- Creates timeline entry with reason
- Prepares data for ML Suppression Engine (Phase 6 integration pending)

**Closed State:**
- Sets `closed_at` timestamp when transitioning to Closed
- Prevents any further state transitions (terminal state)

### API Usage

#### Basic State Transition

```python
from backend.services.incident_manager import incident_manager

# Transition incident to Investigating
result = incident_manager.transition_state(
    incident_id="INC-2026-000012",
    new_state="Investigating",
    actor="analyst@company.com",
    reason="Starting investigation"
)

# Check result
if result['success']:
    print(f"Transitioned from {result['old_state']} to {result['new_state']}")
else:
    print(f"Transition failed: {result['message']}")
```

#### Mark as False Positive

```python
# Mark incident as false positive
result = incident_manager.transition_state(
    incident_id="INC-2026-000012",
    new_state="FalsePositive",
    actor="analyst@company.com",
    reason="Determined to be benign activity - scheduled maintenance"
)

# This automatically:
# 1. Updates incident status to FalsePositive
# 2. Adds "False Positive" tag
# 3. Records in incident_false_positives table
# 4. Creates timeline entry
# 5. Prepares data for ML Suppression Engine (Phase 6)
```

#### Complete Lifecycle Example

```python
# Step 1: New → Investigating
incident_manager.transition_state(
    incident_id="INC-2026-000012",
    new_state="Investigating",
    actor="analyst@company.com"
)

# Step 2: Investigating → Resolved
incident_manager.transition_state(
    incident_id="INC-2026-000012",
    new_state="Resolved",
    actor="analyst@company.com",
    reason="Threat mitigated - blocked source IP"
)

# Step 3: Resolved → Closed
incident_manager.transition_state(
    incident_id="INC-2026-000012",
    new_state="Closed",
    actor="system",
    reason="Auto-closed after 7 days"
)
```

### Return Value Structure

The `transition_state()` method returns a dictionary:

**Success Response:**
```python
{
    'success': True,
    'message': 'Successfully transitioned from New to Investigating',
    'old_state': 'New',
    'new_state': 'Investigating'
}
```

**Failure Response:**
```python
{
    'success': False,
    'message': 'Invalid transition from New to Closed. Valid transitions: Investigating, FalsePositive'
}
```

## Testing

### Unit Tests

Basic unit tests verify:
- State machine configuration is correct
- Valid transitions are properly defined
- Method signatures are correct
- Dataclasses are properly structured

Run unit tests:
```bash
python backend/services/test_incident_manager.py
```

### Integration Tests

Comprehensive integration tests verify:
- Valid transitions work correctly with database
- Invalid transitions are properly rejected
- Timeline entries are created
- False positive handling works correctly
- Terminal state (Closed) prevents further transitions
- Complete lifecycle can be executed

Run integration tests (requires database setup):
```bash
python backend/services/test_state_machine_integration.py
```

**Note:** Integration tests require the PostgreSQL database to be set up. See `DATABASE_SETUP_GUIDE.md` for setup instructions.

## Database Schema

The state machine interacts with these tables:

### incidents
- `status` field stores current state
- `closed_at` timestamp set when transitioning to Closed
- `updated_at` timestamp updated on every transition

### incident_timeline
- Records all state transitions
- Stores old_state, new_state, actor, reason in details field

### incident_false_positives
- Records false positive markings
- Stores incident_id, attack_type, marked_by, reason

### incident_tags
- "False Positive" tag automatically added when marking as false positive

## Integration Points

### Current Integrations

1. **Timeline System**: All transitions recorded in incident timeline
2. **Tag System**: False positive tag automatically added
3. **Database**: All state changes persisted to PostgreSQL

### Future Integrations (Phase 6)

1. **ML Suppression Engine**: False positive data will be sent for pattern learning
2. **Auto-Closure**: System will automatically transition incidents based on time rules
3. **Escalation Engine**: Will check state and trigger escalations based on time in state

## Requirements Satisfied

This implementation satisfies the following requirements from the spec:

- **5.1**: Initial state set to "New" when incident created
- **5.2**: Support for New → Investigating → Resolved → Closed transitions
- **5.3**: Support for New → Investigating → False Positive → Closed transitions
- **5.4**: Analyst can transition to "Investigating"
- **5.5**: Analyst can transition to "Resolved"
- **5.6**: Analyst can transition to "False Positive"
- **5.7**: Analyst can transition to "Closed"
- **5.8**: Timestamp recorded for each state transition
- **5.9**: Invalid state transitions prevented
- **5.14**: Timeline entry added when marked as False Positive
- **5.16**: Data prepared for ML Suppression Engine when marked as False Positive

## Error Handling

The state machine handles various error conditions:

1. **Invalid Transition**: Returns error with valid transition options
2. **Non-existent Incident**: Returns error indicating incident not found
3. **Terminal State**: Prevents transitions from Closed state
4. **Database Errors**: Rolls back transaction and logs error

## Performance Considerations

- State transitions are atomic (single database transaction)
- Timeline entries created in same transaction as state update
- False positive handling optimized to minimize database queries
- Validation happens before database operations to fail fast

## Future Enhancements

Planned for future phases:

1. **Auto-Closure Logic** (Phase 6): Automatic transitions based on time rules
2. **ML Integration** (Phase 6): Send false positive data to ML Suppression Engine
3. **Escalation Rules** (Phase 5): Time-based escalations based on state
4. **State History**: Query historical state transitions for reporting
5. **Bulk Transitions**: Transition multiple incidents at once

## Code Location

- **Implementation**: `backend/services/incident_manager.py`
- **Configuration**: `VALID_TRANSITIONS` constant in incident_manager.py
- **Unit Tests**: `backend/services/test_incident_manager.py`
- **Integration Tests**: `backend/services/test_state_machine_integration.py`
- **Documentation**: This file

## Summary

Task 2.3 is complete. The incident lifecycle state machine has been successfully implemented with:

✅ Valid state transition definitions
✅ Transition validation logic
✅ Timeline recording for all transitions
✅ Special handling for False Positive state
✅ Terminal state (Closed) enforcement
✅ Comprehensive error handling
✅ Unit tests passing
✅ Integration tests ready (pending database setup)
✅ Complete documentation

The state machine is ready for integration with the REST API layer (Phase 4) and will support auto-closure and escalation features in future phases.
