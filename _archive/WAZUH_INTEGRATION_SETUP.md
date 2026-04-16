# Wazuh Integration Setup Guide

This guide explains how to configure Wazuh to send alerts directly to our SOC Intelligence Platform, similar to TheHive integration.

## Overview

The Wazuh integration allows your Wazuh Manager to send high-priority alerts directly to our SOC platform for immediate triage and investigation. This creates a seamless workflow where:

1. **Wazuh detects security events** and generates alerts
2. **High-priority alerts** (rule level ≥ 7) are automatically sent to our platform
3. **SOC analysts** can immediately triage, investigate, and respond
4. **False positive learning** reduces noise over time
5. **Incident creation** streamlines escalation process

## API Endpoints

### Main Webhook Endpoint
```
POST http://your-soc-platform:5000/api/wazuh/webhook
```

### Test Endpoint
```
POST http://your-soc-platform:5000/api/wazuh/webhook/test
```

### Configuration Info
```
GET http://your-soc-platform:5000/api/wazuh/config
```

### Integration Statistics
```
GET http://your-soc-platform:5000/api/wazuh/stats
```

## Configuration Methods

### Method 1: Custom Integration Script (Recommended)

Create a custom integration script in your Wazuh Manager:

#### 1. Create Integration Script

```bash
# On Wazuh Manager
sudo nano /var/ossec/integrations/soc-platform
```

```bash
#!/bin/bash
# SOC Platform Integration Script

# Configuration
SOC_PLATFORM_URL="http://your-soc-platform:5000/api/wazuh/webhook"
WEBHOOK_SECRET="your-secret-key-here"  # Optional: for signature verification

# Read alert from stdin
read INPUT_JSON

# Extract rule level to filter alerts
RULE_LEVEL=$(echo $INPUT_JSON | jq -r '.rule.level // 0')

# Only send high-priority alerts (level >= 7)
if [ "$RULE_LEVEL" -ge 7 ]; then
    # Generate signature if secret is configured
    if [ -n "$WEBHOOK_SECRET" ]; then
        SIGNATURE=$(echo -n "$INPUT_JSON" | openssl dgst -sha256 -hmac "$WEBHOOK_SECRET" | sed 's/^.* //')
        SIGNATURE_HEADER="X-Wazuh-Signature: sha256=$SIGNATURE"
    else
        SIGNATURE_HEADER=""
    fi
    
    # Send alert to SOC platform
    curl -X POST "$SOC_PLATFORM_URL" \
        -H "Content-Type: application/json" \
        -H "$SIGNATURE_HEADER" \
        -d "$INPUT_JSON" \
        --max-time 10 \
        --silent \
        --show-error
fi
```

#### 2. Make Script Executable

```bash
sudo chmod +x /var/ossec/integrations/soc-platform
sudo chown root:ossec /var/ossec/integrations/soc-platform
```

#### 3. Configure Integration in ossec.conf

```xml
<!-- Add to /var/ossec/etc/ossec.conf -->
<ossec_config>
  <integration>
    <name>soc-platform</name>
    <level>7</level>
    <alert_format>json</alert_format>
  </integration>
</ossec_config>
```

#### 4. Restart Wazuh Manager

```bash
sudo systemctl restart wazuh-manager
```

### Method 2: Using Wazuh API and Custom Script

Create a script that polls Wazuh API and forwards alerts:

```python
#!/usr/bin/env python3
"""
Wazuh to SOC Platform Forwarder
Polls Wazuh API and forwards high-priority alerts
"""
import requests
import json
import time
import logging
from datetime import datetime, timedelta

# Configuration
WAZUH_API_URL = "https://your-wazuh-manager:55000"
WAZUH_USERNAME = "wazuh-api-user"
WAZUH_PASSWORD = "your-password"
SOC_PLATFORM_URL = "http://your-soc-platform:5000/api/wazuh/webhook"
WEBHOOK_SECRET = "your-secret-key-here"
MIN_RULE_LEVEL = 7
POLL_INTERVAL = 30  # seconds

def get_wazuh_token():
    """Get authentication token from Wazuh API"""
    response = requests.post(
        f"{WAZUH_API_URL}/security/user/authenticate",
        auth=(WAZUH_USERNAME, WAZUH_PASSWORD),
        verify=False
    )
    return response.json()['data']['token']

def get_recent_alerts(token, minutes=5):
    """Get recent high-priority alerts from Wazuh"""
    headers = {'Authorization': f'Bearer {token}'}
    
    # Calculate time range
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(minutes=minutes)
    
    params = {
        'rule.level': f'>{MIN_RULE_LEVEL-1}',
        'timestamp': f'{start_time.isoformat()}Z TO {end_time.isoformat()}Z',
        'limit': 100
    }
    
    response = requests.get(
        f"{WAZUH_API_URL}/alerts",
        headers=headers,
        params=params,
        verify=False
    )
    
    return response.json().get('data', {}).get('affected_items', [])

def forward_alert_to_soc(alert):
    """Forward alert to SOC platform"""
    try:
        response = requests.post(
            SOC_PLATFORM_URL,
            json=alert,
            timeout=10
        )
        
        if response.status_code == 200:
            logging.info(f"Forwarded alert {alert.get('id')} successfully")
        else:
            logging.error(f"Failed to forward alert: {response.status_code}")
            
    except Exception as e:
        logging.error(f"Error forwarding alert: {e}")

def main():
    """Main forwarder loop"""
    logging.basicConfig(level=logging.INFO)
    processed_alerts = set()
    
    while True:
        try:
            # Get Wazuh token
            token = get_wazuh_token()
            
            # Get recent alerts
            alerts = get_recent_alerts(token)
            
            # Forward new alerts
            for alert in alerts:
                alert_id = alert.get('id')
                if alert_id not in processed_alerts:
                    forward_alert_to_soc(alert)
                    processed_alerts.add(alert_id)
            
            # Clean old processed alerts (keep last 1000)
            if len(processed_alerts) > 1000:
                processed_alerts = set(list(processed_alerts)[-1000:])
            
            time.sleep(POLL_INTERVAL)
            
        except Exception as e:
            logging.error(f"Error in main loop: {e}")
            time.sleep(60)  # Wait longer on error

if __name__ == "__main__":
    main()
```

### Method 3: Logstash Integration

Use Logstash to forward Wazuh alerts:

```ruby
# logstash-wazuh-soc.conf
input {
  elasticsearch {
    hosts => ["your-wazuh-indexer:9200"]
    index => "wazuh-alerts-*"
    query => '{"query": {"bool": {"must": [{"range": {"rule.level": {"gte": 7}}}, {"range": {"timestamp": {"gte": "now-5m"}}}]}}}'
    schedule => "*/30 * * * * *"
  }
}

filter {
  # Add any additional filtering or transformation here
  if [rule][level] < 7 {
    drop { }
  }
}

output {
  http {
    url => "http://your-soc-platform:5000/api/wazuh/webhook"
    http_method => "post"
    format => "json"
    headers => {
      "Content-Type" => "application/json"
    }
  }
}
```

## Environment Configuration

### 1. Set Environment Variables

Create or update your `.env` file:

```bash
# Wazuh Integration Configuration
WAZUH_WEBHOOK_SECRET=your-secure-secret-key-here
WAZUH_MIN_RULE_LEVEL=7
```

### 2. Security Configuration

For production environments, configure webhook signature verification:

```bash
# Generate a secure secret
openssl rand -hex 32
```

Add this secret to both:
- Your SOC platform `.env` file as `WAZUH_WEBHOOK_SECRET`
- Your Wazuh integration script

## Testing the Integration

### 1. Test Webhook Connectivity

```bash
curl -X POST http://your-soc-platform:5000/api/wazuh/webhook/test \
  -H "Content-Type: application/json" \
  -d '{"test": "webhook connectivity"}'
```

### 2. Send Test Alert

```bash
curl -X POST http://your-soc-platform:5000/api/wazuh/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "rule": {
      "level": 10,
      "description": "Test security alert",
      "id": "100001",
      "groups": ["test"]
    },
    "agent": {
      "id": "001",
      "name": "test-agent"
    },
    "timestamp": "'$(date -u +%Y-%m-%dT%H:%M:%S.%3NZ)'",
    "full_log": "Test log entry for integration testing"
  }'
```

### 3. Verify Alert Reception

Check the SOC platform:
1. Go to **Alert Triage** page
2. Look for the test alert
3. Verify alert details and processing

### 4. Check Integration Statistics

```bash
curl http://your-soc-platform:5000/api/wazuh/stats
```

## Alert Processing Workflow

### 1. Alert Reception
- Wazuh sends alert to webhook endpoint
- System validates signature (if configured)
- Alert is parsed and normalized

### 2. Filtering and Enrichment
- Only alerts with rule level ≥ 7 are processed
- False positive patterns are checked
- IOCs are automatically extracted
- MITRE ATT&CK techniques are mapped

### 3. Triage Queue
- Processed alerts appear in Alert Triage
- Analysts can promote to incidents or mark as false positives
- Processed alerts are removed from queue (TheHive-like workflow)

### 4. False Positive Learning
- Marked false positives create suppression patterns
- Future similar alerts are automatically suppressed
- Reduces analyst workload over time

## Monitoring and Troubleshooting

### Check Integration Status

```bash
# Get configuration
curl http://your-soc-platform:5000/api/wazuh/config

# Get statistics
curl http://your-soc-platform:5000/api/wazuh/stats
```

### Common Issues

#### 1. No Alerts Received
- Check Wazuh Manager logs: `/var/ossec/logs/ossec.log`
- Verify integration script permissions
- Test webhook connectivity
- Check firewall rules

#### 2. Authentication Errors
- Verify webhook secret configuration
- Check signature generation in integration script
- Ensure consistent secret between Wazuh and SOC platform

#### 3. Alert Filtering
- Check `WAZUH_MIN_RULE_LEVEL` setting
- Verify rule levels in Wazuh alerts
- Review integration statistics

### Log Files

- **Wazuh Manager**: `/var/ossec/logs/ossec.log`
- **SOC Platform**: Check Flask application logs
- **Integration Script**: Add logging to custom scripts

## Advanced Configuration

### Custom Alert Filtering

Modify the integration script to add custom filtering:

```bash
# Example: Only forward specific rule groups
RULE_GROUPS=$(echo $INPUT_JSON | jq -r '.rule.groups[]' 2>/dev/null)
if [[ "$RULE_GROUPS" =~ (authentication_failure|malware|intrusion_detection) ]]; then
    # Forward alert
fi
```

### Alert Enrichment

Add additional context to alerts before forwarding:

```bash
# Add custom fields
ENRICHED_JSON=$(echo $INPUT_JSON | jq '. + {"soc_platform": {"received_at": "'$(date -u +%Y-%m-%dT%H:%M:%S.%3NZ)'", "source": "wazuh_integration"}}')
```

### High Availability

For production environments:
- Use multiple Wazuh Managers with load balancing
- Implement retry logic in integration scripts
- Monitor integration health with external tools
- Set up alerting for integration failures

## Security Best Practices

1. **Use HTTPS** for all communications
2. **Configure webhook signatures** for authentication
3. **Limit network access** to SOC platform
4. **Regularly rotate secrets**
5. **Monitor integration logs** for suspicious activity
6. **Use dedicated service accounts** with minimal permissions

## Support and Maintenance

### Regular Tasks
- Monitor integration statistics
- Review false positive patterns
- Update webhook secrets periodically
- Check for Wazuh rule updates

### Performance Tuning
- Adjust `MIN_RULE_LEVEL` based on alert volume
- Configure alert batching for high-volume environments
- Optimize false positive patterns

This integration provides a seamless bridge between Wazuh detection and SOC response, enabling rapid threat response and continuous improvement through machine learning.