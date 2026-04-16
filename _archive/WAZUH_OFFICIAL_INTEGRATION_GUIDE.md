# Wazuh to SOC Platform Integration - Official Pattern

This guide follows the **exact same pattern** as the official Wazuh-TheHive integration, ensuring compatibility and reliability with Wazuh Manager.

## Overview

This integration allows Wazuh Manager to automatically send high-priority security alerts to our SOC Intelligence Platform for immediate triage and incident response. The integration follows Wazuh's official integration framework and patterns.

## Prerequisites

- **Wazuh Manager** installed and running (tested with Wazuh 4.2.5+)
- **SOC Intelligence Platform** installed and accessible
- **Python 3** available on Wazuh Manager
- **Network connectivity** between Wazuh Manager and SOC Platform

## Step 1: Prepare SOC Platform

### 1.1 Configure Environment Variables

Add to your SOC platform `.env` file:

```bash
# Wazuh Integration Configuration
WAZUH_WEBHOOK_SECRET=your-secure-secret-key-here
WAZUH_MIN_RULE_LEVEL=7
```

### 1.2 Generate API Key (Optional)

For production security, generate a secure API key:

```bash
# Generate secure key
openssl rand -hex 32
```

### 1.3 Verify SOC Platform is Running

Test the webhook endpoint:

```bash
curl -X POST http://your-soc-platform:5000/api/wazuh/webhook/test \
  -H "Content-Type: application/json" \
  -d '{"test": "connectivity"}'
```

Expected response:
```json
{
  "success": true,
  "message": "Wazuh webhook test successful"
}
```

## Step 2: Configure Wazuh Manager

### 2.1 Install Required Python Module

Install the requests module for HTTP communication:

```bash
sudo /var/ossec/framework/python/bin/pip3 install requests
```

### 2.2 Create Integration Scripts

Copy the integration files to your Wazuh Manager:

```bash
# Copy Python script
sudo cp backend/integrations/custom-w2soc.py /var/ossec/integrations/
sudo cp backend/integrations/custom-w2soc /var/ossec/integrations/
```

### 2.3 Set Permissions and Ownership

**Important**: Use the correct ownership for your Wazuh version:
- **Wazuh 4.3.0+**: `root:wazuh`
- **Wazuh 4.2.x and earlier**: `root:ossec`

```bash
# Set permissions
sudo chmod 755 /var/ossec/integrations/custom-w2soc.py
sudo chmod 755 /var/ossec/integrations/custom-w2soc

# Set ownership (adjust based on your Wazuh version)
sudo chown root:wazuh /var/ossec/integrations/custom-w2soc.py
sudo chown root:wazuh /var/ossec/integrations/custom-w2soc

# For older Wazuh versions (4.2.x and earlier), use:
# sudo chown root:ossec /var/ossec/integrations/custom-w2soc.py
# sudo chown root:ossec /var/ossec/integrations/custom-w2soc
```

### 2.4 Configure Wazuh Manager

Add the integration configuration to `/var/ossec/etc/ossec.conf`:

```xml
<ossec_config>
  <integration>
    <name>custom-w2soc</name>
    <hook_url>http://your-soc-platform:5000</hook_url>
    <api_key>your-secure-secret-key-here</api_key>
    <alert_format>json</alert_format>
    <level>7</level>
  </integration>
</ossec_config>
```

**Configuration Parameters:**
- `name`: Must match the script name (`custom-w2soc`)
- `hook_url`: Your SOC platform base URL (without `/api/wazuh/webhook`)
- `api_key`: Secret key for webhook signature verification (optional but recommended)
- `alert_format`: Must be `json`
- `level`: Minimum rule level to forward (7 = High priority and above)

### 2.5 Restart Wazuh Manager

Apply the configuration changes:

```bash
sudo systemctl restart wazuh-manager
```

### 2.6 Verify Integration

Check Wazuh Manager logs:

```bash
sudo tail -f /var/ossec/logs/ossec.log
sudo tail -f /var/ossec/logs/integrations.log
```

Look for messages like:
```
INFO - Successfully sent alert to SOC platform: WAZUH-5716-abc12345
```

## Step 3: Test the Integration

### 3.1 Generate Test Alert

Create a test rule to generate alerts:

```bash
# Create test rule file
sudo nano /var/ossec/etc/rules/local_rules.xml
```

Add this test rule:

```xml
<group name="local,test">
  <rule id="100001" level="10">
    <decoded_as>test</decoded_as>
    <description>SOC Platform Integration Test</description>
  </rule>
</group>
```

### 3.2 Trigger Test Alert

Send a test log entry:

```bash
sudo /var/ossec/bin/ossec-logtest
```

Enter this test log:
```
test integration message for SOC platform
```

### 3.3 Verify Alert Reception

1. **Check SOC Platform**: Go to Alert Triage page
2. **Look for test alert**: Should appear with rule ID 100001
3. **Verify details**: Alert should contain full Wazuh context

### 3.4 Monitor Integration Statistics

Check integration health:

```bash
curl http://your-soc-platform:5000/api/wazuh/stats
```

Expected response:
```json
{
  "success": true,
  "stats": {
    "total_alerts": 1,
    "integration_active": true,
    "alerts_by_severity": {"High": 1},
    "last_alert": {
      "alert_id": "WAZUH-100001-abc12345",
      "severity": "High"
    }
  }
}
```

## Step 4: Production Configuration

### 4.1 Security Hardening

1. **Use HTTPS**: Configure SSL/TLS for SOC platform
2. **Firewall Rules**: Restrict access to webhook endpoint
3. **API Key Rotation**: Regularly rotate webhook secrets
4. **Monitor Logs**: Set up alerting for integration failures

### 4.2 Performance Tuning

Adjust rule level threshold based on your environment:

```xml
<!-- High-volume environments: Only Critical alerts -->
<level>12</level>

<!-- Medium-volume environments: High and Critical -->
<level>7</level>

<!-- Low-volume environments: Medium, High, and Critical -->
<level>4</level>
```

### 4.3 Custom Filtering

Modify the Python script to add custom filtering logic:

```python
# Example: Only forward specific rule groups
target_groups = ['authentication_failure', 'malware', 'intrusion_detection']
if any(group in w_alert['rule']['groups'] for group in target_groups):
    # Process alert
    pass
```

## Step 5: Monitoring and Maintenance

### 5.1 Health Checks

Create a monitoring script:

```bash
#!/bin/bash
# Check integration health

# Test SOC platform connectivity
curl -f http://your-soc-platform:5000/api/wazuh/config > /dev/null
if [ $? -eq 0 ]; then
    echo "SOC Platform: OK"
else
    echo "SOC Platform: ERROR"
fi

# Check integration statistics
STATS=$(curl -s http://your-soc-platform:5000/api/wazuh/stats)
TOTAL_ALERTS=$(echo $STATS | jq -r '.stats.total_alerts // 0')
echo "Total alerts processed: $TOTAL_ALERTS"
```

### 5.2 Log Monitoring

Monitor these log files:
- `/var/ossec/logs/ossec.log` - Wazuh Manager logs
- `/var/ossec/logs/integrations.log` - Integration script logs
- SOC Platform application logs

### 5.3 Troubleshooting

#### Common Issues:

**1. Permission Denied**
```bash
# Fix ownership and permissions
sudo chown root:wazuh /var/ossec/integrations/custom-w2soc*
sudo chmod 755 /var/ossec/integrations/custom-w2soc*
```

**2. Python Module Not Found**
```bash
# Install missing modules
sudo /var/ossec/framework/python/bin/pip3 install requests
```

**3. Connection Refused**
```bash
# Check SOC platform is running
curl http://your-soc-platform:5000/api/wazuh/config
```

**4. No Alerts Forwarded**
```bash
# Check rule level threshold
grep "level>" /var/ossec/etc/ossec.conf
# Verify alert levels in Wazuh
```

## Integration Features

### Alert Processing
- **Rule Level Filtering**: Only forwards alerts ≥ configured level
- **Suricata Support**: Special handling for Suricata IDS alerts
- **IOC Extraction**: Automatically extracts IP addresses, URLs, file hashes
- **Artifact Detection**: Identifies domains, file paths, process names

### Security Features
- **HMAC Signature**: Webhook authentication using SHA-256
- **Input Validation**: Validates alert structure before processing
- **Error Handling**: Graceful handling of network and processing errors
- **Logging**: Comprehensive logging for monitoring and debugging

### SOC Platform Integration
- **Real-time Processing**: Immediate alert availability in triage queue
- **False Positive Learning**: Integration with existing suppression system
- **Incident Creation**: Direct promotion from alerts to incidents
- **Statistics Tracking**: Integration health and performance metrics

## Comparison with TheHive Integration

| Feature | TheHive Integration | SOC Platform Integration |
|---------|-------------------|-------------------------|
| **Alert Format** | TheHive Alert object | Native SOC format |
| **Authentication** | API Key | HMAC Signature |
| **IOC Extraction** | Basic regex | Enhanced multi-pattern |
| **False Positives** | Manual handling | Automated learning |
| **Incident Management** | Separate case creation | Direct promotion |
| **Statistics** | None | Built-in monitoring |
| **Customization** | Limited | Extensive |

## Success Metrics

After successful integration, you should see:

- ✅ **Alerts in SOC Platform**: High-priority Wazuh alerts appear in Alert Triage
- ✅ **Integration Statistics**: Positive alert counts and health status
- ✅ **Log Entries**: Successful processing messages in integration logs
- ✅ **Incident Creation**: Ability to promote alerts to incidents
- ✅ **False Positive Learning**: Suppression patterns reduce noise over time

This integration provides enterprise-grade connectivity between Wazuh detection and SOC response capabilities, following proven patterns from the official Wazuh integration framework.