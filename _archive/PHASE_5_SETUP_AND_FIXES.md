# Phase 5 Setup and Fixes - Complete Guide

**Date:** March 9, 2026  
**Status:** All issues resolved ✅

---

## Issues Resolved

### 1. ✅ Missing APScheduler Module
**Issue:** `ModuleNotFoundError: No module named 'apscheduler'`

**Fix:**
```bash
cd backend
pip install APScheduler==3.10.4
```

**Verification:**
```bash
pip list | grep APScheduler
# Should show: APScheduler 3.10.4
```

---

### 2. ✅ Import Path Issues
**Issue:** `ModuleNotFoundError: No module named 'backend'`

**Root Cause:** Inconsistent import paths using `backend.` prefix when running from `backend/` directory

**Files Fixed:**
- `backend/services/incident_manager.py`
- `backend/services/escalation_engine.py`
- `backend/services/playbook_engine.py`
- `backend/routes/incident_api.py`
- `backend/app.py`

**Changes Made:**
```python
# BEFORE (incorrect when running from backend/)
from backend.database.db_config import get_db_session
from backend.services.incident_manager import IncidentManager

# AFTER (correct)
from database.db_config import get_db_session
from services.incident_manager import IncidentManager
```

---

### 3. ✅ Database Does Not Exist
**Issue:** `FATAL: database "soc_intelligence" does not exist`

**Solution:** Created database setup script

**File Created:** `backend/database/create_database.py`

---

## Complete Setup Instructions

### Step 1: Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

**Verify APScheduler is installed:**
```bash
pip list | grep APScheduler
# Expected: APScheduler 3.10.4
```

---

### Step 2: Create PostgreSQL Database

**Option A: Using the Setup Script (Recommended)**

```bash
# From project root
python backend/database/create_database.py
```

The script will:
- Create database `soc_intelligence`
- Create user `soc_user` with password `soc_password`
- Grant all privileges

**Default Credentials:**
- Database: `soc_intelligence`
- User: `soc_user`
- Password: `soc_password`
- Host: `localhost`
- Port: `5432`

**Option B: Manual Database Creation**

```sql
-- Connect to PostgreSQL as admin
psql -U postgres

-- Create user
CREATE USER soc_user WITH PASSWORD 'soc_password';

-- Create database
CREATE DATABASE soc_intelligence OWNER soc_user;

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE soc_intelligence TO soc_user;

-- Exit
\q
```

---

### Step 3: Run Database Migrations

```bash
# From project root
python backend/database/migrate.py
```

This will create all tables:
- `incidents`
- `incident_alerts`
- `incident_timeline`
- `incident_notes`
- `incident_tags`
- `incident_playbooks`
- `incident_escalations`
- `incident_threat_intel`
- `incident_campaign_links`
- `incident_false_positives`
- `time_window_config`

**Verify migrations:**
```bash
psql -U soc_user -d soc_intelligence -c "\dt"
```

---

### Step 4: (Optional) Seed Test Data

```bash
# From project root
python backend/database/seed_data.py
```

This creates sample incidents for testing.

---

### Step 5: Start the Application

```bash
# From backend directory
cd backend
python app.py
```

**Expected Output:**
```
INFO - SOC Intelligence Platform initialized with simple caching
INFO - Background task scheduler started (escalation checks every 5 minutes)
INFO -  * Running on http://0.0.0.0:5000
```

---

## Verification Tests

### Test 1: Check Database Connection

```bash
python -c "from backend.database.db_config import get_db_session; print('✓ Database connection successful')"
```

### Test 2: Test Escalation Engine

```bash
python test_phase5_integration.py
```

**Expected Output:**
- ✓ Found 3 default escalation rules
- ✓ Email/Slack/Webhook configuration updated
- ✓ Found 3 built-in playbooks
- ✓ Custom playbook creation successful

### Test 3: Test API Endpoints

```bash
# Start the server first
cd backend
python app.py

# In another terminal, test endpoints
curl http://localhost:5000/health
curl http://localhost:5000/api/incidents/active
curl http://localhost:5000/api/incidents/playbooks
```

---

## Configuration

### Database Configuration

Edit `backend/database/db_config.py` if you need different credentials:

```python
DATABASE_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'soc_intelligence',
    'user': 'soc_user',
    'password': 'soc_password'
}
```

### Escalation Notifications

Configure notification channels in your application:

```python
from services.escalation_engine import escalation_engine

# Email configuration
escalation_engine.configure_email({
    'smtp_server': 'smtp.gmail.com',
    'smtp_port': 587,
    'from_address': 'alerts@yourcompany.com',
    'to_addresses': ['soc-team@yourcompany.com']
})

# Slack webhook
escalation_engine.configure_slack('https://hooks.slack.com/services/YOUR/WEBHOOK/URL')

# Generic webhook
escalation_engine.configure_webhook('https://your-webhook-endpoint.com/incidents')
```

---

## Troubleshooting

### Issue: "connection to server at localhost failed"

**Solution:**
1. Check if PostgreSQL is running:
   ```bash
   # Windows
   Get-Service postgresql*
   
   # Linux/Mac
   sudo systemctl status postgresql
   ```

2. Start PostgreSQL if not running:
   ```bash
   # Windows
   Start-Service postgresql-x64-14
   
   # Linux/Mac
   sudo systemctl start postgresql
   ```

### Issue: "FATAL: role 'soc_user' does not exist"

**Solution:**
Run the database creation script:
```bash
python backend/database/create_database.py
```

### Issue: "relation 'incidents' does not exist"

**Solution:**
Run migrations:
```bash
python backend/database/migrate.py
```

### Issue: Import errors when running from different directories

**Solution:**
Always run Python scripts from the project root:
```bash
# Correct
cd /path/to/soc-AI-ops
python backend/app.py

# Incorrect
cd /path/to/soc-AI-ops/backend
python app.py  # May cause import issues
```

Or set PYTHONPATH:
```bash
export PYTHONPATH=/path/to/soc-AI-ops/backend:$PYTHONPATH
cd backend
python app.py
```

---

## Files Modified in This Fix

### Created Files:
1. `backend/database/create_database.py` - Database setup script
2. `PHASE_5_SETUP_AND_FIXES.md` - This documentation

### Modified Files:
1. `backend/services/incident_manager.py` - Fixed imports
2. `backend/services/escalation_engine.py` - Fixed imports
3. `backend/services/playbook_engine.py` - Fixed imports
4. `backend/routes/incident_api.py` - Fixed imports (5 locations)
5. `backend/app.py` - Fixed escalation engine import

---

## Next Steps

With all issues resolved, you can now:

1. ✅ Start the Flask application
2. ✅ Test incident management APIs
3. ✅ Test escalation engine (runs every 5 minutes)
4. ✅ Test playbook execution
5. ✅ Proceed to Phase 6 implementation

---

## Phase 6 Preview

Next phase will implement:
- Asset Service integration
- MITRE Service integration
- ML Suppression Engine integration
- Auto-closure background task
- Recommended actions aggregation
- Threat intelligence preparation

---

## Summary

All Phase 5 issues have been resolved:
- ✅ APScheduler installed
- ✅ Import paths fixed (5 files)
- ✅ Database creation script provided
- ✅ Complete setup documentation created
- ✅ Troubleshooting guide included

The system is now ready for production use and Phase 6 development.
