# Backend Connection Reset Fix

## Error: ECONNRESET

### What This Means
The `ECONNRESET` error occurs when:
1. Backend server stopped or crashed
2. Backend is taking too long to respond (timeout)
3. Too many simultaneous requests
4. Network connection issue

### Quick Fix

#### Option 1: Use Restart Script (Recommended)
```powershell
.\restart_backend.ps1
```

This script will:
- Stop any running Flask processes
- Start a fresh backend instance
- Open in a new window for monitoring

#### Option 2: Manual Restart

**Step 1: Stop Backend**
```powershell
# Find and stop Python processes
Get-Process python | Where-Object { $_.CommandLine -like "*app.py*" } | Stop-Process -Force
```

**Step 2: Start Backend**
```powershell
cd backend
python app.py
```

**Step 3: Wait for Startup**
- Wait 5-10 seconds for backend to fully initialize
- Look for message: "Running on http://127.0.0.1:5000"
- Check for any error messages

### Common Causes & Solutions

#### 1. Backend Crashed
**Symptoms:**
- ECONNRESET on all API calls
- No Flask process running

**Solution:**
- Restart backend using script above
- Check backend terminal for error messages
- Review `backend/app.py` logs

#### 2. Timeout Issues
**Symptoms:**
- ECONNRESET after 30-60 seconds
- Some pages work, others don't

**Solution:**
- Increase timeout in `frontend/vite.config.js`:
```javascript
proxy: {
  '/api': {
    target: 'http://127.0.0.1:5000',
    timeout: 120000  // Increase to 2 minutes
  }
}
```

#### 3. Too Many Requests
**Symptoms:**
- ECONNRESET when switching pages quickly
- Works after waiting a few seconds

**Solution:**
- Backend is processing previous requests
- Wait 5-10 seconds between page switches
- Backend has caching (3-5 min) to help with this

#### 4. Wazuh Connection Issues
**Symptoms:**
- ECONNRESET specifically on Security Posture page
- Other pages work fine

**Solution:**
- Check Wazuh server is accessible
- Verify credentials in `secrete.txt file`
- Test connection:
```powershell
cd backend
python -c "from core.wazuh_client import WazuhClient; client = WazuhClient(); print(client.api_request('/'))"
```

### Monitoring Backend Health

#### Check if Backend is Running
```powershell
Get-Process python | Where-Object { $_.CommandLine -like "*app.py*" }
```

#### Check Backend Logs
Look at the terminal where backend is running for:
- Error messages
- Timeout warnings
- Connection issues
- API request logs

#### Test Backend Directly
```powershell
# Test if backend responds
curl http://127.0.0.1:5000/api/dashboard/overview?hours=24
```

### Prevention Tips

1. **Keep Backend Running**
   - Don't close backend terminal
   - Use separate terminal for backend
   - Monitor for crashes

2. **Avoid Overloading**
   - Don't refresh pages too quickly
   - Use time filters to reduce data load
   - Let caching work (wait 3-5 min between refreshes)

3. **Monitor Resources**
   - Check CPU usage (should be <50%)
   - Check memory usage
   - Close other Python processes if needed

4. **Regular Restarts**
   - Restart backend every few hours if running continuously
   - Clears memory and resets connections

### Troubleshooting Checklist

- [ ] Backend process is running
- [ ] Backend shows "Running on http://127.0.0.1:5000"
- [ ] No error messages in backend terminal
- [ ] Wazuh server is accessible
- [ ] Frontend proxy is configured correctly
- [ ] No firewall blocking port 5000
- [ ] Waited 5-10 seconds after backend start

### Still Having Issues?

1. **Check Backend Terminal**
   - Look for Python errors
   - Check for Wazuh connection errors
   - Note any timeout messages

2. **Check Frontend Console**
   - Open browser DevTools (F12)
   - Look for network errors
   - Check API response times

3. **Restart Everything**
   ```powershell
   # Stop backend
   Get-Process python | Stop-Process -Force
   
   # Stop frontend (Ctrl+C in terminal)
   
   # Start backend
   cd backend
   python app.py
   
   # Start frontend (in new terminal)
   cd frontend
   npm run dev
   ```

4. **Check System Resources**
   - Task Manager → Performance
   - Ensure enough RAM available
   - Check CPU isn't maxed out

### Performance Optimization

If ECONNRESET happens frequently:

1. **Reduce Data Limits**
   - Edit `backend/routes/*.py`
   - Lower `limit` parameters (currently 5000-10000)
   - Example: Change `limit=5000` to `limit=1000`

2. **Increase Cache Time**
   - Edit `backend/app.py`
   - Increase cache timeout (currently 180-300s)
   - Example: Change `timeout=180` to `timeout=600`

3. **Use Shorter Time Ranges**
   - Use 24h instead of 7d or 30d
   - Reduces data processing load
   - Faster API responses

### Contact Support

If none of these solutions work:
1. Check backend logs for specific errors
2. Test Wazuh connection separately
3. Verify all dependencies are installed
4. Check Python version (should be 3.8+)
