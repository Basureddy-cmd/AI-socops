# Incident Management Database Schema

## Overview

This directory contains the database schema, migrations, and models for the SOC Intelligence Platform's Incident Management System. The schema is designed to support high-volume SOC operations with 1000+ alerts per minute and <5 second correlation latency.

## Architecture

### Database: PostgreSQL
- **Why PostgreSQL?** ACID compliance, JSONB support, array types, excellent indexing, proven at scale
- **Performance Target:** <5 second correlation latency at 1000+ alerts/minute
- **Storage Estimate:** ~100MB per 10,000 incidents with full timeline/notes

### 10 Tables

1. **incidents** - Primary incident data with lifecycle management
2. **incident_alerts** - Links incidents to alerts (many-to-many)
3. **incident_timeline** - Audit trail for all incident activities
4. **incident_notes** - Analyst notes and comments
5. **incident_tags** - Incident categorization and tagging
6. **incident_playbooks** - Response playbooks for common attack types
7. **incident_escalations** - Escalation tracking and history
8. **incident_threat_intel** - Threat intelligence enrichment
9. **incident_campaign_links** - Campaign tracking across 30-day windows
10. **incident_false_positives** - False positive tracking for ML learning

## Quick Start

### Prerequisites

```bash
# Install PostgreSQL (if not already installed)
# Ubuntu/Debian
sudo apt-get install postgresql postgresql-contrib

# macOS
brew install postgresql

# Windows
# Download from https://www.postgresql.org/download/windows/
```

### Database Setup

```bash
# 1. Create database and user
sudo -u postgres psql
CREATE DATABASE soc_intelligence;
CREATE USER soc_user WITH PASSWORD 'soc_password';
GRANT ALL PRIVILEGES ON DATABASE soc_intelligence TO soc_user;
\q

# 2. Set environment variable (optional)
export DATABASE_URL="postgresql://soc_user:soc_password@localhost:5432/soc_intelligence"

# 3. Install Python dependencies
pip install sqlalchemy psycopg2-binary

# 4. Run migrations
cd backend
python -m database.migrate migrate

# 5. Seed initial data (playbooks)
python -m database.seed_data
```

### Verify Installation

```bash
# Check migration status
python -m database.migrate status

# Connect to database
psql -U soc_user -d soc_intelligence

# List tables
\dt

# Check incidents table structure
\d incidents
```

## Schema Details

### Primary Table: incidents

**Purpose:** Core incident data with lifecycle management

**Key Fields:**
- `incident_id` (PK): Format INC-YYYY-NNNNNN (e.g., INC-2026-000012)
- `attack_fingerprint`: SHA256 hash for campaign tracking
- `risk_score`: Unified risk score (0-100)
  - Formula: 40% alert_risk + 25% asset_criticality + 20% threat_intel + 15% attack_pattern
- `confidence_score`: Correlation confidence (0-100)
- `status`: New → Investigating → Resolved/FalsePositive → Closed

**Critical Indexes:**
- `idx_incidents_attack_fingerprint` - Fast campaign lookups (<100ms)
- `idx_incidents_risk_score` - Priority sorting
- `idx_incidents_status` - Active incident queries
- `idx_incidents_created_at` - Time-based queries
- `idx_incidents_assigned_to` - Analyst workload queries

### Campaign Tracking: incident_campaign_links

**Purpose:** Track attack campaigns across 30-day correlation memory

**How It Works:**
1. Generate attack fingerprint: `SHA256(source_ip + attack_type + target_host)`
2. Check for existing incidents with same fingerprint within 30 days
3. Link related incidents for campaign analysis
4. Track campaign metrics: duration, frequency, persistence

**Performance:** <100ms fingerprint lookup with composite index

### False Positive Learning: incident_false_positives

**Purpose:** Feed false positive data to ML Suppression Engine

**Workflow:**
1. Analyst marks incident as false positive
2. System extracts alert patterns
3. Data sent to ML Suppression Engine
4. Engine learns to suppress similar patterns

## Usage Examples

### Using SQLAlchemy Models

```python
from database.db_config import get_db_session
from database.models import Incident, IncidentAlert, IncidentTimeline

# Get database session
db = get_db_session()

# Create incident
incident = Incident(
    incident_id='INC-2026-000001',
    title='SSH Brute Force from 45.142.212.61',
    attack_type='ssh_brute_force',
    attack_fingerprint='a3f5b2c8d9e1f4a7b6c3d2e5f8a1b4c7',
    severity='High',
    priority='High',
    confidence_score=85,
    risk_score=78,
    status='New',
    mitre_techniques=['T1110.001'],
    mitre_tactics=['Credential Access'],
    first_alert_at=datetime.utcnow(),
    last_alert_at=datetime.utcnow(),
    alert_count=15
)

db.add(incident)
db.commit()

# Query active incidents
active_incidents = db.query(Incident).filter(
    Incident.status.in_(['New', 'Investigating'])
).order_by(Incident.risk_score.desc()).all()

# Get campaign incidents
campaign_incidents = db.query(Incident).join(
    IncidentCampaignLink
).filter(
    IncidentCampaignLink.attack_fingerprint == 'a3f5b2c8...'
).all()

db.close()
```

### Raw SQL Queries

```sql
-- Get top 10 highest risk active incidents
SELECT incident_id, title, risk_score, severity, priority, status
FROM incidents
WHERE status IN ('New', 'Investigating')
ORDER BY risk_score DESC
LIMIT 10;

-- Get campaign statistics
SELECT 
    attack_fingerprint,
    COUNT(*) as incident_count,
    MIN(created_at) as first_seen,
    MAX(created_at) as last_seen,
    EXTRACT(EPOCH FROM (MAX(created_at) - MIN(created_at)))/3600 as duration_hours
FROM incident_campaign_links
JOIN incidents USING (incident_id)
GROUP BY attack_fingerprint
HAVING COUNT(*) > 1
ORDER BY incident_count DESC;

-- Get analyst workload
SELECT 
    assigned_to,
    COUNT(*) as active_incidents,
    AVG(risk_score) as avg_risk_score
FROM incidents
WHERE status IN ('New', 'Investigating')
GROUP BY assigned_to
ORDER BY active_incidents DESC;

-- Get false positive rate by attack type
SELECT 
    attack_type,
    COUNT(*) as total_incidents,
    SUM(CASE WHEN status = 'FalsePositive' THEN 1 ELSE 0 END) as false_positives,
    ROUND(100.0 * SUM(CASE WHEN status = 'FalsePositive' THEN 1 ELSE 0 END) / COUNT(*), 2) as fp_rate
FROM incidents
GROUP BY attack_type
ORDER BY fp_rate DESC;
```

## Migration Management

### Commands

```bash
# Run all pending migrations
python -m database.migrate migrate

# Check migration status
python -m database.migrate status

# Use custom database URL
python -m database.migrate migrate --database-url "postgresql://user:pass@host:5432/db"
```

### Creating New Migrations

1. Create new SQL file in `migrations/` directory
2. Name format: `NNN_description.sql` (e.g., `002_add_incident_metrics.sql`)
3. Include both schema changes and rollback instructions in comments
4. Run migration: `python -m database.migrate migrate`

### Migration Tracking

Migrations are tracked in the `schema_migrations` table:
- `migration_name`: Filename of migration
- `applied_at`: Timestamp when applied
- `success`: Whether migration succeeded

## Performance Optimization

### Index Strategy

**Critical Indexes (Always Present):**
- Attack fingerprint lookups (campaign tracking)
- Risk score sorting (dashboard queries)
- Status filtering (active incidents)
- Timestamp queries (time-based analysis)

**Composite Indexes (For Complex Queries):**
```sql
-- Active incidents with priority sorting
CREATE INDEX idx_incidents_active ON incidents(status, priority, risk_score DESC) 
WHERE status IN ('New', 'Investigating');

-- Recent campaign lookups
CREATE INDEX idx_campaign_recent ON incident_campaign_links(attack_fingerprint, linked_at DESC);
```

### Query Optimization Tips

1. **Use indexes:** Always filter on indexed columns first
2. **Limit results:** Use LIMIT for large result sets
3. **Avoid SELECT *:** Only select needed columns
4. **Use EXPLAIN:** Analyze query plans for slow queries
5. **Batch operations:** Use bulk inserts for multiple records

### Performance Monitoring

```sql
-- Check index usage
SELECT 
    schemaname,
    tablename,
    indexname,
    idx_scan as index_scans,
    idx_tup_read as tuples_read,
    idx_tup_fetch as tuples_fetched
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
ORDER BY idx_scan DESC;

-- Find slow queries (requires pg_stat_statements extension)
SELECT 
    query,
    calls,
    total_time,
    mean_time,
    max_time
FROM pg_stat_statements
ORDER BY mean_time DESC
LIMIT 10;
```

## Backup and Recovery

### Backup

```bash
# Full database backup
pg_dump -U soc_user -d soc_intelligence -F c -f soc_backup_$(date +%Y%m%d).dump

# Schema only
pg_dump -U soc_user -d soc_intelligence -s -f schema_backup.sql

# Data only
pg_dump -U soc_user -d soc_intelligence -a -f data_backup.sql
```

### Restore

```bash
# Restore from custom format
pg_restore -U soc_user -d soc_intelligence -c soc_backup_20260115.dump

# Restore from SQL
psql -U soc_user -d soc_intelligence -f schema_backup.sql
```

## Troubleshooting

### Connection Issues

```bash
# Check PostgreSQL is running
sudo systemctl status postgresql

# Check connection
psql -U soc_user -d soc_intelligence -c "SELECT 1"

# Check pg_hba.conf for authentication settings
sudo cat /etc/postgresql/*/main/pg_hba.conf
```

### Migration Failures

```bash
# Check migration status
python -m database.migrate status

# Manual rollback (if needed)
psql -U soc_user -d soc_intelligence
DROP TABLE incidents CASCADE;
\q

# Re-run migrations
python -m database.migrate migrate
```

### Performance Issues

```sql
-- Check table sizes
SELECT 
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Vacuum and analyze
VACUUM ANALYZE incidents;
VACUUM ANALYZE incident_alerts;
```

## Security Considerations

1. **Database User:** Use dedicated user with minimal privileges
2. **Password:** Use strong passwords, store in environment variables
3. **Network:** Restrict PostgreSQL to localhost or trusted networks
4. **SSL:** Enable SSL for production deployments
5. **Backups:** Encrypt backup files
6. **Audit:** Enable PostgreSQL audit logging for compliance

## References

- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Incident Management Design Document](../../.kiro/specs/incident-management/design.md)
- [Requirements Document](../../.kiro/specs/incident-management/requirements.md)
