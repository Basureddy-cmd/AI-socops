# Database Setup Guide - Incident Management System

## Overview

This guide walks you through setting up the PostgreSQL database for the SOC Intelligence Platform's Incident Management System. The database schema includes 10 tables designed for high-volume SOC operations (1000+ alerts/minute).

## Quick Setup (Automated)

```bash
# 1. Install dependencies
cd backend
pip install -r requirements.txt

# 2. Create PostgreSQL database (see below)

# 3. Run automated setup
python -m database.setup_database
```

## Detailed Setup Instructions

### Step 1: Install PostgreSQL

#### Ubuntu/Debian
```bash
sudo apt-get update
sudo apt-get install postgresql postgresql-contrib
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

#### macOS
```bash
brew install postgresql
brew services start postgresql
```

#### Windows
1. Download PostgreSQL installer from https://www.postgresql.org/download/windows/
2. Run installer and follow setup wizard
3. Remember the password you set for the postgres user

### Step 2: Create Database and User

```bash
# Connect to PostgreSQL as postgres user
sudo -u postgres psql

# Or on Windows/macOS:
psql -U postgres
```

Then run these SQL commands:

```sql
-- Create database
CREATE DATABASE soc_intelligence;

-- Create user
CREATE USER soc_user WITH PASSWORD 'soc_password';

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE soc_intelligence TO soc_user;

-- Exit
\q
```

**Security Note:** Change 'soc_password' to a strong password in production!

### Step 3: Configure Database Connection

Set the DATABASE_URL environment variable (optional):

#### Linux/macOS
```bash
export DATABASE_URL="postgresql://soc_user:soc_password@localhost:5432/soc_intelligence"
```

#### Windows (PowerShell)
```powershell
$env:DATABASE_URL="postgresql://soc_user:soc_password@localhost:5432/soc_intelligence"
```

#### Windows (Command Prompt)
```cmd
set DATABASE_URL=postgresql://soc_user:soc_password@localhost:5432/soc_intelligence
```

Or create a `.env` file in the backend directory:
```
DATABASE_URL=postgresql://soc_user:soc_password@localhost:5432/soc_intelligence
```

### Step 4: Install Python Dependencies

```bash
cd backend
pip install -r requirements.txt
```

This installs:
- SQLAlchemy 2.0.23 (ORM)
- psycopg2-binary 2.9.9 (PostgreSQL adapter)

### Step 5: Run Migrations

```bash
# Run all migrations
python -m database.migrate migrate

# Check status
python -m database.migrate status
```

Expected output:
```
Starting database migration...
Migrations tracking table ready
Found 1 pending migration(s)
Applying migration: 001_create_incident_tables.sql
✓ Successfully applied: 001_create_incident_tables.sql
✓ Migration complete! Applied 1 migration(s)
```

### Step 6: Seed Initial Data

```bash
python -m database.seed_data
```

This creates 7 built-in response playbooks:
- SSH Brute Force Response
- Web Attack Response
- Malware Detection Response
- Windows Authentication Failure Response
- Privilege Escalation Response
- File Integrity Violation Response
- Vulnerability Exploitation Response

### Step 7: Verify Setup

```bash
# Connect to database
psql -U soc_user -d soc_intelligence

# List tables
\dt

# Check incidents table structure
\d incidents

# Check playbooks
SELECT playbook_id, name, attack_type FROM incident_playbooks;

# Exit
\q
```

## Database Schema

### 10 Tables Created

1. **incidents** - Primary incident data (lifecycle, severity, risk scoring)
2. **incident_alerts** - Links incidents to alerts
3. **incident_timeline** - Audit trail for all activities
4. **incident_notes** - Analyst notes and comments
5. **incident_tags** - Incident categorization
6. **incident_playbooks** - Response playbooks
7. **incident_escalations** - Escalation tracking
8. **incident_threat_intel** - Threat intelligence enrichment
9. **incident_campaign_links** - Campaign tracking (30-day correlation)
10. **incident_false_positives** - False positive tracking for ML

### Critical Indexes

Performance-optimized indexes for 1000+ alerts/minute:
- `idx_incidents_attack_fingerprint` - Campaign lookups (<100ms)
- `idx_incidents_risk_score` - Priority sorting
- `idx_incidents_status` - Active incident queries
- `idx_incidents_created_at` - Time-based queries
- `idx_incidents_assigned_to` - Analyst workload

## Verification

### Check Database Connection

```python
from database.db_config import get_db_session
from database.models import Incident, IncidentPlaybook

db = get_db_session()

# Count records
incident_count = db.query(Incident).count()
playbook_count = db.query(IncidentPlaybook).count()

print(f"Incidents: {incident_count}")
print(f"Playbooks: {playbook_count}")

db.close()
```

### Test Query

```sql
-- Get all playbooks
SELECT playbook_id, name, attack_type, estimated_time_minutes 
FROM incident_playbooks 
WHERE is_active = TRUE;

-- Check table sizes
SELECT 
    tablename,
    pg_size_pretty(pg_total_relation_size('public.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size('public.'||tablename) DESC;
```

## Troubleshooting

### Issue: "psql: command not found"

**Solution:** PostgreSQL is not installed or not in PATH
- Ubuntu/Debian: `sudo apt-get install postgresql`
- macOS: `brew install postgresql`
- Windows: Add PostgreSQL bin directory to PATH

### Issue: "FATAL: password authentication failed"

**Solution:** Check credentials
1. Verify username and password in DATABASE_URL
2. Check pg_hba.conf authentication settings
3. Try connecting manually: `psql -U soc_user -d soc_intelligence`

### Issue: "database 'soc_intelligence' does not exist"

**Solution:** Create the database
```bash
sudo -u postgres psql
CREATE DATABASE soc_intelligence;
\q
```

### Issue: "ImportError: No module named 'sqlalchemy'"

**Solution:** Install dependencies
```bash
pip install -r requirements.txt
```

### Issue: Migration fails with "relation already exists"

**Solution:** Drop and recreate tables
```bash
psql -U soc_user -d soc_intelligence
DROP TABLE incidents CASCADE;
\q
python -m database.migrate migrate
```

### Issue: "peer authentication failed"

**Solution:** Edit pg_hba.conf to use md5 authentication
```bash
sudo nano /etc/postgresql/*/main/pg_hba.conf

# Change this line:
local   all             all                                     peer

# To:
local   all             all                                     md5

# Restart PostgreSQL
sudo systemctl restart postgresql
```

## Production Deployment

### Security Checklist

- [ ] Use strong database password
- [ ] Store DATABASE_URL in environment variables (not in code)
- [ ] Enable SSL for database connections
- [ ] Restrict PostgreSQL to trusted networks
- [ ] Enable PostgreSQL audit logging
- [ ] Set up regular backups
- [ ] Use connection pooling (already configured in db_config.py)

### Performance Tuning

Edit postgresql.conf:
```ini
# Memory settings (adjust based on available RAM)
shared_buffers = 256MB
effective_cache_size = 1GB
work_mem = 16MB
maintenance_work_mem = 128MB

# Connection settings
max_connections = 100

# Query planner
random_page_cost = 1.1  # For SSD storage
```

### Backup Strategy

```bash
# Daily backup script
#!/bin/bash
BACKUP_DIR="/var/backups/soc_intelligence"
DATE=$(date +%Y%m%d_%H%M%S)

pg_dump -U soc_user -d soc_intelligence -F c -f "$BACKUP_DIR/soc_backup_$DATE.dump"

# Keep only last 7 days
find $BACKUP_DIR -name "soc_backup_*.dump" -mtime +7 -delete
```

### Monitoring

```sql
-- Check active connections
SELECT count(*) FROM pg_stat_activity WHERE datname = 'soc_intelligence';

-- Check table sizes
SELECT 
    tablename,
    pg_size_pretty(pg_total_relation_size('public.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size('public.'||tablename) DESC;

-- Check index usage
SELECT 
    indexname,
    idx_scan as scans,
    idx_tup_read as tuples_read
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
ORDER BY idx_scan DESC;
```

## Next Steps

After database setup is complete:

1. **Start Backend:** `python app.py`
2. **Implement Incident Manager:** Task 2.2 (Create IncidentManager service)
3. **Integrate with Correlation Engine:** Task 1.5 (Update correlation engine)
4. **Create API Endpoints:** Task 3.1 (Implement REST API)

## Resources

- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Database Schema Details](backend/database/README.md)
- [Incident Management Design](.kiro/specs/incident-management/design.md)

## Support

For issues or questions:
1. Check troubleshooting section above
2. Review database logs: `sudo tail -f /var/log/postgresql/postgresql-*.log`
3. Test connection: `psql -U soc_user -d soc_intelligence`
4. Verify migrations: `python -m database.migrate status`
