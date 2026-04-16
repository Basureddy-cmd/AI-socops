# ⚠️ CRITICAL: RESTART BACKEND NOW

## Status
- ✅ Code fixes applied
- ✅ Import paths fixed
- ❌ Backend NOT restarted yet (still running old code)
- ❌ Frontend still getting 404 errors

## Why You're Still Getting 404

Your backend is **still running the OLD code** that has the import errors. The fixes are in the files, but the running process hasn't been restarted.

## How to Fix (3 Steps)

### Step 1: Stop the Backend
Find the terminal where backend is running and press:
```
Ctrl+C
```

Wait for it to stop completely (you should see "Shutdown complete" or similar).

### Step 2: Wait 2 Seconds
Just wait a moment for the port to be released.

### Step 3: Restart the Backend
```bash
python backend/app.py
```

You should see:
```
✓ Background task scheduler started (escalation: 5min, auto-closure: 1hr)
✓ Loaded 7 time window configurations from database
✓ SOC Intelligence Platform initialized with simple caching
```

## Verify It's Working

### Check 1: Backend Health
```bash
curl http://localhost:5000/health
```
Should return: `{"status": "healthy", "service": "SOC Intelligence Platform"}`

### Check 2: Incidents API
```bash
curl http://localhost:5000/api/incidents/active
```
Should return: `{"success": true, "incidents": [...], "pagination": {...}}`

### Check 3: Frontend
- Refresh the page: `http://localhost:3000/incidents`
- Should show incidents (not empty)
- Should NOT show 404 errors in console

## If Still Getting 404

1. **Verify backend is running:**
   ```bash
   curl http://localhost:5000/health
   ```
   If this fails, backend is not running.

2. **Check backend logs for errors:**
   Look at the terminal where backend is running for any error messages.

3. **Verify the fixes are in place:**
   - Check `backend/app.py` line 15 has `sys.path.insert(0, ...)`
   - Check `backend/routes/incident_api.py` line 15 has `sys.path.insert(0, ...)`

4. **Try restarting again:**
   - Stop backend (Ctrl+C)
   - Wait 3 seconds
   - Start backend again

## What Changed

### File 1: backend/app.py
Added at line 15:
```python
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
```

### File 2: backend/routes/incident_api.py
Added at lines 12-15:
```python
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
```

## Summary

✅ Code fixes applied  
✅ Import paths fixed  
⏳ **Just need to restart backend**  

**Do it now:**
1. Stop backend (Ctrl+C)
2. Wait 2 seconds
3. Start backend (`python backend/app.py`)
4. Refresh frontend page
5. Check incidents page

**That's it!**
