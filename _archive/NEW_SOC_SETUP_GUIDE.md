# 🚀 New SOC Platform - Wazuh Integration Setup Guide

## 📋 **Quick Setup Steps**

### **1. Shutdown Current SOC Platform**
```bash
# Stop current SOC backend (adjust command based on how you're running it)
pkill -f "python.*app.py"
# or
sudo systemctl stop soc-platform
# or 
docker stop soc-platform-container
```

### **2. Start New SOC Platform**
```bash
# Run the new SOC integration API
python3 new_soc_wazuh_integration.py

# You should see:
# 🚀 Starting New SOC Platform - Wazuh Integration API
# 📡 Webhook URL: http://localhost:5001/api/wazuh/webhook
# 🔑 API Key: your-new-soc-api-key
# 📊 Min Rule Level: 7
# 💾 Alert Storage: wazuh_alerts
```

### **3. Update Wazuh Configuration**
```bash
# On Wazuh server, edit ossec.conf
sudo nano /var/ossec/etc/ossec.conf

# Find the integration section and update:
<integration>
  <name>custom-w2soc</name>
  <hook_url>http://YOUR_NEW_SOC_IP:5001/api/wazuh/webhook</hook_url>
  <api_key>your-new-soc-api-key</api_key>
  <level>7</level>
  <alert_format>json</alert_format>
</integration>

# Restart Wazuh Manager
sudo systemctl restart wazuh-manager
```

### **4. Test Integration**
```bash
# Run the test script
python3 test_new_soc_integration.py
```

### **5. Monitor Real Alerts**
```bash
# Watch alert files being created
watch -n 2 "ls -la wazuh_alerts/ | tail -10"

# Check integration stats
curl http://localhost:5001/api/wazuh/stats

# View latest alerts
ls -la wazuh_alerts/*.json | tail -5
```

## 🔧 **Configuration Details**

### **New SOC Platform Endpoints:**
- **Webhook**: `http://YOUR_IP:5001/api/wazuh/webhook`
- **Test**: `http://YOUR_IP:5001/api/wazuh/test`
- **Stats**: `http://YOUR_IP:5001/api/wazuh/stats`
- **Health**: `http://YOUR_IP:5001/health`

### **API Key Configuration:**
```python
# In new_soc_wazuh_integration.py, line 15:
API_KEY = "your-new-soc-api-key-here"  # Change this!
```

### **Alert Storage:**
- **Directory**: `wazuh_alerts/`
- **Format**: JSON files named `WAZUH-{rule_id}-{hash}.json`
- **Content**: Processed alert data in your SOC format

## 📊 **What Happens When Alert Arrives**

```
1. Wazuh Manager → Generates Alert
2. custom-w2soc script → Sends to your new SOC webhook
3. New SOC API → Processes alert
4. Alert Storage → Saves to wazuh_alerts/ directory
5. Your SOC → Can read and process alerts
```

## 🔍 **Monitoring Commands**

### **Check if alerts are flowing:**
```bash
# Count alert files
ls wazuh_alerts/*.json 2>/dev/null | wc -l

# Show latest alert
ls -t wazuh_alerts/*.json | head -1 | xargs cat | jq '.'

# Monitor in real-time
tail -f new_soc_wazuh_integration.log
```

### **Test webhook manually:**
```bash
curl -X POST http://localhost:5001/api/wazuh/webhook \
  -H "X-API-Key: your-new-soc-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "rule": {"id": 5716, "level": 12, "description": "Manual test"},
    "agent": {"id": "001", "name": "test-server"},
    "timestamp": "2026-03-12T13:00:00Z",
    "data": {"srcip": "192.168.1.100"}
  }'
```

## 🔄 **Switching Back to Original SOC**

When you want to switch back:

1. **Stop new SOC platform:**
   ```bash
   pkill -f "new_soc_wazuh_integration.py"
   ```

2. **Update ossec.conf back:**
   ```xml
   <hook_url>http://192.168.3.48:5000/api/wazuh/webhook</hook_url>
   <api_key>your-original-api-key</api_key>
   ```

3. **Restart Wazuh Manager:**
   ```bash
   sudo systemctl restart wazuh-manager
   ```

4. **Start original SOC platform:**
   ```bash
   cd /path/to/original/soc
   python3 backend/app.py
   ```

## ✅ **Success Indicators**

- ✅ New SOC API starts without errors
- ✅ Health check returns 200 OK
- ✅ Test webhook processes alerts successfully
- ✅ Alert files appear in `wazuh_alerts/` directory
- ✅ Integration stats show alerts received
- ✅ Wazuh Manager logs show successful webhook calls

## 🚨 **Troubleshooting**

### **No alerts arriving:**
- Check Wazuh Manager logs: `tail -f /var/ossec/logs/ossec.log`
- Verify ossec.conf integration configuration
- Test webhook manually with curl
- Check firewall/network connectivity

### **API errors:**
- Verify API key matches in both places
- Check new SOC platform logs
- Ensure port 5001 is available
- Test with simple health check first

### **Permission issues:**
- Ensure `wazuh_alerts/` directory is writable
- Check file permissions on integration script
- Verify Python dependencies are installed

This setup allows you to test your new SOC platform with real Wazuh alerts while keeping the original SOC platform ready to switch back anytime!