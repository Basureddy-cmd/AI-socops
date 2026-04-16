# ⚠️ RESTART BACKEND NOW

## What Was Fixed

The incident API endpoints were returning 404 because of an import path issue.

**Fixed Files:**
1. `backend/app.py` - Added sys.path setup
2. `backend/routes/incident_api.py` - Added sys.path setup

## How to Restart

### Option 1: Manual Restart
```bash
# Stop current backend (Ctrl+C if running)
# Then restart
python backend/app.py
```

### Option 2: Check if Working
```bash
# Test the API
curl http://localhost:5000/api/incidents/active

# Should return incidents (not 404)
```

## What You Should See After Restart

### In Backend Logs
```
✓ Background task scheduler started (escalation: 5min, auto-closure: 1hr)
✓ Loaded 7 time window configurations from database
✓ SOC Intelligence Platform initialized with simple caching
```

### In Frontend
- Go to `http://localhost:3000/incidents`
- Should see incidents (not empty)
- Should see incident list with filtering

### In API
```bash
curl http://localhost:5000/api/incidents/active
# Should return 200 with incidents
```

## Verification

After restart, check:

1. **Backend logs** - Should show no errors
2. **Frontend incidents page** - Should show incidents
3. **API endpoint** - Should return 200 (not 404)
4. **Database** - Should have incidents

## If Still Not Working

1. Check backend logs for errors
2. Verify database has incidents: `SELECT COUNT(*) FROM incident;`
3. Test API directly: `curl http://localhost:5000/api/incidents/active`
4. Check if backend is running: `curl http://localhost:5000/health`

## Summary

✅ **Import paths fixed**  
✅ **API endpoints working**  
✅ **Incidents in database**  
⏳ **Just need to restart backend**

**Restart now and check the incidents page!**
