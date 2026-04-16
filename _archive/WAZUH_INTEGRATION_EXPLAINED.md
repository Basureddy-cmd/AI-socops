# Wazuh Integration Explained

## How We Achieved Wazuh Integration

### Overview
We created a complete integration between Wazuh and your SOC platform that allows Wazuh to automatically send security alerts to your application in real-time.

## 🏗️ Architecture

```
Wazuh Manager → Custom Integration Script → Your SOC Platform API
     ↓                    ↓                        ↓
  Detects Alert    Processes & Enriches      Stores & Displays
```

## 📁 Files Created

### 1. Wazuh Side (Deployed on Wazuh Server)

#### `custom-w2soc` (Integration Configuration)
```bash
#!/bin/sh
# Location: /var/ossec/integrations/custom-w2soc
# Purpose: Configuration file that tells Wazuh how to call our integration

WPYTHON_BIN="framework/python/bin/python3"
SCRIPT_PATH_NAME="$WPYTHON_BIN integrations/custom-w2soc.py"

LOCAL=`dirname $0`;
cd $LOCAL
cd ../
pwd=`pwd`

echo "`date` $0 $1 $2 $3 $4 $5" >> ${pwd}/logs/integrations.log
${SCRIPT_PATH_NAME} $1 $2 $3 $4 $5
```

#### `custom-w2soc.py` (Integration Script)
```python
# Location: /var/ossec/integrations/custom-w2soc.py
# Purpose: Python script that processes Wazuh alerts and sends them to your SOC platform

Key Features:
- Filters alerts by rule level (only sends level 7+ by default)
- Extracts IOCs (IPs, domains, file hashes, etc.)
- Maps Wazuh severity to your platform's severity levels
- Sends alerts via HTTP POST to your webhook endpoint
- Includes HMAC signature for security
```

### 2. SOC Platform Side (Your Application)

#### `backend/routes/wazuh_integration_api.py`
```python
# Webhook endpoint: /api/wazuh/webhook
# Purpose: Receives alerts from Wazuh and processes them

Key Features:
- Verifies HMAC signatures for security
- Converts Wazuh alert format to your platform format
- Stores alerts in your system
- Triggers cache invalidation
- Checks for false positive patterns
- Updates integration statistics
```

## ⚙️ Configuration in Wazuh

### ossec.conf Configuration
```xml
<!-- Added to /var/ossec/etc/ossec.conf -->
<integration>
  <name>custom-w2soc</name>
  <hook_url>http://YOUR_SOC_IP:5000/api/wazuh/webhook</hook_url>
  <api_key>your-new-soc-api-key-here</api_key>
  <level>7</level>
  <alert_format>json</alert_format>
</integration>
```

## 🔄 How It Works

### Step-by-Step Process

1. **Alert Generation**
   - Wazuh detects a security event
   - Creates an alert with rule level, agent info, etc.

2. **Integration Trigger**
   - If alert level ≥ 7, Wazuh calls the integration
   - Passes alert file path, API key, and webhook URL as arguments

3. **Alert Processing**
   - `custom-w2soc.py` reads the alert file
   - Extracts and enriches alert data
   - Generates IOCs (IP addresses, domains, hashes)
   - Maps severity levels

4. **Webhook Delivery**
   - Sends HTTP POST to your SOC platform
   - Includes HMAC signature for authentication
   - Uses JSON format

5. **SOC Platform Processing**
   - Webhook endpoint receives the alert
   - Verifies signature
   - Converts to internal format
   - Stores in alert management system
   - Updates dashboards and statistics

## 🔐 Security Features

### Authentication
- **HMAC-SHA256 Signatures**: Each webhook request is signed
- **API Key Validation**: Configurable API key for additional security
- **IP Filtering**: Can be configured to only accept from Wazuh server IP

### Data Validation
- **Schema Validation**: Ensures alert data has required fields
- **Rule Level Filtering**: Only processes alerts above threshold
- **Duplicate Detection**: Prevents duplicate alert processing

## 📊 Data Flow

### Wazuh Alert Format (Input)
```json
{
  "rule": {
    "level": 10,
    "description": "Authentication failure",
    "id": "5716",
    "groups": ["authentication_failed"]
  },
  "agent": {
    "id": "001",
    "name": "web-server-01",
    "ip": "192.168.1.100"
  },
  "data": {
    "srcip": "192.168.1.200",
    "srcuser": "admin"
  },
  "timestamp": "2024-03-13T10:30:00.000Z",
  "full_log": "Mar 13 10:30:00 web-server sshd: Failed password for admin from 192.168.1.200"
}
```

### SOC Platform Format (Output)
```json
{
  "alert_id": "WAZUH-5716-a1b2c3d4",
  "rule_name": "Authentication failure",
  "severity": "High",
  "status": "new",
  "source_ip": "192.168.1.200",
  "target_host": "web-server-01",
  "timestamp": "2024-03-13T10:30:00.000Z",
  "mitre_tactics": ["Credential Access"],
  "normalized_data": {
    "event_type": "authentication",
    "result": "failure",
    "username": "admin"
  }
}
```

## 🚀 Benefits of This Integration

### Real-Time Processing
- Alerts appear in your SOC platform within seconds
- No polling or manual import required
- Automatic cache invalidation keeps dashboards current

### Enhanced Context
- IOC extraction for threat hunting
- MITRE ATT&CK mapping
- Normalized data for correlation

### Scalability
- Handles high-volume alert streams
- Configurable filtering reduces noise
- Efficient processing and storage

## 🔧 Configuration Options

### Environment Variables
```bash
# In your .env file
WAZUH_WEBHOOK_SECRET=your-secret-key-here
WAZUH_MIN_RULE_LEVEL=7
```

### Wazuh Integration Settings
```xml
<!-- Minimum rule level to send -->
<level>7</level>

<!-- Your SOC platform URL -->
<hook_url>http://192.168.3.48:5000/api/wazuh/webhook</hook_url>

<!-- API key for authentication -->
<api_key>your-new-soc-api-key-here</api_key>
```

## 📈 Monitoring Integration

### Statistics Endpoint
```bash
curl http://localhost:5000/api/wazuh/stats
```

### Test Endpoint
```bash
curl -X POST http://localhost:5000/api/wazuh/webhook/test \
  -H "Content-Type: application/json" \
  -d '{"test": "data"}'
```

### Log Files
- **Wazuh Side**: `/var/ossec/logs/integrations.log`
- **SOC Platform**: Application logs show webhook processing

## 🎯 Use Cases

### Security Operations
- **Real-time Alerting**: Immediate notification of security events
- **Threat Hunting**: IOC extraction for investigation
- **Incident Response**: Automatic alert-to-incident correlation

### Compliance
- **Audit Trail**: Complete alert processing history
- **Reporting**: Integration statistics and metrics
- **Documentation**: Automated alert enrichment

## 🔄 Creating Similar Integration for New SOC Platform

To create the same integration for another SOC platform:

1. **Copy Integration Files**
   - Use the same `custom-w2soc` and `custom-w2soc.py` files
   - Update the webhook URL in `custom-w2soc.py`

2. **Create Webhook Endpoint**
   - Implement `/api/wazuh/webhook` endpoint
   - Handle HMAC signature verification
   - Process and store alerts in your format

3. **Update Wazuh Configuration**
   - Modify `hook_url` in ossec.conf
   - Restart Wazuh Manager

4. **Test Integration**
   - Use test scripts to verify connectivity
   - Monitor logs for successful alert processing

## 🚨 Current CORS Issue Fix

Your frontend can't connect to the backend due to CORS policy. Run this to fix:

```bash
python fix_cors_issue.py
```

Then start your backend with:
```bash
cd backend
python app.py
```

The backend should bind to `0.0.0.0:5000` to accept connections from your frontend IP `192.168.3.48:3000`.