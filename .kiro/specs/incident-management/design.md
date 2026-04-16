# Incident Management System - Technical Design Document

## Overview

The Incident Management module transforms the SOC Intelligence Platform from an alert-centric system into an incident-driven security operations center. Currently, the platform generates hundreds of individual alerts (175 SSH brute force, 100+ web attacks, 88 Windows authentication failures) that overwhelm analysts. This module implements enterprise-grade correlation, risk scoring, and lifecycle management to group related alerts into actionable incidents.

### Design Philosophy

This design follows enterprise SOC principles comparable to Splunk Enterprise Security, IBM QRadar, and Microsoft Sentinel:

- **Intelligence-First**: Multi-dimensional correlation using IP, Host, User, Time, and MITRE technique
- **Risk-Driven**: Unified risk scoring combining alert risk (40%), asset criticality (25%), threat intelligence (20%), and attack pattern (15%)
- **Campaign-Aware**: Attack fingerprinting and 30-day correlation memory to track persistent threats
- **Lifecycle-Managed**: State machine with validation, auto-closure, and escalation
- **Performance-Optimized**: Designed for 1000+ alerts/minute with <5 second correlation latency

### Key Capabilities

1. **Correlation Engine**: Multi-dimensional alert grouping with confidence scoring
2. **Unified Risk Scoring**: Weighted calculation across 4 dimensions
3. **Attack Campaign Tracking**: Fingerprint-based correlation across 30-day windows
4. **Incident Lifecycle**: State machine with New → Investigating → Resolved/False Positive → Closed
5. **Escalation Engine**: Time-based escalation with multi-channel notifications
6. **Playbook Execution**: Built-in and custom response playbooks
7. **False Positive Learning**: Integration with ML Suppression Engine
8. **Comprehensive API**: 30+ REST endpoints for full incident management

### Success Metrics

- Reduce analyst alert review time by 80% (from 500 alerts to 50 incidents)
- Achieve <5 second correlation latency for real-time incident creation
- Maintain 95%+ correlation accuracy (validated through analyst feedback)
- Support 1000+ alerts per minute throughput
- Enable 30-day campaign tracking with <100ms fingerprint lookup


## Architecture

### System Architecture Diagram

```mermaid
graph TB
    subgraph "Data Sources"
        WA[Wazuh Alerts]
    end
    
    subgraph "Processing Pipeline"
        IS[Ingestion Service]
        LN[Log Normalizer]
        AE[Alert Enrichment]
        CE[Correlation Engine]
        IM[Incident Manager]
    end
    
    subgraph "Integration Services"
        AS[Asset Service]
        MS[MITRE Service]
        MLS[ML Suppression Engine]
        TI[Threat Intel - Future]
    end
    
    subgraph "Data Layer"
        DB[(PostgreSQL Database)]
        CACHE[(Redis Cache - Future)]
    end
    
    subgraph "API Layer"
        API[REST API Endpoints]
    end
    
    subgraph "Frontend"
        UI[Incident Management UI]
        DASH[Dashboard]
    end
    
    WA --> IS
    IS --> LN
    LN --> AE
    AE --> CE
    CE --> IM
    
    AE -.-> AS
    AE -.-> MS
    IM -.-> AS
    IM -.-> MS
    IM -.-> MLS
    IM -.-> TI
    
    IM --> DB
    IM --> API
    API --> UI
    API --> DASH
    
    style CE fill:#ff6b6b
    style IM fill:#ff6b6b
    style DB fill:#4ecdc4
```

### Component Responsibilities


**Correlation Engine** (`backend/processors/correlation_engine.py` - Enhanced)
- Multi-dimensional alert correlation (IP, Host, User, Time, MITRE)
- Attack pattern recognition for 7 attack types
- Confidence scoring algorithm (0-100 scale)
- Attack fingerprint generation: `hash(source_ip + attack_type + target_host)`
- Time window management per attack type
- Deduplication logic using fingerprints

**Incident Manager** (`backend/services/incident_manager.py` - New)
- Incident lifecycle state machine
- Unified risk score calculation
- Campaign tracking and correlation memory
- Escalation engine with time-based rules
- Playbook execution engine
- False positive handling
- API endpoint orchestration

**Alert Enrichment** (`backend/processors/alert_enrichment.py` - Existing)
- Risk score calculation per alert
- Attack type classification
- MITRE technique mapping
- Recommended actions generation

**Asset Service** (`backend/services/asset_service.py` - Existing)
- Asset criticality data (Critical/High/Medium/Low)
- Asset inventory management
- Integration point for priority calculation

**MITRE Service** (`backend/services/mitre_service.py` - Existing)
- MITRE ATT&CK technique and tactic mapping
- Technique aggregation across incidents
- Coverage analysis

**ML Suppression Engine** (`backend/processors/ml_suppression_engine.py` - Existing)
- Receives false positive data from incidents
- Pattern learning for future suppression
- Behavioral baseline analysis

### Data Flow

1. **Alert Ingestion**: Wazuh alerts → Ingestion Service → Log Normalizer
2. **Enrichment**: Normalized alerts → Alert Enrichment (adds risk scores, attack types, MITRE mappings)
3. **Correlation**: Enriched alerts → Correlation Engine (groups by pattern, time, entities)
4. **Incident Creation**: Correlated alerts → Incident Manager (creates/updates incidents)
5. **Risk Calculation**: Incident Manager queries Asset Service, calculates unified risk score
6. **Lifecycle Management**: State transitions, escalations, playbook execution
7. **API Exposure**: REST endpoints for frontend consumption
8. **False Positive Feedback**: Marked false positives → ML Suppression Engine


## Components and Interfaces

### 1. Correlation Engine (Enhanced)

**Purpose**: The brain of the system - determines if alerts represent a coordinated attack or isolated events.

**Core Algorithm**:

```python
def correlate_alerts(enriched_alerts: List[Alert]) -> List[Incident]:
    """
    Multi-dimensional correlation algorithm
    
    Dimensions:
    1. Attack Pattern Type (SSH, Web, Windows, Privilege Escalation, Malware, File Integrity, Vuln Exploit)
    2. Entity Correlation (Source IP, Target Host, User)
    3. Temporal Correlation (Time windows per attack type)
    4. MITRE Technique Correlation (Shared techniques increase confidence)
    5. Attack Fingerprint (Deduplication and campaign tracking)
    """
    
    # Step 1: Group by attack type
    attack_groups = group_by_attack_type(enriched_alerts)
    
    incidents = []
    for attack_type, alerts in attack_groups.items():
        # Step 2: Apply time window for this attack type
        time_window = get_time_window(attack_type)
        time_clusters = cluster_by_time(alerts, time_window)
        
        for cluster in time_clusters:
            # Step 3: Entity correlation within time cluster
            entity_groups = correlate_by_entities(cluster)
            
            for entity_group in entity_groups:
                # Step 4: Check minimum threshold
                if len(entity_group) >= get_min_threshold(attack_type):
                    # Step 5: Calculate confidence score
                    confidence = calculate_confidence(entity_group)
                    
                    # Step 6: Generate attack fingerprint
                    fingerprint = generate_fingerprint(entity_group)
                    
                    # Step 7: Check for existing incident (deduplication)
                    existing = find_by_fingerprint(fingerprint, time_window=24h)
                    
                    if existing:
                        update_incident(existing, entity_group)
                    else:
                        # Step 8: Check campaign correlation (30-day memory)
                        campaign_incidents = find_by_fingerprint(fingerprint, time_window=30d)
                        incident = create_incident(entity_group, confidence, fingerprint, campaign_incidents)
                        incidents.append(incident)
    
    return incidents
```

**Attack Pattern Recognition**:


| Attack Type | Rule IDs | Time Window | Min Threshold | Risk Multiplier |
|-------------|----------|-------------|---------------|-----------------|
| SSH Brute Force | 5710, 5503, 5760, 5703 | 10 minutes | 5 alerts | 1.5 |
| Web Attack | 31101, 31151, 30306 | 5 minutes | 3 alerts | 1.8 |
| Windows Auth Failure | 60104, 60106, 60122 | 10 minutes | 5 alerts | 1.4 |
| Privilege Escalation | 510, 511 | 15 minutes | 2 alerts | 2.0 |
| Malware Detection | (keywords) | 60 minutes | 1 alert | 2.5 |
| File Integrity | 550, 553, 554 | 30 minutes | 3 alerts | 1.3 |
| Vulnerability Exploit | 23505, 23504 | 20 minutes | 2 alerts | 2.2 |

**Confidence Scoring Algorithm**:

```python
def calculate_confidence(alerts: List[Alert]) -> int:
    """
    Calculate confidence score (0-100) for incident correlation
    
    Base score: 50
    + 10 points: Same source IP across all alerts
    + 10 points: Same target host across all alerts
    + 15 points: Same user across all alerts
    + 10 points: Alerts within 10% of time window
    + 15 points: Same MITRE technique across alerts
    
    Cap at 100
    """
    score = 50
    
    # Entity correlation
    if all_same_source_ip(alerts):
        score += 10
    if all_same_target_host(alerts):
        score += 10
    if all_same_user(alerts):
        score += 15
    
    # Temporal correlation
    if within_10_percent_of_window(alerts):
        score += 10
    
    # MITRE correlation
    if shared_mitre_technique(alerts):
        score += 15
    
    return min(score, 100)
```

**Attack Fingerprint Generation**:

```python
def generate_fingerprint(alerts: List[Alert]) -> str:
    """
    Generate unique fingerprint for attack campaign tracking
    
    Format: SHA256(source_ip + attack_type + target_host)
    
    This enables:
    - Deduplication within 24-hour window
    - Campaign tracking across 30-day correlation memory
    - Recognition of returning attackers
    """
    source_ip = get_primary_source_ip(alerts)
    attack_type = alerts[0].attack_type
    target_host = get_primary_target_host(alerts)
    
    fingerprint_string = f"{source_ip}:{attack_type}:{target_host}"
    return hashlib.sha256(fingerprint_string.encode()).hexdigest()
```

**Interface**:

```python
class CorrelationEngine:
    def correlate_alerts(self, enriched_alerts: List[Dict]) -> List[Dict]:
        """Main correlation entry point"""
        
    def configure_time_window(self, attack_type: str, seconds: int):
        """Configure time window per attack type"""
        
    def configure_threshold(self, attack_type: str, min_alerts: int):
        """Configure minimum alert threshold"""
        
    def add_custom_rule(self, rule: CorrelationRule):
        """Add custom correlation rule"""
```


### 2. Incident Manager

**Purpose**: Orchestrates incident lifecycle, risk scoring, escalation, and API operations.

**Unified Risk Score Calculation**:

```python
def calculate_unified_risk_score(incident: Incident) -> int:
    """
    Calculate unified risk score (0-100)
    
    Formula: 40% alert_risk + 25% asset_criticality + 20% threat_intel + 15% attack_pattern
    
    Components:
    - Alert Risk: Average risk scores from Alert Enrichment
    - Asset Criticality: From Asset Service (Critical=100, High=75, Medium=50, Low=25)
    - Threat Intelligence: IP reputation, threat actor attribution (default=50 if unavailable)
    - Attack Pattern: Malware=100, Priv Esc=90, Brute Force=70, Web=60
    """
    
    # Component 1: Alert Risk (40%)
    alert_risks = [alert.risk_score for alert in incident.alerts]
    avg_alert_risk = sum(alert_risks) / len(alert_risks)
    alert_component = avg_alert_risk * 0.40
    
    # Component 2: Asset Criticality (25%)
    target_hosts = get_target_hosts(incident.alerts)
    asset_criticalities = [asset_service.get_criticality(host) for host in target_hosts]
    criticality_map = {'critical': 100, 'high': 75, 'medium': 50, 'low': 25}
    avg_criticality = sum(criticality_map[c] for c in asset_criticalities) / len(asset_criticalities)
    asset_component = avg_criticality * 0.25
    
    # Component 3: Threat Intelligence (20%)
    threat_intel_score = incident.threat_intel.ip_reputation or 50  # Default to neutral
    if incident.threat_intel.threat_actor:
        threat_intel_score = min(threat_intel_score * 1.5, 100)  # Boost if attributed
    threat_component = threat_intel_score * 0.20
    
    # Component 4: Attack Pattern (15%)
    pattern_scores = {
        'malware_detection': 100,
        'privilege_escalation': 90,
        'vulnerability_exploit': 85,
        'ssh_brute_force': 70,
        'web_attack': 60,
        'windows_auth_failure': 65,
        'file_integrity': 55
    }
    pattern_score = pattern_scores.get(incident.attack_type, 50)
    pattern_component = pattern_score * 0.15
    
    # Calculate final score
    risk_score = int(alert_component + asset_component + threat_component + pattern_component)
    
    # Auto-escalate if risk exceeds threshold
    if risk_score >= 85:
        incident.priority = 'Critical'
    
    return risk_score
```

**Risk Score Breakdown**:

The system provides transparency by showing component contributions:

```json
{
  "risk_score": 87,
  "breakdown": {
    "alert_risk": {"value": 85, "contribution": 34.0, "weight": "40%"},
    "asset_criticality": {"value": 100, "contribution": 25.0, "weight": "25%"},
    "threat_intel": {"value": 75, "contribution": 15.0, "weight": "20%"},
    "attack_pattern": {"value": 90, "contribution": 13.5, "weight": "15%"}
  },
  "classification": "Critical"
}
```

**Incident Lifecycle State Machine**:

```mermaid
stateDiagram-v2
    [*] --> New: Incident Created
    New --> Investigating: Analyst Assigned
    Investigating --> Resolved: Threat Mitigated
    Investigating --> FalsePositive: Determined Benign
    Resolved --> Closed: 7 Days Elapsed
    FalsePositive --> Closed: Immediately
    New --> Resolved: Auto-Resolve (24h no alerts)
    Resolved --> Investigating: Reopened
    Closed --> [*]
    
    note right of New
        Auto-escalate if:
        - Critical priority + unassigned 15min
        - Critical severity + New state 30min
        - High priority + unassigned 60min
    end note
    
    note right of FalsePositive
        Sends data to ML Suppression Engine
        for pattern learning
    end note
```

**State Transition Validation**:


```python
VALID_TRANSITIONS = {
    'New': ['Investigating', 'Resolved'],
    'Investigating': ['Resolved', 'FalsePositive'],
    'Resolved': ['Closed', 'Investigating'],  # Allow reopening
    'FalsePositive': ['Closed'],
    'Closed': []  # Terminal state
}

def transition_state(incident: Incident, new_state: str, reason: str = None):
    """Validate and execute state transition"""
    if new_state not in VALID_TRANSITIONS[incident.status]:
        raise InvalidTransitionError(f"Cannot transition from {incident.status} to {new_state}")
    
    # Record in timeline
    add_timeline_entry(incident, f"State changed: {incident.status} → {new_state}", reason)
    
    # Update state
    incident.status = new_state
    incident.updated_at = datetime.utcnow()
    
    # Special handling
    if new_state == 'FalsePositive':
        send_to_ml_suppression(incident)
        add_tag(incident, 'False Positive')
    
    if new_state == 'Closed':
        incident.closed_at = datetime.utcnow()
```

**Auto-Closure Logic**:

```python
def check_auto_closure():
    """
    Run hourly to auto-close stale incidents
    
    Rules:
    - No new alerts for 24 hours → Auto-resolve to "Resolved"
    - In "Resolved" state for 7 days → Auto-close to "Closed"
    - Exclude: Manually assigned incidents, Critical priority
    """
    # Auto-resolve
    stale_incidents = db.query(Incident).filter(
        Incident.status == 'New',
        Incident.assigned_to == None,
        Incident.priority != 'Critical',
        Incident.last_alert_at < datetime.utcnow() - timedelta(hours=24)
    ).all()
    
    for incident in stale_incidents:
        transition_state(incident, 'Resolved', reason='Auto-resolved: No new alerts for 24 hours')
    
    # Auto-close
    resolved_incidents = db.query(Incident).filter(
        Incident.status == 'Resolved',
        Incident.updated_at < datetime.utcnow() - timedelta(days=7)
    ).all()
    
    for incident in resolved_incidents:
        transition_state(incident, 'Closed', reason='Auto-closed: Resolved for 7 days')
```

**Escalation Engine**:

```python
def check_escalations():
    """
    Run every 5 minutes to check escalation criteria
    
    Escalation Rules:
    - Critical priority + unassigned for 15 minutes
    - Critical severity + "New" state for 30 minutes
    - High priority + unassigned for 60 minutes
    """
    now = datetime.utcnow()
    
    # Critical priority escalation
    critical_unassigned = db.query(Incident).filter(
        Incident.priority == 'Critical',
        Incident.assigned_to == None,
        Incident.created_at < now - timedelta(minutes=15),
        Incident.last_escalated_at == None or 
        Incident.last_escalated_at < now - timedelta(minutes=30)  # Prevent duplicate escalations
    ).all()
    
    for incident in critical_unassigned:
        escalate_incident(incident, reason='Critical priority unassigned for 15 minutes')
    
    # Critical severity in New state
    critical_new = db.query(Incident).filter(
        Incident.severity == 'Critical',
        Incident.status == 'New',
        Incident.created_at < now - timedelta(minutes=30),
        Incident.last_escalated_at == None or 
        Incident.last_escalated_at < now - timedelta(minutes=30)
    ).all()
    
    for incident in critical_new:
        escalate_incident(incident, reason='Critical severity in New state for 30 minutes')

def escalate_incident(incident: Incident, reason: str):
    """Execute escalation with multi-channel notifications"""
    # Send notifications
    send_email_notification(incident, reason)
    send_slack_notification(incident, reason)
    send_webhook_notification(incident, reason)
    
    # Record escalation
    db.add(IncidentEscalation(
        incident_id=incident.incident_id,
        escalated_at=datetime.utcnow(),
        escalation_reason=reason,
        notified_users=['soc-team@company.com']
    ))
    
    # Update incident
    incident.last_escalated_at = datetime.utcnow()
    incident.escalation_count += 1
    
    # Add timeline entry
    add_timeline_entry(incident, f'Escalated: {reason}')
```

**Interface**:

```python
class IncidentManager:
    def create_incident(self, correlated_alerts: List[Alert]) -> Incident:
        """Create new incident from correlated alerts"""
        
    def update_incident(self, incident_id: str, new_alerts: List[Alert]):
        """Add new alerts to existing incident"""
        
    def calculate_risk_score(self, incident: Incident) -> int:
        """Calculate unified risk score"""
        
    def transition_state(self, incident_id: str, new_state: str, reason: str = None):
        """Transition incident state"""
        
    def assign_incident(self, incident_id: str, analyst: str):
        """Assign incident to analyst"""
        
    def add_note(self, incident_id: str, analyst: str, note: str):
        """Add note to incident"""
        
    def mark_false_positive(self, incident_id: str, analyst: str, reason: str):
        """Mark incident as false positive"""
        
    def escalate_incident(self, incident_id: str, reason: str):
        """Manually escalate incident"""
        
    def execute_playbook(self, incident_id: str, playbook_id: str):
        """Execute response playbook"""
        
    def get_campaign_incidents(self, fingerprint: str) -> List[Incident]:
        """Get all incidents in campaign"""
```


### 3. Campaign Tracking System

**Purpose**: Track attack campaigns across extended time periods using attack fingerprints.

**Campaign Correlation Algorithm**:

```python
def track_campaign(incident: Incident):
    """
    Track incident as part of attack campaign
    
    Uses 30-day correlation memory to link related incidents
    """
    fingerprint = incident.attack_fingerprint
    
    # Query for related incidents within 30-day window
    related_incidents = db.query(Incident).filter(
        Incident.attack_fingerprint == fingerprint,
        Incident.created_at >= datetime.utcnow() - timedelta(days=30),
        Incident.incident_id != incident.incident_id
    ).all()
    
    if related_incidents:
        # Link incidents in campaign
        for related in related_incidents:
            db.add(IncidentCampaignLink(
                attack_fingerprint=fingerprint,
                incident_id=incident.incident_id,
                linked_at=datetime.utcnow()
            ))
        
        # Add timeline entry
        add_timeline_entry(
            incident, 
            f'Part of campaign with {len(related_incidents)} related incidents'
        )
        
        # Calculate campaign metrics
        campaign_metrics = calculate_campaign_metrics(fingerprint, related_incidents + [incident])
        
        return campaign_metrics
    
    return None

def calculate_campaign_metrics(fingerprint: str, incidents: List[Incident]) -> Dict:
    """Calculate campaign statistics"""
    incidents_sorted = sorted(incidents, key=lambda x: x.created_at)
    
    first_seen = incidents_sorted[0].created_at
    last_seen = incidents_sorted[-1].created_at
    duration = (last_seen - first_seen).total_seconds() / 3600  # hours
    
    # Calculate frequency (incidents per day)
    days = max((last_seen - first_seen).days, 1)
    frequency = len(incidents) / days
    
    # Determine persistence level
    if duration > 168:  # 7 days
        persistence = 'High'
    elif duration > 48:  # 2 days
        persistence = 'Medium'
    else:
        persistence = 'Low'
    
    return {
        'fingerprint': fingerprint,
        'total_incidents': len(incidents),
        'first_seen': first_seen.isoformat(),
        'last_seen': last_seen.isoformat(),
        'duration_hours': round(duration, 2),
        'frequency_per_day': round(frequency, 2),
        'persistence': persistence,
        'source_ips': list(set(get_source_ips(incidents))),
        'target_hosts': list(set(get_target_hosts(incidents))),
        'total_alerts': sum(len(i.alerts) for i in incidents)
    }
```

**Campaign Visualization**:

```mermaid
gantt
    title Attack Campaign Timeline (Fingerprint: abc123...)
    dateFormat YYYY-MM-DD
    section Incidents
    INC-2026-000012 (15 alerts) :2026-01-15, 1d
    INC-2026-000045 (23 alerts) :2026-01-18, 1d
    INC-2026-000089 (31 alerts) :2026-01-22, 1d
    INC-2026-000134 (19 alerts) :2026-01-28, 1d
```

**Campaign API Response**:

```json
{
  "campaign": {
    "fingerprint": "a3f5b2c8d9e1f4a7b6c3d2e5f8a1b4c7",
    "total_incidents": 4,
    "first_seen": "2026-01-15T08:23:15Z",
    "last_seen": "2026-01-28T14:45:32Z",
    "duration_hours": 318.37,
    "frequency_per_day": 0.31,
    "persistence": "High",
    "source_ips": ["45.142.212.61"],
    "target_hosts": ["web-server-01", "web-server-02"],
    "total_alerts": 88,
    "incidents": [
      {
        "incident_id": "INC-2026-000012",
        "created_at": "2026-01-15T08:23:15Z",
        "severity": "High",
        "alert_count": 15,
        "status": "Closed"
      },
      {
        "incident_id": "INC-2026-000045",
        "created_at": "2026-01-18T11:12:43Z",
        "severity": "High",
        "alert_count": 23,
        "status": "Resolved"
      }
    ]
  }
}
```


### 4. Playbook Execution Engine

**Purpose**: Provide structured response procedures for common attack types.

**Playbook Structure**:

```python
@dataclass
class PlaybookStep:
    step_number: int
    title: str
    description: str
    action_type: str  # 'manual', 'automated', 'verification'
    automation_function: Optional[str] = None
    expected_outcome: str = ""

@dataclass
class Playbook:
    playbook_id: str
    name: str
    attack_type: str
    description: str
    steps: List[PlaybookStep]
    estimated_time_minutes: int
```

**Built-in Playbooks**:

**1. SSH Brute Force Response Playbook**:

```python
SSH_BRUTE_FORCE_PLAYBOOK = Playbook(
    playbook_id='PB-SSH-001',
    name='SSH Brute Force Response',
    attack_type='ssh_brute_force',
    description='Standard response procedure for SSH brute force attacks',
    estimated_time_minutes=15,
    steps=[
        PlaybookStep(
            step_number=1,
            title='Verify Attack Pattern',
            description='Review alert details to confirm brute force pattern',
            action_type='manual',
            expected_outcome='Confirmed brute force attack from source IP'
        ),
        PlaybookStep(
            step_number=2,
            title='Check for Successful Login',
            description='Query logs for successful authentication from source IP',
            action_type='automated',
            automation_function='check_successful_ssh_login',
            expected_outcome='Determine if attacker gained access'
        ),
        PlaybookStep(
            step_number=3,
            title='Block Source IP',
            description='Add source IP to firewall block list',
            action_type='automated',
            automation_function='block_ip_firewall',
            expected_outcome='Source IP blocked at network perimeter'
        ),
        PlaybookStep(
            step_number=4,
            title='Notify System Administrator',
            description='Send notification to system owner',
            action_type='automated',
            automation_function='send_admin_notification',
            expected_outcome='Administrator notified of attack and remediation'
        ),
        PlaybookStep(
            step_number=5,
            title='Review SSH Configuration',
            description='Verify SSH hardening (disable root login, key-only auth)',
            action_type='manual',
            expected_outcome='SSH configuration meets security standards'
        )
    ]
)
```

**2. Web Attack Response Playbook**:

```python
WEB_ATTACK_PLAYBOOK = Playbook(
    playbook_id='PB-WEB-001',
    name='Web Attack Response',
    attack_type='web_attack',
    description='Response procedure for web application attacks',
    estimated_time_minutes=20,
    steps=[
        PlaybookStep(
            step_number=1,
            title='Analyze Attack Vectors',
            description='Review WAF logs and identify attack techniques (SQLi, XSS, etc.)',
            action_type='manual',
            expected_outcome='Attack vectors identified'
        ),
        PlaybookStep(
            step_number=2,
            title='Check for Successful Exploitation',
            description='Review application logs for successful exploitation indicators',
            action_type='automated',
            automation_function='check_web_exploitation',
            expected_outcome='Determine if vulnerability was exploited'
        ),
        PlaybookStep(
            step_number=3,
            title='Block Source IP',
            description='Add source IP to WAF block list',
            action_type='automated',
            automation_function='block_ip_waf',
            expected_outcome='Source IP blocked at WAF'
        ),
        PlaybookStep(
            step_number=4,
            title='Update WAF Rules',
            description='Create or update WAF rules to block attack pattern',
            action_type='manual',
            expected_outcome='WAF rules updated to prevent similar attacks'
        ),
        PlaybookStep(
            step_number=5,
            title='Vulnerability Assessment',
            description='Schedule vulnerability scan of affected application',
            action_type='automated',
            automation_function='schedule_vuln_scan',
            expected_outcome='Vulnerability scan scheduled'
        )
    ]
)
```

**3. Malware Detection Response Playbook**:

```python
MALWARE_PLAYBOOK = Playbook(
    playbook_id='PB-MAL-001',
    name='Malware Detection Response',
    attack_type='malware_detection',
    description='Critical response procedure for malware detection',
    estimated_time_minutes=30,
    steps=[
        PlaybookStep(
            step_number=1,
            title='Isolate Affected Host',
            description='Immediately isolate host from network to prevent spread',
            action_type='automated',
            automation_function='isolate_host',
            expected_outcome='Host isolated from network'
        ),
        PlaybookStep(
            step_number=2,
            title='Collect Forensic Data',
            description='Capture memory dump, running processes, network connections',
            action_type='automated',
            automation_function='collect_forensics',
            expected_outcome='Forensic data collected for analysis'
        ),
        PlaybookStep(
            step_number=3,
            title='Run Full System Scan',
            description='Execute comprehensive antivirus/EDR scan',
            action_type='automated',
            automation_function='run_full_scan',
            expected_outcome='Complete system scan performed'
        ),
        PlaybookStep(
            step_number=4,
            title='Check for Lateral Movement',
            description='Review logs for signs of lateral movement to other systems',
            action_type='manual',
            expected_outcome='Lateral movement assessed'
        ),
        PlaybookStep(
            step_number=5,
            title='Malware Analysis',
            description='Submit malware sample to sandbox for analysis',
            action_type='automated',
            automation_function='submit_to_sandbox',
            expected_outcome='Malware behavior analyzed'
        ),
        PlaybookStep(
            step_number=6,
            title='Remediation',
            description='Remove malware, patch vulnerabilities, restore from backup if needed',
            action_type='manual',
            expected_outcome='System cleaned and secured'
        )
    ]
)
```

**Playbook Execution**:

```python
def execute_playbook(incident_id: str, playbook_id: str) -> Dict:
    """Execute playbook for incident"""
    incident = get_incident(incident_id)
    playbook = get_playbook(playbook_id)
    
    execution = PlaybookExecution(
        incident_id=incident_id,
        playbook_id=playbook_id,
        started_at=datetime.utcnow(),
        status='in_progress',
        current_step=1
    )
    
    results = []
    for step in playbook.steps:
        step_result = {
            'step_number': step.step_number,
            'title': step.title,
            'status': 'pending'
        }
        
        if step.action_type == 'automated' and step.automation_function:
            try:
                # Execute automation function
                result = execute_automation(step.automation_function, incident)
                step_result['status'] = 'completed'
                step_result['result'] = result
                
                # Add to timeline
                add_timeline_entry(
                    incident,
                    f'Playbook step completed: {step.title}',
                    details=result
                )
            except Exception as e:
                step_result['status'] = 'failed'
                step_result['error'] = str(e)
        else:
            # Manual step - mark as pending analyst action
            step_result['status'] = 'awaiting_analyst'
        
        results.append(step_result)
        execution.current_step = step.step_number
    
    execution.completed_at = datetime.utcnow()
    execution.status = 'completed'
    
    return {
        'execution_id': execution.id,
        'playbook': playbook.name,
        'status': execution.status,
        'steps': results
    }
```


## Data Models

### Database Schema

**10 Tables for Complete Incident Management**:

#### 1. incidents (Primary Table)

```sql
CREATE TABLE incidents (
    incident_id VARCHAR(20) PRIMARY KEY,  -- Format: INC-YYYY-NNNNNN
    title VARCHAR(255) NOT NULL,
    description TEXT,
    attack_type VARCHAR(50) NOT NULL,
    attack_fingerprint VARCHAR(64) NOT NULL,  -- SHA256 hash
    
    -- Severity and Priority
    severity VARCHAR(20) NOT NULL,  -- Critical, High, Medium, Low
    priority VARCHAR(20) NOT NULL,  -- Critical, High, Medium, Low
    confidence_score INTEGER NOT NULL,  -- 0-100
    risk_score INTEGER NOT NULL,  -- 0-100 (Unified Risk Score)
    
    -- Lifecycle
    status VARCHAR(20) NOT NULL,  -- New, Investigating, Resolved, FalsePositive, Closed
    assigned_to VARCHAR(100),
    
    -- MITRE ATT&CK
    mitre_techniques TEXT[],  -- Array of technique IDs
    mitre_tactics TEXT[],  -- Array of tactic names
    
    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    first_alert_at TIMESTAMP NOT NULL,
    last_alert_at TIMESTAMP NOT NULL,
    closed_at TIMESTAMP,
    
    -- Escalation
    escalation_count INTEGER DEFAULT 0,
    last_escalated_at TIMESTAMP,
    
    -- Metrics
    alert_count INTEGER DEFAULT 0,
    
    -- Indexes
    INDEX idx_attack_fingerprint (attack_fingerprint),
    INDEX idx_risk_score (risk_score DESC),
    INDEX idx_status (status),
    INDEX idx_created_at (created_at DESC),
    INDEX idx_priority (priority)
);
```

#### 2. incident_alerts (Alert Linking)

```sql
CREATE TABLE incident_alerts (
    id SERIAL PRIMARY KEY,
    incident_id VARCHAR(20) NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    alert_id VARCHAR(100) NOT NULL,  -- Reference to alert in main alerts table
    linked_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    UNIQUE(incident_id, alert_id),
    INDEX idx_incident_id (incident_id),
    INDEX idx_alert_id (alert_id)
);
```

#### 3. incident_timeline (Activity Tracking)

```sql
CREATE TABLE incident_timeline (
    timeline_id SERIAL PRIMARY KEY,
    incident_id VARCHAR(20) NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    event_type VARCHAR(50) NOT NULL,  -- state_change, assignment, note, escalation, playbook_step
    description TEXT NOT NULL,
    details JSONB,  -- Additional structured data
    actor VARCHAR(100),  -- User or system that triggered event
    timestamp TIMESTAMP NOT NULL DEFAULT NOW(),
    
    INDEX idx_incident_id (incident_id),
    INDEX idx_timestamp (timestamp DESC)
);
```

#### 4. incident_notes (Analyst Notes)

```sql
CREATE TABLE incident_notes (
    note_id SERIAL PRIMARY KEY,
    incident_id VARCHAR(20) NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    analyst VARCHAR(100) NOT NULL,
    note TEXT NOT NULL,
    timestamp TIMESTAMP NOT NULL DEFAULT NOW(),
    
    INDEX idx_incident_id (incident_id),
    INDEX idx_timestamp (timestamp DESC)
);
```

#### 5. incident_tags (Categorization)

```sql
CREATE TABLE incident_tags (
    id SERIAL PRIMARY KEY,
    incident_id VARCHAR(20) NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    tag VARCHAR(50) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    created_by VARCHAR(100),
    
    UNIQUE(incident_id, tag),
    INDEX idx_incident_id (incident_id),
    INDEX idx_tag (tag)
);
```

#### 6. incident_playbooks (Response Playbooks)

```sql
CREATE TABLE incident_playbooks (
    playbook_id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    attack_type VARCHAR(50) NOT NULL,
    description TEXT,
    steps JSONB NOT NULL,  -- Array of playbook steps
    estimated_time_minutes INTEGER,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    INDEX idx_attack_type (attack_type)
);
```

#### 7. incident_escalations (Escalation History)

```sql
CREATE TABLE incident_escalations (
    escalation_id SERIAL PRIMARY KEY,
    incident_id VARCHAR(20) NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    escalated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    escalation_reason TEXT NOT NULL,
    notified_users TEXT[],  -- Array of email addresses
    notification_channels JSONB,  -- {email: true, slack: true, webhook: false}
    
    INDEX idx_incident_id (incident_id),
    INDEX idx_escalated_at (escalated_at DESC)
);
```

#### 8. incident_threat_intel (Threat Intelligence)

```sql
CREATE TABLE incident_threat_intel (
    id SERIAL PRIMARY KEY,
    incident_id VARCHAR(20) NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    
    -- Threat Intelligence Fields
    ip_reputation INTEGER,  -- 0-100 score
    malware_hash_score INTEGER,  -- 0-100 score
    domain_reputation INTEGER,  -- 0-100 score
    threat_actor VARCHAR(100),
    campaign_name VARCHAR(100),
    
    -- Source and Timestamp
    intel_source VARCHAR(50),  -- virustotal, abuseipdb, alienvault, misp
    enriched_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    UNIQUE(incident_id),
    INDEX idx_threat_actor (threat_actor)
);
```

#### 9. incident_campaign_links (Campaign Tracking)

```sql
CREATE TABLE incident_campaign_links (
    link_id SERIAL PRIMARY KEY,
    attack_fingerprint VARCHAR(64) NOT NULL,
    incident_id VARCHAR(20) NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    linked_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    INDEX idx_fingerprint (attack_fingerprint),
    INDEX idx_incident_id (incident_id),
    INDEX idx_linked_at (linked_at DESC)
);
```

#### 10. incident_false_positives (False Positive Tracking)

```sql
CREATE TABLE incident_false_positives (
    fp_id SERIAL PRIMARY KEY,
    incident_id VARCHAR(20) NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    attack_type VARCHAR(50) NOT NULL,
    marked_at TIMESTAMP NOT NULL DEFAULT NOW(),
    marked_by VARCHAR(100) NOT NULL,
    reason TEXT,
    
    -- For ML Suppression Engine
    alert_patterns JSONB,  -- Patterns to learn from
    sent_to_ml BOOLEAN DEFAULT FALSE,
    
    INDEX idx_incident_id (incident_id),
    INDEX idx_attack_type (attack_type),
    INDEX idx_marked_at (marked_at DESC)
);
```

### Index Strategy for Performance

**Critical Indexes**:

1. `idx_attack_fingerprint`: Fast campaign lookups (<100ms for 30-day queries)
2. `idx_risk_score`: Fast sorting by risk for dashboard
3. `idx_status`: Fast filtering by incident status
4. `idx_created_at`: Chronological queries
5. `idx_priority`: Priority-based filtering

**Composite Indexes** (Future Optimization):

```sql
CREATE INDEX idx_active_incidents ON incidents(status, priority, risk_score DESC) 
WHERE status IN ('New', 'Investigating');

CREATE INDEX idx_campaign_recent ON incident_campaign_links(attack_fingerprint, linked_at DESC);
```


### Python Data Models

```python
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum

class IncidentStatus(Enum):
    NEW = "New"
    INVESTIGATING = "Investigating"
    RESOLVED = "Resolved"
    FALSE_POSITIVE = "FalsePositive"
    CLOSED = "Closed"

class Severity(Enum):
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"

@dataclass
class Incident:
    incident_id: str
    title: str
    description: str
    attack_type: str
    attack_fingerprint: str
    
    severity: Severity
    priority: Severity
    confidence_score: int  # 0-100
    risk_score: int  # 0-100
    
    status: IncidentStatus
    assigned_to: Optional[str]
    
    mitre_techniques: List[str]
    mitre_tactics: List[str]
    
    created_at: datetime
    updated_at: datetime
    first_alert_at: datetime
    last_alert_at: datetime
    closed_at: Optional[datetime]
    
    escalation_count: int
    last_escalated_at: Optional[datetime]
    
    alert_count: int
    
    # Relationships (loaded separately)
    alerts: List[str] = None  # Alert IDs
    timeline: List['TimelineEntry'] = None
    notes: List['IncidentNote'] = None
    tags: List[str] = None
    threat_intel: Optional['ThreatIntelligence'] = None
    campaign_incidents: List[str] = None  # Related incident IDs

@dataclass
class TimelineEntry:
    timeline_id: int
    incident_id: str
    event_type: str
    description: str
    details: Optional[Dict[str, Any]]
    actor: Optional[str]
    timestamp: datetime

@dataclass
class IncidentNote:
    note_id: int
    incident_id: str
    analyst: str
    note: str
    timestamp: datetime

@dataclass
class ThreatIntelligence:
    incident_id: str
    ip_reputation: Optional[int]
    malware_hash_score: Optional[int]
    domain_reputation: Optional[int]
    threat_actor: Optional[str]
    campaign_name: Optional[str]
    intel_source: Optional[str]
    enriched_at: datetime

@dataclass
class PlaybookExecution:
    execution_id: int
    incident_id: str
    playbook_id: str
    started_at: datetime
    completed_at: Optional[datetime]
    status: str  # in_progress, completed, failed
    current_step: int
    results: Dict[str, Any]
```


## API Layer Design

### REST API Endpoints (30+ Endpoints)

#### Incident Management Endpoints

**1. GET /api/incidents**
- Description: List incidents with filtering and pagination
- Query Parameters:
  - `status`: Filter by status (New, Investigating, Resolved, FalsePositive, Closed)
  - `severity`: Filter by severity (Critical, High, Medium, Low)
  - `priority`: Filter by priority
  - `attack_type`: Filter by attack type
  - `assigned_to`: Filter by assigned analyst
  - `risk_min`, `risk_max`: Filter by risk score range
  - `date_from`, `date_to`: Date range filter
  - `page`, `limit`: Pagination (default: page=1, limit=50)
  - `sort`: Sort field (default: risk_score)
  - `order`: Sort order (asc, desc)
- Response: Paginated list of incidents with summary data
- Performance: <200ms for 10,000 incidents

**2. GET /api/incidents/active**
- Description: Get all active incidents (New or Investigating status)
- Query Parameters: Same filtering as /api/incidents
- Response: List of active incidents sorted by risk_score DESC
- Use Case: SOC dashboard primary view

**3. GET /api/incidents/{incident_id}**
- Description: Get full incident details
- Response: Complete incident object including:
  - All incident fields
  - Related alerts (up to 100, paginated if more)
  - Timeline entries
  - Notes
  - Tags
  - Threat intelligence
  - Campaign information
  - Recommended playbooks
  - Risk score breakdown

**4. POST /api/incidents**
- Description: Manually create incident (rare - usually auto-created by correlation)
- Request Body:
```json
{
  "title": "Manual Incident",
  "attack_type": "custom",
  "alert_ids": ["alert-123", "alert-456"],
  "severity": "High",
  "priority": "High",
  "description": "Manual incident description"
}
```
- Response: Created incident object

**5. PUT /api/incidents/{incident_id}**
- Description: Update incident fields
- Request Body: Partial incident object
- Allowed Updates: title, description, severity, priority (with justification)
- Response: Updated incident object

**6. DELETE /api/incidents/{incident_id}**
- Description: Delete incident (soft delete - marks as deleted)
- Authorization: Admin only
- Response: 204 No Content

#### Incident Lifecycle Endpoints

**7. PUT /api/incidents/{incident_id}/status**
- Description: Transition incident state
- Request Body:
```json
{
  "status": "Investigating",
  "reason": "Beginning investigation of SSH brute force"
}
```
- Validation: Checks valid state transitions
- Response: Updated incident with new status

**8. POST /api/incidents/{incident_id}/assign**
- Description: Assign incident to analyst
- Request Body:
```json
{
  "analyst": "john.doe@company.com"
}
```
- Side Effects: Transitions to "Investigating" if in "New" state
- Response: Updated incident

**9. PUT /api/incidents/{incident_id}/priority**
- Description: Update incident priority
- Request Body:
```json
{
  "priority": "Critical",
  "justification": "Targeting production database server"
}
```
- Response: Updated incident with timeline entry

**10. PUT /api/incidents/{incident_id}/mark-false-positive**
- Description: Mark incident as false positive
- Request Body:
```json
{
  "reason": "Authorized vulnerability scan",
  "analyst": "jane.smith@company.com"
}
```
- Side Effects:
  - Transitions to "FalsePositive" state
  - Sends data to ML Suppression Engine
  - Adds "False Positive" tag
  - Records in incident_false_positives table
- Response: Updated incident

#### Incident Notes and Timeline

**11. POST /api/incidents/{incident_id}/notes**
- Description: Add note to incident
- Request Body:
```json
{
  "analyst": "john.doe@company.com",
  "note": "Confirmed brute force from known scanner IP. Blocking at firewall."
}
```
- Response: Created note object

**12. GET /api/incidents/{incident_id}/timeline**
- Description: Get incident timeline
- Query Parameters: `limit`, `offset` for pagination
- Response: Chronological list of timeline entries

**13. GET /api/incidents/{incident_id}/notes**
- Description: Get all notes for incident
- Response: List of notes sorted by timestamp DESC

#### Incident Tags

**14. POST /api/incidents/{incident_id}/tags**
- Description: Add tag to incident
- Request Body:
```json
{
  "tag": "APT",
  "created_by": "john.doe@company.com"
}
```
- Response: Updated incident with new tag

**15. DELETE /api/incidents/{incident_id}/tags/{tag}**
- Description: Remove tag from incident
- Response: 204 No Content

**16. GET /api/incidents/tags**
- Description: Get all available tags with usage counts
- Response: List of tags with counts

#### Escalation Endpoints

**17. POST /api/incidents/{incident_id}/escalate**
- Description: Manually escalate incident
- Request Body:
```json
{
  "reason": "Critical production impact",
  "notify": ["soc-manager@company.com", "ciso@company.com"]
}
```
- Side Effects: Sends notifications via configured channels
- Response: Escalation record

**18. GET /api/incidents/{incident_id}/escalations**
- Description: Get escalation history
- Response: List of escalation records

#### Playbook Endpoints

**19. GET /api/incidents/{incident_id}/playbooks**
- Description: Get recommended playbooks for incident
- Response: List of applicable playbooks based on attack_type

**20. POST /api/incidents/{incident_id}/playbooks/execute**
- Description: Execute playbook for incident
- Request Body:
```json
{
  "playbook_id": "PB-SSH-001",
  "analyst": "john.doe@company.com"
}
```
- Response: Playbook execution status with step results

**21. GET /api/playbooks**
- Description: List all available playbooks
- Query Parameters: `attack_type` filter
- Response: List of playbooks

**22. POST /api/playbooks**
- Description: Create custom playbook
- Request Body: Playbook object with steps
- Response: Created playbook

#### Campaign Tracking Endpoints

**23. GET /api/incidents/{incident_id}/campaign**
- Description: Get campaign information for incident
- Response: Campaign metrics and related incidents

**24. GET /api/campaigns/{fingerprint}**
- Description: Get all incidents in campaign by fingerprint
- Query Parameters: `time_window` (default: 30 days)
- Response: Campaign object with all related incidents

**25. GET /api/campaigns**
- Description: List all active campaigns
- Query Parameters: `min_incidents` (default: 2)
- Response: List of campaigns sorted by persistence

#### Search and Filtering

**26. GET /api/incidents/search**
- Description: Advanced incident search
- Query Parameters:
  - `q`: Text search in title, description
  - `source_ip`: Filter by source IP
  - `target_host`: Filter by target host
  - `mitre_technique`: Filter by MITRE technique
  - All standard filters from GET /api/incidents
- Response: Paginated search results

#### Metrics and Reporting

**27. GET /api/incidents/metrics**
- Description: Get incident metrics and statistics
- Query Parameters: `time_window` (hours, default: 24)
- Response:
```json
{
  "total_incidents": 45,
  "by_status": {
    "New": 12,
    "Investigating": 18,
    "Resolved": 10,
    "Closed": 5
  },
  "by_severity": {
    "Critical": 5,
    "High": 15,
    "Medium": 20,
    "Low": 5
  },
  "by_attack_type": {
    "ssh_brute_force": 20,
    "web_attack": 15,
    "windows_auth_failure": 10
  },
  "mttr_hours": 4.5,
  "mttd_hours": 0.5,
  "false_positive_rate": 0.08,
  "active_campaigns": 3,
  "avg_campaign_duration_hours": 72.5,
  "risk_distribution": {
    "critical": 8,
    "high": 15,
    "medium": 18,
    "low": 4
  }
}
```

**28. GET /api/incidents/risk-distribution**
- Description: Get risk score distribution across incidents
- Response: Histogram data for risk score visualization

**29. GET /api/incidents/trends**
- Description: Get incident trends over time
- Query Parameters: `days` (default: 7)
- Response: Time series data for incident volume, severity distribution

#### Alert-to-Incident Linking

**30. GET /api/alerts/{alert_id}/incident**
- Description: Get incident associated with alert
- Response: Incident object or 404 if not correlated

**31. POST /api/incidents/{incident_id}/alerts**
- Description: Manually add alert to incident
- Request Body:
```json
{
  "alert_id": "alert-789"
}
```
- Response: Updated incident


### API Response Schemas

**Incident Summary Response** (List endpoints):

```json
{
  "incident_id": "INC-2026-000012",
  "title": "SSH Brute Force Attack from 45.142.212.61",
  "attack_type": "ssh_brute_force",
  "severity": "High",
  "priority": "High",
  "confidence_score": 85,
  "risk_score": 78,
  "status": "Investigating",
  "assigned_to": "john.doe@company.com",
  "alert_count": 15,
  "created_at": "2026-01-15T08:23:15Z",
  "updated_at": "2026-01-15T09:45:32Z",
  "first_alert_at": "2026-01-15T08:15:00Z",
  "last_alert_at": "2026-01-15T08:22:45Z",
  "mitre_techniques": ["T1110"],
  "mitre_tactics": ["Credential Access"],
  "tags": ["Brute Force", "Campaign"],
  "campaign_incident_count": 3
}
```

**Incident Detail Response** (GET /api/incidents/{id}):

```json
{
  "incident_id": "INC-2026-000012",
  "title": "SSH Brute Force Attack from 45.142.212.61",
  "description": "Coordinated SSH brute force attack targeting web-server-01",
  "attack_type": "ssh_brute_force",
  "attack_fingerprint": "a3f5b2c8d9e1f4a7b6c3d2e5f8a1b4c7",
  
  "severity": "High",
  "priority": "High",
  "confidence_score": 85,
  "risk_score": 78,
  "risk_breakdown": {
    "alert_risk": {"value": 75, "contribution": 30.0, "weight": "40%"},
    "asset_criticality": {"value": 100, "contribution": 25.0, "weight": "25%"},
    "threat_intel": {"value": 60, "contribution": 12.0, "weight": "20%"},
    "attack_pattern": {"value": 70, "contribution": 10.5, "weight": "15%"}
  },
  
  "status": "Investigating",
  "assigned_to": "john.doe@company.com",
  
  "mitre_techniques": ["T1110"],
  "mitre_tactics": ["Credential Access"],
  
  "created_at": "2026-01-15T08:23:15Z",
  "updated_at": "2026-01-15T09:45:32Z",
  "first_alert_at": "2026-01-15T08:15:00Z",
  "last_alert_at": "2026-01-15T08:22:45Z",
  "closed_at": null,
  
  "escalation_count": 1,
  "last_escalated_at": "2026-01-15T08:30:00Z",
  
  "alert_count": 15,
  "alerts": [
    {
      "alert_id": "alert-123",
      "timestamp": "2026-01-15T08:15:00Z",
      "rule_id": "5710",
      "rule_description": "sshd: authentication failed",
      "severity": "High",
      "source_ip": "45.142.212.61",
      "target_host": "web-server-01"
    }
  ],
  
  "timeline": [
    {
      "timeline_id": 1,
      "event_type": "created",
      "description": "Incident created from 15 correlated alerts",
      "timestamp": "2026-01-15T08:23:15Z"
    },
    {
      "timeline_id": 2,
      "event_type": "escalation",
      "description": "Escalated: High priority unassigned for 15 minutes",
      "timestamp": "2026-01-15T08:30:00Z"
    },
    {
      "timeline_id": 3,
      "event_type": "assignment",
      "description": "Assigned to john.doe@company.com",
      "actor": "john.doe@company.com",
      "timestamp": "2026-01-15T09:45:32Z"
    }
  ],
  
  "notes": [
    {
      "note_id": 1,
      "analyst": "john.doe@company.com",
      "note": "Confirmed brute force from known scanner IP. Blocking at firewall.",
      "timestamp": "2026-01-15T09:50:00Z"
    }
  ],
  
  "tags": ["Brute Force", "Campaign"],
  
  "threat_intel": {
    "ip_reputation": 15,
    "threat_actor": null,
    "campaign_name": null,
    "intel_source": "abuseipdb",
    "enriched_at": "2026-01-15T08:23:20Z"
  },
  
  "campaign": {
    "total_related_incidents": 3,
    "first_seen": "2026-01-10T14:20:00Z",
    "last_seen": "2026-01-15T08:22:45Z",
    "duration_hours": 114.0,
    "persistence": "High"
  },
  
  "recommended_playbooks": [
    {
      "playbook_id": "PB-SSH-001",
      "name": "SSH Brute Force Response",
      "estimated_time_minutes": 15
    }
  ],
  
  "recommended_actions": [
    "Block source IP via firewall",
    "Review SSH access policies",
    "Enable MFA for SSH access"
  ]
}
```

### Error Handling

**Standard Error Response**:

```json
{
  "error": {
    "code": "INVALID_TRANSITION",
    "message": "Cannot transition from Closed to Investigating",
    "details": {
      "current_state": "Closed",
      "requested_state": "Investigating",
      "valid_transitions": []
    }
  }
}
```

**HTTP Status Codes**:

- `200 OK`: Successful GET/PUT request
- `201 Created`: Successful POST request
- `204 No Content`: Successful DELETE request
- `400 Bad Request`: Invalid input, validation error
- `404 Not Found`: Resource not found
- `409 Conflict`: State conflict (e.g., invalid transition)
- `500 Internal Server Error`: Server error


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property Reflection

After analyzing all 25 requirements with 200+ acceptance criteria, I identified the following redundancies to eliminate:

**Redundancies Eliminated**:
1. Multiple properties testing "SHALL store X in database" combined into single round-trip properties
2. Separate properties for each attack type's time window combined into single configurable property
3. Multiple MITRE extraction properties (techniques, tactics, storage) combined into single aggregation property
4. Separate severity/priority calculation properties combined into comprehensive calculation property
5. Multiple state transition properties combined into state machine validation property
6. Multiple timeline recording properties combined into timeline completeness property
7. Multiple API endpoint existence tests moved to examples section (not properties)
8. Duplicate deduplication properties (by pattern, by fingerprint) combined into single deduplication property
9. Multiple confidence scoring factor properties combined into comprehensive scoring property
10. Multiple risk score component properties combined into unified risk calculation property

**Result**: Reduced from 150+ potential properties to 35 comprehensive, non-redundant properties that provide complete validation coverage.


### Property 1: Alert Grouping by Attack Type

*For any* set of enriched alerts with various attack types, the Correlation Engine should group alerts such that all alerts in each group share the same attack_type field.

**Validates: Requirements 1.1, 1.2**

### Property 2: Temporal Correlation Within Time Windows

*For any* set of alerts with the same attack type, alerts occurring within the configured time window for that attack type should be considered for the same incident, while alerts outside the window should not be grouped together.

**Validates: Requirements 1.3, 1.13**

### Property 3: Entity Correlation Increases Confidence

*For any* set of correlated alerts, when alerts share common entities (source IP, target host, or user), the calculated confidence score should be higher than when entities do not match.

**Validates: Requirements 1.4, 2.1, 2.2, 2.3, 2.4, 2.5**

### Property 4: Threshold-Based Incident Creation

*For any* set of correlated alerts of a given attack type, an incident should be created if and only if the number of alerts meets or exceeds the configured minimum threshold for that attack type.

**Validates: Requirements 1.5**

### Property 5: Time Window Configuration Round-Trip

*For any* attack type and time window value, configuring the time window and then retrieving it should return the same value, and the value should be persisted in the database.

**Validates: Requirements 1.13, 1.14**

### Property 6: Confidence Score Bounds

*For any* incident created by the Correlation Engine, the confidence score must be an integer between 0 and 100 (inclusive).

**Validates: Requirements 2.6**

### Property 7: Confidence Classification Correctness

*For any* incident with a confidence score, the confidence classification should be "high confidence" when score > 80, "medium confidence" when 50 ≤ score ≤ 80, and "low confidence" when score < 50.

**Validates: Requirements 2.7, 2.8, 2.9**

### Property 8: MITRE Technique Aggregation

*For any* incident created from alerts with MITRE technique mappings, the incident should contain all unique MITRE techniques from all related alerts, with no duplicates.

**Validates: Requirements 3.1, 3.3, 3.6**

### Property 9: MITRE Tactic Aggregation

*For any* incident created from alerts with MITRE tactic mappings, the incident should contain all unique MITRE tactics from all related alerts, with no duplicates.

**Validates: Requirements 3.2, 3.4, 3.7**

### Property 10: MITRE Service Integration for Missing Mappings

*For any* alert lacking MITRE mappings when creating an incident, the Incident Manager should invoke the MITRE Service to obtain mappings before finalizing the incident.

**Validates: Requirements 3.5**

### Property 11: Severity Assignment Based on Risk Score

*For any* incident, when the average risk score of related alerts is ≥80, severity should be Critical; when 60-79, severity should be High; when 40-59, severity should be Medium; when <40, severity should be Low.

**Validates: Requirements 4.6, 4.7, 4.8, 4.9**

### Property 12: Severity Escalation for High Alert Volume

*For any* incident with more than 100 related alerts, the severity level should be increased by one level from the base severity calculated from risk scores (Low→Medium, Medium→High, High→Critical, Critical remains Critical).

**Validates: Requirements 4.10**

### Property 13: Severity Escalation for Critical Assets

*For any* incident targeting assets with Critical asset criticality (from Asset Service), the severity level should be increased by one level from the base severity.

**Validates: Requirements 4.11**

### Property 14: Priority Matrix Calculation

*For any* incident, the priority should be calculated based on the combination of severity and asset criticality: Critical severity + Critical asset = Critical priority; Critical severity + Low asset = High priority; Medium severity + Critical asset = High priority; Low severity + Low asset = Low priority.

**Validates: Requirements 4.16, 4.17, 4.18, 4.19**

### Property 15: Incident Data Persistence Round-Trip

*For any* incident created with severity, priority, MITRE techniques, MITRE tactics, and attack fingerprint, retrieving the incident from the database should return all fields with identical values.

**Validates: Requirements 4.20, 3.6, 3.7, 8.12**

### Property 16: Manual Priority Override

*For any* incident with an assigned priority, when an analyst manually overrides the priority with justification, the new priority should be stored and a timeline entry should be created documenting the override.

**Validates: Requirements 4.21**

### Property 17: Initial State is New

*For any* incident created by the Incident Manager, the initial status must be "New".

**Validates: Requirements 5.1**

### Property 18: State Machine Transition Validation

*For any* incident in a given state, attempting to transition to a new state should succeed if and only if the transition is valid according to the state machine (New→Investigating/Resolved, Investigating→Resolved/FalsePositive, Resolved→Closed/Investigating, FalsePositive→Closed), and invalid transitions should be rejected with an error.

**Validates: Requirements 5.2, 5.3, 5.9**

### Property 19: State Transition Timeline Recording

*For any* valid state transition, a timeline entry should be created with the transition description, timestamp, and optional reason.

**Validates: Requirements 5.8, 6.4**

### Property 20: Incident Assignment Round-Trip

*For any* incident, assigning it to an analyst and then retrieving the incident should return the assigned analyst's identifier.

**Validates: Requirements 5.10, 5.11**

### Property 21: Note Addition Round-Trip

*For any* incident, adding a note with analyst identifier and note text, then retrieving the incident notes should return the note with matching content and analyst.

**Validates: Requirements 5.12**

### Property 22: Timeline Chronological Ordering

*For any* incident with multiple timeline entries, retrieving the timeline should return entries sorted chronologically by timestamp in ascending order.

**Validates: Requirements 6.7**

### Property 23: False Positive ML Integration

*For any* incident marked as False Positive with a reason, the incident data should be sent to the ML Suppression Engine, a "False Positive" tag should be added, and a timeline entry should be created.

**Validates: Requirements 5.14, 5.16, 21.12**

### Property 24: Attack Fingerprint Deduplication

*For any* two incidents with the same attack fingerprint (generated from source_ip + attack_type + target_host) created within the deduplication time window (default 24 hours), the second incident should update the first incident rather than creating a new incident.

**Validates: Requirements 8.1, 8.2, 8.9, 8.10**

### Property 25: Incident Update on Deduplication

*For any* existing incident that matches a new set of correlated alerts (same fingerprint, within time window), updating the incident should append new alerts, recalculate severity, update last_alert_at timestamp, and recalculate confidence score.

**Validates: Requirements 8.3, 8.4, 8.5, 8.6**

### Property 26: Campaign Linking by Fingerprint

*For any* incident with an attack fingerprint, querying for incidents with the same fingerprint within the correlation memory window (default 30 days) should return all related incidents, and these should be linked in the incident_campaign_links table.

**Validates: Requirements 8.13, 24.4, 24.5, 24.6**

### Property 27: Globally Unique Incident ID Format

*For any* incident created, the incident_id should match the format INC-YYYY-NNNNNN where YYYY is the current year and NNNNNN is a sequential 6-digit number, and no two incidents should have the same incident_id.

**Validates: Requirements 16.1, 16.2, 16.3, 16.4, 16.7**

### Property 28: Incident ID Sequential Counter Reset

*For any* two incidents created in different calendar years, the sequential counter should reset to 000001 at the start of each new year.

**Validates: Requirements 16.6**

### Property 29: Auto-Resolution After Inactivity

*For any* incident in "New" status that is unassigned, not Critical priority, and has received no new alerts for 24 hours (configurable), the auto-closure process should transition it to "Resolved" status with a timeline entry indicating "Auto-resolved: No new alerts".

**Validates: Requirements 17.2, 17.6, 17.7**

### Property 30: Auto-Closure After Resolution Period

*For any* incident in "Resolved" status for 7 days (configurable), the auto-closure process should transition it to "Closed" status with a timeline entry indicating "Auto-closed: No activity".

**Validates: Requirements 17.3, 17.6**

### Property 31: Escalation Trigger Conditions

*For any* incident meeting escalation criteria (Critical priority + unassigned for 15 minutes, OR Critical severity + "New" state for 30 minutes, OR High priority + unassigned for 60 minutes), and not escalated within the last 30 minutes, the escalation process should trigger notifications and create an escalation record.

**Validates: Requirements 18.2, 18.3, 18.4, 18.12**

### Property 32: Playbook Execution Timeline Recording

*For any* playbook executed for an incident, each completed playbook step should create a timeline entry with the step title and execution result.

**Validates: Requirements 19.12**

### Property 33: Unified Risk Score Calculation

*For any* incident, the risk score should be calculated as: (40% × average_alert_risk) + (25% × asset_criticality_score) + (20% × threat_intel_score) + (15% × attack_pattern_score), where all components are normalized to 0-100 scale, and the final score is an integer between 0 and 100.

**Validates: Requirements 25.1, 25.2, 25.3, 25.4, 25.5, 25.6, 25.8, 25.9**

### Property 34: Risk Score Auto-Escalation

*For any* incident with a calculated risk score ≥ 85, the priority should be automatically set to Critical.

**Validates: Requirements 25.19**

### Property 35: Risk Score Recalculation on Updates

*For any* incident, when new alerts are added or threat intelligence is enriched, the risk score should be recalculated using the updated data.

**Validates: Requirements 25.13, 25.14**


## Error Handling

### Error Categories

**1. Validation Errors** (HTTP 400)
- Invalid incident ID format
- Invalid state transition
- Missing required fields
- Invalid field values (e.g., severity not in [Critical, High, Medium, Low])
- Invalid date ranges
- Invalid pagination parameters

**2. Not Found Errors** (HTTP 404)
- Incident not found
- Alert not found
- Playbook not found
- Campaign not found

**3. Conflict Errors** (HTTP 409)
- Invalid state transition (e.g., Closed → Investigating)
- Duplicate incident ID (should never happen with proper ID generation)
- Concurrent modification conflict

**4. Integration Errors** (HTTP 500)
- Asset Service unavailable
- MITRE Service unavailable
- ML Suppression Engine unavailable
- Database connection failure
- External API timeout

### Error Handling Strategies

**Graceful Degradation**:

```python
def calculate_unified_risk_score(incident: Incident) -> int:
    """Calculate risk score with graceful degradation"""
    try:
        # Component 1: Alert Risk (40%)
        alert_risks = [alert.risk_score for alert in incident.alerts]
        avg_alert_risk = sum(alert_risks) / len(alert_risks)
        alert_component = avg_alert_risk * 0.40
    except Exception as e:
        logger.warning(f"Alert risk calculation failed: {e}")
        alert_component = 50 * 0.40  # Default to neutral
    
    try:
        # Component 2: Asset Criticality (25%)
        target_hosts = get_target_hosts(incident.alerts)
        asset_criticalities = []
        for host in target_hosts:
            try:
                crit = asset_service.get_criticality(host)
                asset_criticalities.append(crit)
            except Exception as e:
                logger.warning(f"Asset Service unavailable for {host}: {e}")
                asset_criticalities.append('medium')  # Default
        
        criticality_map = {'critical': 100, 'high': 75, 'medium': 50, 'low': 25}
        avg_criticality = sum(criticality_map[c] for c in asset_criticalities) / len(asset_criticalities)
        asset_component = avg_criticality * 0.25
    except Exception as e:
        logger.error(f"Asset criticality calculation failed: {e}")
        asset_component = 50 * 0.25  # Default to neutral
    
    # Continue with other components...
    # Always return a valid risk score even if some components fail
```

**Retry Logic for External Services**:

```python
@retry(max_attempts=3, backoff=2, exceptions=[ServiceUnavailableError])
def get_mitre_mappings(alert: Alert) -> Dict:
    """Get MITRE mappings with retry logic"""
    try:
        return mitre_service.get_mappings(alert.rule_id)
    except Exception as e:
        logger.warning(f"MITRE Service call failed: {e}")
        # Return empty mappings on final failure
        return {'techniques': [], 'tactics': []}
```

**Transaction Rollback**:

```python
def create_incident(correlated_alerts: List[Alert]) -> Incident:
    """Create incident with transaction safety"""
    try:
        with db.transaction():
            # Create incident
            incident = Incident(...)
            db.add(incident)
            
            # Link alerts
            for alert in correlated_alerts:
                db.add(IncidentAlert(incident_id=incident.incident_id, alert_id=alert.id))
            
            # Create timeline
            db.add(TimelineEntry(...))
            
            # Commit all or nothing
            db.commit()
            
            return incident
    except Exception as e:
        db.rollback()
        logger.error(f"Incident creation failed: {e}")
        raise IncidentCreationError(f"Failed to create incident: {e}")
```

### Logging Strategy

**Log Levels**:
- `ERROR`: System failures, integration failures, data corruption
- `WARNING`: Degraded functionality, service unavailable (with fallback), invalid data
- `INFO`: Incident created, state transitions, escalations, playbook executions
- `DEBUG`: Correlation decisions, confidence calculations, deduplication checks

**Structured Logging**:

```python
logger.info(
    "Incident created",
    extra={
        'incident_id': incident.incident_id,
        'attack_type': incident.attack_type,
        'severity': incident.severity,
        'alert_count': incident.alert_count,
        'confidence_score': incident.confidence_score,
        'risk_score': incident.risk_score
    }
)
```


## Testing Strategy

### Dual Testing Approach

The incident management system requires both unit testing and property-based testing for comprehensive coverage:

**Unit Tests**: Verify specific examples, edge cases, and error conditions
- Specific incident creation scenarios
- State transition edge cases
- API endpoint integration tests
- Error handling verification
- Mock service integration tests

**Property-Based Tests**: Verify universal properties across all inputs
- Correlation algorithm correctness across random alert sets
- Risk score calculation across all possible input combinations
- State machine validation across all transition paths
- Deduplication logic across varying time windows
- Campaign tracking across random fingerprints

**Together**: Unit tests catch concrete bugs in specific scenarios, while property tests verify general correctness across the entire input space.

### Property-Based Testing Configuration

**Framework**: Use `hypothesis` for Python property-based testing

**Configuration**:
```python
from hypothesis import given, settings, strategies as st

# Configure for thorough testing
@settings(max_examples=100, deadline=None)
@given(
    alerts=st.lists(
        st.builds(Alert, ...),
        min_size=1,
        max_size=50
    )
)
def test_property_1_alert_grouping_by_attack_type(alerts):
    """
    Feature: incident-management, Property 1: For any set of enriched alerts 
    with various attack types, the Correlation Engine should group alerts such 
    that all alerts in each group share the same attack_type field.
    """
    engine = CorrelationEngine()
    incidents = engine.correlate_alerts(alerts)
    
    for incident in incidents:
        # Get all alerts in this incident
        incident_alerts = [a for a in alerts if a.id in incident.alert_ids]
        
        # Verify all alerts have the same attack type
        attack_types = set(a.attack_type for a in incident_alerts)
        assert len(attack_types) == 1, \
            f"Incident contains multiple attack types: {attack_types}"
```

**Test Data Generators**:

```python
# Strategy for generating random alerts
@st.composite
def alert_strategy(draw):
    return Alert(
        id=draw(st.uuids()),
        timestamp=draw(st.datetimes()),
        attack_type=draw(st.sampled_from([
            'ssh_brute_force', 'web_attack', 'windows_auth_failure',
            'privilege_escalation', 'malware_detection', 'file_integrity',
            'vulnerability_exploit'
        ])),
        source_ip=draw(st.ip_addresses(v=4).map(str)),
        target_host=draw(st.text(min_size=5, max_size=20)),
        user=draw(st.text(min_size=3, max_size=15)),
        risk_score=draw(st.integers(min_value=0, max_value=100)),
        mitre_techniques=draw(st.lists(st.text(min_size=5, max_size=10), max_size=3))
    )

# Strategy for generating incidents
@st.composite
def incident_strategy(draw):
    return Incident(
        incident_id=f"INC-2026-{draw(st.integers(min_value=1, max_value=999999)):06d}",
        attack_type=draw(st.sampled_from(['ssh_brute_force', 'web_attack', ...])),
        severity=draw(st.sampled_from(['Critical', 'High', 'Medium', 'Low'])),
        priority=draw(st.sampled_from(['Critical', 'High', 'Medium', 'Low'])),
        confidence_score=draw(st.integers(min_value=0, max_value=100)),
        risk_score=draw(st.integers(min_value=0, max_value=100)),
        status=draw(st.sampled_from(['New', 'Investigating', 'Resolved', 'FalsePositive', 'Closed'])),
        # ... other fields
    )
```

### Unit Testing Strategy

**Test Organization**:

```
tests/
├── unit/
│   ├── test_correlation_engine.py
│   ├── test_incident_manager.py
│   ├── test_risk_calculation.py
│   ├── test_state_machine.py
│   ├── test_campaign_tracking.py
│   ├── test_escalation_engine.py
│   └── test_playbook_execution.py
├── integration/
│   ├── test_api_endpoints.py
│   ├── test_service_integration.py
│   └── test_database_operations.py
├── property/
│   ├── test_correlation_properties.py
│   ├── test_risk_score_properties.py
│   ├── test_state_machine_properties.py
│   ├── test_deduplication_properties.py
│   └── test_campaign_properties.py
└── fixtures/
    ├── sample_alerts.py
    ├── sample_incidents.py
    └── mock_services.py
```

**Example Unit Tests**:

```python
def test_ssh_brute_force_correlation():
    """Test SSH brute force alerts are correlated correctly"""
    alerts = [
        create_alert(rule_id='5710', source_ip='1.2.3.4', timestamp='2026-01-15T08:00:00Z'),
        create_alert(rule_id='5710', source_ip='1.2.3.4', timestamp='2026-01-15T08:05:00Z'),
        create_alert(rule_id='5710', source_ip='1.2.3.4', timestamp='2026-01-15T08:09:00Z'),
    ]
    
    engine = CorrelationEngine()
    incidents = engine.correlate_alerts(alerts)
    
    assert len(incidents) == 1
    assert incidents[0].attack_type == 'ssh_brute_force'
    assert incidents[0].alert_count == 3

def test_invalid_state_transition_rejected():
    """Test that invalid state transitions are rejected"""
    incident = create_incident(status='Closed')
    
    with pytest.raises(InvalidTransitionError):
        incident_manager.transition_state(incident.incident_id, 'Investigating')

def test_risk_score_critical_asset_boost():
    """Test that critical assets increase risk score"""
    incident = create_incident(
        alerts=[create_alert(target_host='prod-db-01')],
        base_risk=60
    )
    
    # Mock asset service to return critical
    with mock.patch.object(asset_service, 'get_criticality', return_value='critical'):
        risk_score = incident_manager.calculate_risk_score(incident)
    
    # Risk should be boosted due to critical asset
    assert risk_score > 60
```

### Integration Testing

**API Integration Tests**:

```python
def test_create_and_retrieve_incident(client):
    """Test incident creation and retrieval via API"""
    # Create incident
    response = client.post('/api/incidents', json={
        'title': 'Test Incident',
        'attack_type': 'ssh_brute_force',
        'alert_ids': ['alert-1', 'alert-2'],
        'severity': 'High',
        'priority': 'High'
    })
    
    assert response.status_code == 201
    incident_id = response.json()['incident_id']
    
    # Retrieve incident
    response = client.get(f'/api/incidents/{incident_id}')
    assert response.status_code == 200
    assert response.json()['title'] == 'Test Incident'

def test_false_positive_ml_integration(client, mock_ml_engine):
    """Test false positive marking sends data to ML engine"""
    incident_id = create_test_incident()
    
    response = client.put(f'/api/incidents/{incident_id}/mark-false-positive', json={
        'reason': 'Authorized scan',
        'analyst': 'test@example.com'
    })
    
    assert response.status_code == 200
    assert mock_ml_engine.receive_false_positive.called
```

### Performance Testing

**Load Testing Scenarios**:

1. **High Alert Volume**: 1000 alerts/minute correlation
2. **Large Incident Retrieval**: Incidents with 1000+ alerts
3. **Campaign Lookup**: 30-day fingerprint queries
4. **Concurrent API Requests**: 100 simultaneous incident retrievals

**Performance Targets**:
- Correlation latency: <5 seconds for 100 alerts
- API response time: <200ms for incident list
- Campaign lookup: <100ms for 30-day query
- Database query: <50ms for indexed lookups

### Test Coverage Goals

- **Line Coverage**: >85%
- **Branch Coverage**: >80%
- **Property Coverage**: 100% (all 35 properties tested)
- **API Endpoint Coverage**: 100% (all 31 endpoints tested)
- **Integration Coverage**: All service integrations tested


## Performance Considerations

### Indexing Strategy

**Critical Indexes for Sub-100ms Queries**:

1. **attack_fingerprint**: B-tree index for campaign lookups
   - Enables <100ms lookups across 30-day windows
   - Used in deduplication and campaign tracking

2. **risk_score DESC**: B-tree index for dashboard sorting
   - Fast retrieval of highest-risk incidents
   - Supports ORDER BY risk_score DESC queries

3. **status + priority composite**: Filtered index for active incidents
   - Optimizes dashboard queries for New/Investigating incidents
   - Reduces index size by excluding Closed incidents

4. **(created_at, incident_id)**: Composite index for pagination
   - Enables efficient cursor-based pagination
   - Prevents offset-based pagination performance degradation

5. **incident_campaign_links (attack_fingerprint, linked_at DESC)**: Campaign queries
   - Fast retrieval of campaign incidents in chronological order

### Caching Strategy

**Redis Cache Layers** (Future Enhancement):

```python
# Layer 1: Active Incidents Cache (TTL: 60 seconds)
@cache(key='active_incidents', ttl=60)
def get_active_incidents():
    """Cache active incidents for dashboard"""
    return db.query(Incident).filter(
        Incident.status.in_(['New', 'Investigating'])
    ).all()

# Layer 2: Incident Detail Cache (TTL: 30 seconds)
@cache(key='incident:{incident_id}', ttl=30)
def get_incident_detail(incident_id: str):
    """Cache individual incident details"""
    return db.query(Incident).filter(
        Incident.incident_id == incident_id
    ).first()

# Layer 3: Campaign Cache (TTL: 300 seconds)
@cache(key='campaign:{fingerprint}', ttl=300)
def get_campaign_incidents(fingerprint: str):
    """Cache campaign lookups (less frequently changing)"""
    return db.query(Incident).filter(
        Incident.attack_fingerprint == fingerprint
    ).all()

# Cache Invalidation
def update_incident(incident_id: str, updates: Dict):
    """Invalidate caches on update"""
    incident = get_incident(incident_id)
    
    # Update incident
    for key, value in updates.items():
        setattr(incident, key, value)
    db.commit()
    
    # Invalidate caches
    cache.delete(f'incident:{incident_id}')
    cache.delete('active_incidents')
    if incident.attack_fingerprint:
        cache.delete(f'campaign:{incident.attack_fingerprint}')
```

### Query Optimization

**Pagination Strategy**:

```python
# Avoid OFFSET for large datasets (slow)
# Use cursor-based pagination instead

def get_incidents_paginated(cursor: str = None, limit: int = 50):
    """Cursor-based pagination for performance"""
    query = db.query(Incident).order_by(
        Incident.risk_score.desc(),
        Incident.incident_id
    )
    
    if cursor:
        # Decode cursor: "risk_score:incident_id"
        risk_score, incident_id = cursor.split(':')
        query = query.filter(
            or_(
                Incident.risk_score < int(risk_score),
                and_(
                    Incident.risk_score == int(risk_score),
                    Incident.incident_id > incident_id
                )
            )
        )
    
    incidents = query.limit(limit + 1).all()
    
    has_more = len(incidents) > limit
    if has_more:
        incidents = incidents[:limit]
    
    next_cursor = None
    if has_more and incidents:
        last = incidents[-1]
        next_cursor = f"{last.risk_score}:{last.incident_id}"
    
    return {
        'incidents': incidents,
        'next_cursor': next_cursor,
        'has_more': has_more
    }
```

**Batch Processing for Correlation**:

```python
def correlate_alerts_batch(alerts: List[Alert], batch_size: int = 100):
    """Process alerts in batches to avoid memory issues"""
    incidents = []
    
    # Process in batches
    for i in range(0, len(alerts), batch_size):
        batch = alerts[i:i + batch_size]
        batch_incidents = correlate_alerts(batch)
        incidents.extend(batch_incidents)
    
    # Deduplicate across batches
    incidents = deduplicate_incidents(incidents)
    
    return incidents
```

**Selective Field Loading**:

```python
def get_incident_summary(incident_id: str):
    """Load only summary fields for list views"""
    return db.query(
        Incident.incident_id,
        Incident.title,
        Incident.attack_type,
        Incident.severity,
        Incident.priority,
        Incident.risk_score,
        Incident.status,
        Incident.alert_count,
        Incident.created_at
    ).filter(Incident.incident_id == incident_id).first()

def get_incident_full(incident_id: str):
    """Load all fields and relationships for detail view"""
    incident = db.query(Incident).filter(
        Incident.incident_id == incident_id
    ).first()
    
    # Lazy load relationships only when needed
    incident.alerts = get_incident_alerts(incident_id, limit=100)
    incident.timeline = get_incident_timeline(incident_id, limit=50)
    incident.notes = get_incident_notes(incident_id)
    
    return incident
```

### Database Connection Pooling

```python
# SQLAlchemy connection pool configuration
engine = create_engine(
    DATABASE_URL,
    pool_size=20,  # Base pool size
    max_overflow=10,  # Additional connections under load
    pool_timeout=30,  # Wait time for connection
    pool_recycle=3600,  # Recycle connections after 1 hour
    pool_pre_ping=True  # Verify connections before use
)
```

### Asynchronous Processing

**Background Tasks for Non-Critical Operations**:

```python
from celery import Celery

celery = Celery('incident_management')

@celery.task
def check_auto_closure():
    """Run hourly to auto-close stale incidents"""
    # Non-blocking background task
    incidents = find_stale_incidents()
    for incident in incidents:
        auto_close_incident(incident)

@celery.task
def check_escalations():
    """Run every 5 minutes to check escalation criteria"""
    incidents = find_escalation_candidates()
    for incident in incidents:
        escalate_incident(incident)

@celery.task
def enrich_threat_intelligence(incident_id: str):
    """Asynchronously enrich incident with threat intel"""
    incident = get_incident(incident_id)
    threat_intel = fetch_threat_intelligence(incident)
    update_incident_threat_intel(incident_id, threat_intel)
    recalculate_risk_score(incident_id)

# Schedule periodic tasks
celery.conf.beat_schedule = {
    'auto-closure': {
        'task': 'check_auto_closure',
        'schedule': 3600.0,  # Every hour
    },
    'escalations': {
        'task': 'check_escalations',
        'schedule': 300.0,  # Every 5 minutes
    },
}
```

### Scalability Targets

**Current Design Supports**:
- 1000+ alerts per minute correlation throughput
- 10,000+ active incidents without performance degradation
- 100+ concurrent API requests
- 30-day campaign correlation memory with <100ms lookups
- Sub-5-second correlation latency for 100 alerts

**Future Scaling Options**:
1. **Horizontal Scaling**: Multiple correlation engine workers
2. **Database Sharding**: Partition incidents by date or fingerprint
3. **Read Replicas**: Separate read/write database instances
4. **Message Queue**: Kafka/RabbitMQ for alert ingestion
5. **Distributed Cache**: Redis cluster for multi-node caching


## Implementation Roadmap

### Phase 1: Core Correlation Engine (Week 1-2)

**Deliverables**:
- Enhanced `correlation_engine.py` with multi-dimensional correlation
- Attack pattern recognition for 7 attack types
- Confidence scoring algorithm
- Attack fingerprint generation
- Time window management
- Basic deduplication logic

**Testing**:
- Property tests for correlation algorithm
- Unit tests for each attack pattern
- Performance tests for 1000 alerts/minute

### Phase 2: Incident Manager & Database (Week 2-3)

**Deliverables**:
- New `incident_manager.py` service
- Database schema (10 tables)
- Database migrations
- Incident lifecycle state machine
- Unified risk score calculation
- CRUD operations for incidents

**Testing**:
- Property tests for risk calculation
- Unit tests for state machine
- Integration tests for database operations

### Phase 3: Campaign Tracking & Deduplication (Week 3-4)

**Deliverables**:
- Campaign tracking system
- 30-day correlation memory
- Enhanced deduplication with fingerprints
- Campaign metrics calculation
- Campaign API endpoints

**Testing**:
- Property tests for deduplication
- Unit tests for campaign linking
- Performance tests for fingerprint lookups

### Phase 4: API Layer (Week 4-5)

**Deliverables**:
- 31 REST API endpoints
- Request/response validation
- Error handling
- API documentation (OpenAPI/Swagger)
- Authentication/authorization

**Testing**:
- Integration tests for all endpoints
- API contract tests
- Load testing for concurrent requests

### Phase 5: Escalation & Playbooks (Week 5-6)

**Deliverables**:
- Escalation engine with time-based rules
- Multi-channel notifications (email, Slack, webhook)
- Playbook execution engine
- 3 built-in playbooks (SSH, Web, Malware)
- Custom playbook support

**Testing**:
- Unit tests for escalation logic
- Integration tests for notifications
- Playbook execution tests

### Phase 6: Integration & Polish (Week 6-7)

**Deliverables**:
- Integration with Asset Service
- Integration with MITRE Service
- Integration with ML Suppression Engine
- Auto-closure background tasks
- Escalation background tasks
- Performance optimization

**Testing**:
- End-to-end integration tests
- Performance benchmarking
- Load testing
- Security testing

### Phase 7: Frontend & Documentation (Week 7-8)

**Deliverables**:
- Incident Management UI
- Dashboard integration
- User documentation
- API documentation
- Deployment guide
- Monitoring and alerting setup

**Testing**:
- UI/UX testing
- Accessibility testing
- Cross-browser testing
- User acceptance testing

## Security Considerations

### Authentication & Authorization

**Role-Based Access Control (RBAC)**:

```python
ROLES = {
    'analyst': {
        'permissions': [
            'incident:read',
            'incident:assign_self',
            'incident:add_note',
            'incident:add_tag',
            'incident:transition_state',
            'incident:mark_false_positive'
        ]
    },
    'senior_analyst': {
        'permissions': [
            'incident:*',  # All analyst permissions
            'incident:assign_others',
            'incident:override_priority',
            'incident:execute_playbook'
        ]
    },
    'manager': {
        'permissions': [
            'incident:*',
            'incident:delete',
            'incident:configure_rules',
            'incident:view_metrics'
        ]
    },
    'admin': {
        'permissions': ['*']  # All permissions
    }
}

def require_permission(permission: str):
    """Decorator to enforce permissions"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if not user.has_permission(permission):
                raise PermissionDeniedError(f"Missing permission: {permission}")
            return func(*args, **kwargs)
        return wrapper
    return decorator

@require_permission('incident:override_priority')
def override_incident_priority(incident_id: str, new_priority: str, justification: str):
    """Only senior analysts and above can override priority"""
    # Implementation
```

### Input Validation

**Prevent Injection Attacks**:

```python
from pydantic import BaseModel, validator, Field

class IncidentCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    attack_type: str = Field(..., regex='^[a-z_]+$')
    alert_ids: List[str] = Field(..., min_items=1, max_items=1000)
    severity: str = Field(..., regex='^(Critical|High|Medium|Low)$')
    priority: str = Field(..., regex='^(Critical|High|Medium|Low)$')
    description: Optional[str] = Field(None, max_length=5000)
    
    @validator('alert_ids')
    def validate_alert_ids(cls, v):
        # Validate alert ID format
        for alert_id in v:
            if not re.match(r'^[a-zA-Z0-9\-]+$', alert_id):
                raise ValueError(f"Invalid alert ID format: {alert_id}")
        return v

# Use in API endpoint
@app.post('/api/incidents')
def create_incident(request: IncidentCreateRequest):
    # Request is validated by Pydantic
    incident = incident_manager.create_incident(request.dict())
    return incident
```

### SQL Injection Prevention

**Use Parameterized Queries**:

```python
# GOOD: Parameterized query
def get_incidents_by_status(status: str):
    return db.query(Incident).filter(Incident.status == status).all()

# BAD: String concatenation (vulnerable to SQL injection)
def get_incidents_by_status_bad(status: str):
    query = f"SELECT * FROM incidents WHERE status = '{status}'"
    return db.execute(query).fetchall()
```

### Sensitive Data Protection

**Redact Sensitive Information in Logs**:

```python
def log_incident_created(incident: Incident):
    """Log incident creation with sensitive data redacted"""
    logger.info(
        "Incident created",
        extra={
            'incident_id': incident.incident_id,
            'attack_type': incident.attack_type,
            'severity': incident.severity,
            # Redact IP addresses in logs
            'source_ip': redact_ip(incident.source_ip),
            'target_host': redact_hostname(incident.target_host)
        }
    )

def redact_ip(ip: str) -> str:
    """Redact last octet of IP address"""
    parts = ip.split('.')
    if len(parts) == 4:
        return f"{parts[0]}.{parts[1]}.{parts[2]}.XXX"
    return "REDACTED"
```

### Rate Limiting

**Prevent API Abuse**:

```python
from flask_limiter import Limiter

limiter = Limiter(
    app,
    key_func=get_remote_address,
    default_limits=["1000 per hour", "100 per minute"]
)

@app.route('/api/incidents')
@limiter.limit("200 per minute")
def get_incidents():
    # Rate limited to 200 requests per minute
    return incident_manager.get_incidents()

@app.route('/api/incidents/<incident_id>/escalate')
@limiter.limit("10 per minute")
def escalate_incident(incident_id):
    # Stricter limit for escalation to prevent abuse
    return incident_manager.escalate_incident(incident_id)
```

## Monitoring and Observability

### Key Metrics to Monitor

**System Health Metrics**:
- Correlation engine processing time (p50, p95, p99)
- API response times per endpoint
- Database query performance
- Cache hit/miss rates
- Background task execution times

**Business Metrics**:
- Incidents created per hour
- Average time to assignment (MTTA)
- Average time to resolution (MTTR)
- False positive rate
- Escalation rate
- Active campaigns count

**Error Metrics**:
- API error rate (4xx, 5xx)
- Service integration failures
- Database connection errors
- Correlation engine failures

### Prometheus Metrics

```python
from prometheus_client import Counter, Histogram, Gauge

# Counters
incidents_created = Counter('incidents_created_total', 'Total incidents created', ['attack_type', 'severity'])
incidents_escalated = Counter('incidents_escalated_total', 'Total incidents escalated', ['reason'])
false_positives = Counter('incidents_false_positive_total', 'Total false positives', ['attack_type'])

# Histograms
correlation_duration = Histogram('correlation_duration_seconds', 'Time to correlate alerts')
api_request_duration = Histogram('api_request_duration_seconds', 'API request duration', ['endpoint', 'method'])
risk_calculation_duration = Histogram('risk_calculation_duration_seconds', 'Risk score calculation time')

# Gauges
active_incidents = Gauge('active_incidents', 'Number of active incidents', ['status'])
active_campaigns = Gauge('active_campaigns', 'Number of active attack campaigns')

# Usage
def create_incident(correlated_alerts: List[Alert]) -> Incident:
    with correlation_duration.time():
        incident = _create_incident_internal(correlated_alerts)
    
    incidents_created.labels(
        attack_type=incident.attack_type,
        severity=incident.severity
    ).inc()
    
    active_incidents.labels(status='New').inc()
    
    return incident
```

### Logging and Tracing

**Structured Logging with Correlation IDs**:

```python
import uuid
from contextvars import ContextVar

request_id_var: ContextVar[str] = ContextVar('request_id', default=None)

@app.before_request
def set_request_id():
    request_id = request.headers.get('X-Request-ID', str(uuid.uuid4()))
    request_id_var.set(request_id)

def get_logger():
    """Get logger with request ID"""
    return logging.LoggerAdapter(
        logging.getLogger(__name__),
        {'request_id': request_id_var.get()}
    )

# Usage
logger = get_logger()
logger.info("Processing incident creation", extra={
    'alert_count': len(alerts),
    'attack_type': attack_type
})
```

### Alerting Rules

**Critical Alerts**:
- Correlation engine failure rate > 5%
- API error rate > 10%
- Database connection pool exhausted
- Escalation notification failures
- Critical incidents unassigned > 30 minutes

**Warning Alerts**:
- Correlation latency > 10 seconds
- API response time p95 > 1 second
- False positive rate > 20%
- Active incidents > 1000
- Campaign duration > 7 days

## Conclusion

This design document provides a comprehensive blueprint for implementing an enterprise-grade incident management system. The architecture balances sophistication with pragmatism, delivering advanced correlation, risk scoring, and campaign tracking while maintaining performance and scalability.

**Key Design Decisions**:

1. **Multi-Dimensional Correlation**: Goes beyond simple rule matching to analyze IP, Host, User, Time, and MITRE dimensions
2. **Unified Risk Scoring**: Combines 4 weighted factors for holistic risk assessment
3. **Attack Fingerprinting**: Enables 30-day campaign tracking and advanced deduplication
4. **State Machine Validation**: Ensures incident lifecycle integrity
5. **Graceful Degradation**: System remains functional even when external services fail
6. **Performance-First**: Indexed queries, caching, and batch processing for <5s correlation latency

**Success Criteria**:
- Reduce analyst alert review time by 80%
- Achieve 95%+ correlation accuracy
- Support 1000+ alerts/minute throughput
- Maintain <5 second correlation latency
- Enable 30-day campaign tracking

This design transforms the SOC Intelligence Platform from an alert-centric system into a true incident-driven security operations center, comparable to enterprise solutions like Splunk ES, QRadar, and Microsoft Sentinel.

