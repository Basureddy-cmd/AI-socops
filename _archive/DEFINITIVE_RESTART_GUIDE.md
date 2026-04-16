# ⚠️ DEFINITIVE RESTART GUIDE - DO THIS NOW

## Current Status
- ✅ All __init__.py files created
- ✅ Code fixes applied
- ❌ Backend still running OLD process (not restarted properly)
- ❌ Frontend still getting 404 errors

## The Problem
Your backend is still running the OLD code. The __init__.py files were created, but the Python process wasn't fully restarted.

## How to Properly Restart (Windows PowerShell)

### Option 1: Kill Process and Restart (RECOMMENDED)

```powershell
# Step 1: Kill all Python processes
Get-Process python | Stop-Process -Force

# Step 2: Wait 3 seconds
Start-Sleep -Seconds 3

# Step 3: Start backend
python backend/app.py
```

### Option 2: Manual Restart

1. **Find the terminal running backend**
2. **Press Ctrl+C multiple times** (until it fully stops)
3. **Wait 5 seconds**
4. **Run:** `python backend/app.py`

### Option 3: Check if Process is Still Running

```powershell
# Check if Python is still running
Get-Process python

# If it shows processes, kill them
Get-Process python | Stop-Process -Force

# Then restart
python backend/app.py
```

## Verify It's Working

### Test 1: Check Backend Health
```powershell
curl http://localhost:5000/health
```

Should return:
```json
{"status": "healthy", "service": "SOC Intelligence Platform"}
```

### Test 2: Check Incident API
```powershell
curl http://localhost:5000/api/incidents/active
```

Should return:
```json
{
  "success": true,
  "incidents": [...],
  "pagination": {...}
}
```

Status should be **200** (not 404).

### Test 3: Check Frontend
1. Refresh: `http://localhost:3000/incidents`
2. Should show incidents (not empty)
3. Browser console should show NO 404 errors

## Expected Backend Logs After Restart

```
✓ Background task scheduler started (escalation: 5min, auto-closure: 1hr)
✓ Loaded 7 time window configurations from database
✓ SOC Intelligence Platform initialized with simple caching
✓ GET /api/incidents/active - 200 - 0.08s
```

## If Still Getting 404

1. **Verify backend is running:**
   ```powershell
   Get-Process python
   ```
   Should show a Python process.

2. **Check if port 5000 is in use:**
   ```powershell
   netstat -ano | findstr :5000
   ```

3. **Kill any process on port 5000:**
   ```powershell
   # Find PID from above command
   taskkill /PID <PID> /F
   
   # Then restart backend
   python backend/app.py
   ```

4. **Check backend logs for errors:**
   Look at the terminal where backend is running for any error messages.

## Summary

| Step | Status | Action |
|------|--------|--------|
| __init__.py files | ✅ Created | Done |
| Code fixes | ✅ Applied | Done |
| Backend restart | ❌ Needed | **DO THIS NOW** |
| Frontend refresh | ⏳ Pending | After restart |
| Verification | ⏳ Pending | After restart |

## DO THIS NOW

```powershell
# Kill all Python processes
Get-Process python | Stop-Process -Force

# Wait 3 seconds
Start-Sleep -Seconds 3

# Restart backend
python backend/app.py
```

Then refresh the frontend page and check incidents.

**That's it!**
