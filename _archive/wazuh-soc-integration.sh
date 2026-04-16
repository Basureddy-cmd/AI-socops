#!/bin/bash
# Wazuh SOC Platform Integration Script
# Place this file in /var/ossec/integrations/ on your Wazuh Manager

# Configuration
SOC_PLATFORM_URL="http://your-soc-platform:5000/api/wazuh/webhook"
WEBHOOK_SECRET=""  # Optional: set for signature verification
LOG_FILE="/var/ossec/logs/soc-integration.log"

# Function to log messages
log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> "$LOG_FILE"
}

# Read alert from stdin
read INPUT_JSON

# Extract rule level to filter alerts
RULE_LEVEL=$(echo "$INPUT_JSON" | jq -r '.rule.level // 0' 2>/dev/null)

# Only send high-priority alerts (level >= 7)
if [ "$RULE_LEVEL" -ge 7 ]; then
    log_message "Processing alert with rule level $RULE_LEVEL"
    
    # Generate signature if secret is configured
    if [ -n "$WEBHOOK_SECRET" ]; then
        SIGNATURE=$(echo -n "$INPUT_JSON" | openssl dgst -sha256 -hmac "$WEBHOOK_SECRET" | sed 's/^.* //')
        SIGNATURE_HEADER="X-Wazuh-Signature: sha256=$SIGNATURE"
    else
        SIGNATURE_HEADER=""
    fi
    
    # Send alert to SOC platform
    RESPONSE=$(curl -X POST "$SOC_PLATFORM_URL" \
        -H "Content-Type: application/json" \
        -H "$SIGNATURE_HEADER" \
        -d "$INPUT_JSON" \
        --max-time 10 \
        --silent \
        --show-error \
        --write-out "HTTPSTATUS:%{http_code}" 2>&1)
    
    # Extract HTTP status code
    HTTP_STATUS=$(echo "$RESPONSE" | grep -o "HTTPSTATUS:[0-9]*" | cut -d: -f2)
    RESPONSE_BODY=$(echo "$RESPONSE" | sed 's/HTTPSTATUS:[0-9]*$//')
    
    if [ "$HTTP_STATUS" = "200" ]; then
        log_message "Alert sent successfully to SOC platform"
    else
        log_message "Failed to send alert. HTTP Status: $HTTP_STATUS, Response: $RESPONSE_BODY"
    fi
else
    log_message "Skipping alert with rule level $RULE_LEVEL (below threshold)"
fi