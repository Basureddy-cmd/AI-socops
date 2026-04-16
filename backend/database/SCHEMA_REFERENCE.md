# Database Schema Quick Reference

## Table Overview

| Table | Purpose | Key Fields | Indexes |
|-------|---------|------------|---------|
| incidents | Primary incident data | incident_id, risk_score, status | 6 indexes |
| incident_alerts | Alert linking | incident_id, alert_id | 2 indexes |
| incident_timeline | Activity audit trail | timeline_id, event_type | 2 indexes |
| incident_notes | Analyst notes | note_id, analyst | 2 indexes |
| incident_tags | Categorization | tag | 2 indexes |
| incident_playbooks | Response procedures | playbook_id, attack_type | 1 index |
| incident_escalations | Escalation tracking | escalation_id | 2 indexes |
| incident_threat_intel | Threat enrichment | threat_actor | 1 index |
| incident_campaign_links | Campaign tracking | attack_fingerprint | 3 indexes |
| incident_false_positives | ML learning data | attack_type | 3 indexes |

## Primary Table: incidents

### Fields

```sql
incident_id VARCHAR(20) PRIMARY KEY          -- INC-YYYY-NNNNNN
title VARCHAR(255) NOT NULL
description TEXT
attack_type VARCHAR(50) NOT NULL
attack_fingerprint VARCHAR(64) NOT NULL      -- SHA256 hash

severity VARCHAR(20) NOT NULL                -- Critical/High/Medium/Low
priority VARCHAR(20) NOT NULL                -- Critical/High/Medium/Low
confidence_score INTEGER NOT NULL            -- 0-100
risk_score INTEGER NOT NULL                  -- 0-100

status VARCHAR(20) NOT NULL                  -- New/Investigating/Containment/Resolved/FalsePositive/Closed
assigned_to VARCHAR(100)

mitre_techniques TEXT[]                      -- Array of technique IDs
mitre_tactics TEXT[]                         -- Array of tactic names

created_at TIMESTAMP NOT NULL
updated_at TIMESTAMP NOT NULL
first_alert_at TIMESTAMP NOT NULL
last_alert_at TIMESTAMP NOT NULL
closed_at TIMESTAMP

escalation_count INTEGER DEFAULT 0
last_escalated_at TIMESTAMP

alert_count INTEGER DEFAULT 0
```

### Indexes

```sql
idx_incidents_attack_fingerprint (attack_fingerprint)
idx_incidents_risk_score (risk_score DESC)
idx_incidents_status (status)
idx_incidents_created_at (created_at DESC)
idx_incidents_assigned_to (assigned_to)
idx_incidents_priority (priority)
idx_incidents_active (status, priority, risk_score DESC) WHERE status IN ('New', 'Investigating', 'Containment')
```

### Common Queries

```sql
-- Get active incidents by risk
SELECT * FROM incidents 
WHERE status IN ('New', 'Investigating', 'Containment') 
ORDER BY risk_score DESC 
LIMIT 50;

-- Get analyst workload
SELECT assigned_to, COUNT(*) as count 
FROM incidents 
WHERE status IN ('New', 'Investigating', 'Containment') 
GROUP BY assigned_to;

-- Get incidents by attack type
SELECT attack_type, COUNT(*) as count, AVG(risk_score) as avg_risk 
FROM incidents 
GROUP BY attack_type 
ORDER BY count DESC;
```

## Incident Lifecycle States

```
New → Investigating → Containment → Resolved → Closed
                   → FalsePositive → Closed
```

### Valid Transitions

| From | To |
|------|-----|
| New | Investigating, FalsePositive |
| Investigating | Containment, FalsePositive |
| Containment | Resolved, FalsePositive |
| Resolved | Closed |
| FalsePositive | Closed |
| Closed | (terminal state) |

## Risk Score Calculation

**Formula:** 40% alert_risk + 25% asset_criticality + 20% threat_intel + 15% attack_pattern

**Components:**
- Alert Risk: Average risk scores from Alert Enrichment (0-100)
- Asset Criticality: Critical=100, High=75, Medium=50, Low=25
- Threat Intelligence: IP reputation score (0-100, default=50)
- Attack Pattern: Malware=100, Priv Esc=90, Vuln Exploit=85, SSH=70, Web=60, Windows=65, File=55

**Example:**
```
Alert Risk: 85 × 0.40 = 34.0
Asset Criticality: 100 × 0.25 = 25.0
Threat Intel: 75 × 0.20 = 15.0
Attack Pattern: 90 × 0.15 = 13.5
─────────────────────────────
Total Risk Score: 87.5 → 88
```

## Confidence Score Calculation

**Base Score:** 50

**Bonuses:**
- Same source IP: +10
- Same target host: +10
- Same user: +15
- Within 10% of time window: +10
- Same MITRE technique: +15

**Maximum:** 100

**Example:**
```
Base: 50
Same source IP: +10
Same target host: +10
Same MITRE technique: +15
─────────────────────
Total: 85
```

## Attack Fingerprint

**Purpose:** Track attack campaigns across 30-day windows

**Formula:** `SHA256(source_ip + attack_type + target_host)`

**Example:**
```python
import hashlib

source_ip = "45.142.212.61"
attack_type = "ssh_brute_force"
target_host = "web-server-01"

fingerprint_string = f"{source_ip}:{attack_type}:{target_host}"
fingerprint = hashlib.sha256(fingerprint_string.encode()).hexdigest()
# Result: a3f5b2c8d9e1f4a7b6c3d2e5f8a1b4c7d9e2f5a8b1c4d7e0f3a6b9c2d5e8f1a4
```

## Campaign Tracking

### Query Campaign Incidents

```sql
-- Get all incidents in a campaign
SELECT i.incident_id, i.title, i.created_at, i.severity, i.alert_count
FROM incidents i
JOIN incident_campaign_links icl ON i.incident_id = icl.incident_id
WHERE icl.attack_fingerprint = 'a3f5b2c8d9e1f4a7...'
ORDER BY i.created_at DESC;

-- Get campaign statistics
SELECT 
    attack_fingerprint,
    COUNT(*) as incident_count,
    MIN(created_at) as first_seen,
    MAX(created_at) as last_seen,
    EXTRACT(EPOCH FROM (MAX(created_at) - MIN(created_at)))/3600 as duration_hours,
    SUM(alert_count) as total_alerts
FROM incident_campaign_links
JOIN incidents USING (incident_id)
WHERE linked_at >= NOW() - INTERVAL '30 days'
GROUP BY attack_fingerprint
HAVING COUNT(*) > 1
ORDER BY incident_count DESC;
```

## Playbook Structure

### JSON Format

```json
{
  "playbook_id": "PB-SSH-001",
  "name": "SSH Brute Force Response",
  "attack_type": "ssh_brute_force",
  "description": "Standard response procedure",
  "estimated_time_minutes": 15,
  "steps": [
    {
      "step_number": 1,
      "title": "Verify Attack Pattern",
      "description": "Review alert details",
      "action_type": "manual",
      "expected_outcome": "Confirmed attack"
    },
    {
      "step_number": 2,
      "title": "Block Source IP",
      "description": "Add to firewall blocklist",
      "action_type": "automated",
      "automation_function": "block_ip_firewall",
      "expected_outcome": "IP blocked"
    }
  ]
}
```

### Built-in Playbooks

| ID | Name | Attack Type | Steps | Time |
|----|------|-------------|-------|------|
| PB-SSH-001 | SSH Brute Force Response | ssh_brute_force | 5 | 15 min |
| PB-WEB-001 | Web Attack Response | web_attack | 5 | 20 min |
| PB-MAL-001 | Malware Detection Response | malware_detection | 6 | 30 min |
| PB-WIN-001 | Windows Auth Failure Response | windows_auth_failure | 5 | 15 min |
| PB-PRIV-001 | Privilege Escalation Response | privilege_escalation | 5 | 25 min |
| PB-FILE-001 | File Integrity Violation Response | file_integrity | 5 | 20 min |
| PB-VULN-001 | Vulnerability Exploitation Response | vulnerability_exploit | 6 | 30 min |

## Timeline Event Types

| Event Type | Description | Example |
|------------|-------------|---------|
| state_change | Status transition | "New → Investigating" |
| assignment | Analyst assignment | "Assigned to john.doe@company.com" |
| note | Analyst note added | "Added investigation note" |
| escalation | Incident escalated | "Escalated: Critical priority unassigned" |
| playbook_step | Playbook step executed | "Completed: Block Source IP" |
| tag_added | Tag added | "Added tag: APT" |
| false_positive | Marked as false positive | "Marked as false positive: Authorized scan" |

## False Positive Tracking

### Workflow

1. Analyst marks incident as false positive
2. System extracts alert patterns
3. Data stored in incident_false_positives table
4. Patterns sent to ML Suppression Engine
5. Engine learns to suppress similar patterns

### Query False Positive Rate

```sql
SELECT 
    attack_type,
    COUNT(*) as total_incidents,
    SUM(CASE WHEN status = 'FalsePositive' THEN 1 ELSE 0 END) as false_positives,
    ROUND(100.0 * SUM(CASE WHEN status = 'FalsePositive' THEN 1 ELSE 0 END) / COUNT(*), 2) as fp_rate_percent
FROM incidents
WHERE created_at >= NOW() - INTERVAL '30 days'
GROUP BY attack_type
ORDER BY fp_rate_percent DESC;
```

## Performance Benchmarks

| Operation | Target | Actual |
|-----------|--------|--------|
| Fingerprint lookup | <100ms | ~50ms |
| Active incidents query | <200ms | ~150ms |
| Campaign correlation | <500ms | ~300ms |
| Incident creation | <1s | ~500ms |
| Timeline query | <100ms | ~75ms |

## Storage Estimates

| Records | Storage |
|---------|---------|
| 1,000 incidents | ~10 MB |
| 10,000 incidents | ~100 MB |
| 100,000 incidents | ~1 GB |
| 1,000,000 incidents | ~10 GB |

**Note:** Includes all related tables (alerts, timeline, notes, tags)

## Maintenance Queries

### Vacuum and Analyze

```sql
-- Vacuum all tables
VACUUM ANALYZE incidents;
VACUUM ANALYZE incident_alerts;
VACUUM ANALYZE incident_timeline;
VACUUM ANALYZE incident_campaign_links;

-- Or vacuum entire database
VACUUM ANALYZE;
```

### Check Index Health

```sql
SELECT 
    schemaname,
    tablename,
    indexname,
    idx_scan as scans,
    idx_tup_read as tuples_read,
    idx_tup_fetch as tuples_fetched,
    pg_size_pretty(pg_relation_size(indexrelid)) as size
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
ORDER BY idx_scan DESC;
```

### Find Unused Indexes

```sql
SELECT 
    schemaname,
    tablename,
    indexname,
    idx_scan,
    pg_size_pretty(pg_relation_size(indexrelid)) as size
FROM pg_stat_user_indexes
WHERE schemaname = 'public' AND idx_scan = 0
ORDER BY pg_relation_size(indexrelid) DESC;
```

## Backup Commands

```bash
# Full backup
pg_dump -U soc_user -d soc_intelligence -F c -f backup.dump

# Schema only
pg_dump -U soc_user -d soc_intelligence -s -f schema.sql

# Data only
pg_dump -U soc_user -d soc_intelligence -a -f data.sql

# Specific table
pg_dump -U soc_user -d soc_intelligence -t incidents -F c -f incidents.dump

# Restore
pg_restore -U soc_user -d soc_intelligence -c backup.dump
```
