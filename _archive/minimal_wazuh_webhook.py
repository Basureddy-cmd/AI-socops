#!/usr/bin/env python3
"""
Minimal Wazuh Webhook API for New SOC Platform
Just the essentials to receive and process Wazuh alerts
"""
from flask import Flask, request, jsonify
import json
import logging
import os
from datetime import datetime
import hashlib

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)

# Configuration - CHANGE THESE VALUES
API_KEY = "my-secure-api-key-2024"  # Must match ossec.conf
MIN_RULE_LEVEL = 7  # Minimum alert severity to process
ALERT_STORAGE_DIR = "alerts"  # Where to store alerts

# Create alerts directory
os.makedirs(ALERT_STORAGE_DIR, exist_ok=True)

@app.route('/api/wazuh/webhook', methods=['POST'])
def receive_wazuh_alert():
    """
    Main webhook endpoint - receives alerts from Wazuh
    URL: http://YOUR_IP:5001/api/wazuh/webhook
    """
    try:
        # 1. Verify API key
        api_key = request.headers.get('X-API-Key')
        if not api_key or api_key != API_KEY:
            logger.warning("Invalid API key")
            return jsonify({'success': False, 'error': 'Invalid API key'}), 401
        
        # 2. Get alert data
        alert_data = request.get_json()
        if not alert_data:
            return jsonify({'success': False, 'error': 'No alert data'}), 400
        
        # 3. Process alert
        result = process_alert(alert_data)
        
        # 4. Return response
        if result['success']:
            logger.info(f"Alert processed: {result['alert_id']}")
            return jsonify(result), 200
        else:
            logger.error(f"Alert processing failed: {result['error']}")
            return jsonify(result), 400
            
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

def process_alert(alert_data):
    """Process incoming Wazuh alert"""
    try:
        # Extract rule info
        rule = alert_data.get('rule', {})
        rule_level = rule.get('level', 0)
        
        # Skip low-priority alerts
        if rule_level < MIN_RULE_LEVEL:
            return {
                'success': True,
                'skipped': True,
                'reason': f'Rule level {rule_level} below threshold {MIN_RULE_LEVEL}'
            }
        
        # Generate unique alert ID
        timestamp = alert_data.get('timestamp', datetime.utcnow().isoformat())
        rule_id = rule.get('id', 'unknown')
        agent_id = alert_data.get('agent', {}).get('id', 'unknown')
        
        # Create hash for uniqueness
        unique_string = f"{timestamp}-{agent_id}-{rule_id}"
        suffix = hashlib.md5(unique_string.encode()).hexdigest()[:8]
        alert_id = f"WAZUH-{rule_id}-{suffix}"
        
        # Map severity
        if rule_level >= 12:
            severity = 'critical'
        elif rule_level >= 9:
            severity = 'high'
        elif rule_level >= 6:
            severity = 'medium'
        else:
            severity = 'low'
        
        # Create processed alert
        processed_alert = {
            'alert_id': alert_id,
            'timestamp': timestamp,
            'rule_id': rule_id,
            'rule_level': rule_level,
            'rule_name': rule.get('description', 'Unknown Rule'),
            'severity': severity,
            'status': 'new',
            'agent_name': alert_data.get('agent', {}).get('name', 'Unknown'),
            'source_ip': alert_data.get('data', {}).get('srcip'),
            'destination_ip': alert_data.get('data', {}).get('dstip'),
            'raw_log': alert_data.get('full_log', ''),
            'mitre_tactics': rule.get('mitre', {}).get('tactic', []),
            'mitre_techniques': rule.get('mitre', {}).get('id', []),
            'original_data': alert_data  # Keep original for reference
        }
        
        # Store alert
        store_alert(processed_alert)
        
        return {
            'success': True,
            'alert_id': alert_id,
            'severity': severity,
            'rule_level': rule_level,
            'message': 'Alert processed successfully'
        }
        
    except Exception as e:
        return {'success': False, 'error': str(e)}

def store_alert(alert):
    """Store alert to file"""
    try:
        filename = f"{alert['alert_id']}.json"
        filepath = os.path.join(ALERT_STORAGE_DIR, filename)
        
        with open(filepath, 'w') as f:
            json.dump(alert, f, indent=2, default=str)
        
        logger.info(f"Alert stored: {filename}")
        
    except Exception as e:
        logger.error(f"Storage error: {e}")

# Additional endpoints for monitoring
@app.route('/api/wazuh/stats', methods=['GET'])
def get_stats():
    """Get integration statistics"""
    try:
        alert_files = [f for f in os.listdir(ALERT_STORAGE_DIR) if f.endswith('.json')]
        return jsonify({
            'success': True,
            'stats': {
                'total_alerts': len(alert_files),
                'integration_active': True,
                'storage_directory': ALERT_STORAGE_DIR,
                'min_rule_level': MIN_RULE_LEVEL
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check"""
    return jsonify({
        'status': 'healthy',
        'service': 'wazuh_webhook',
        'timestamp': datetime.utcnow().isoformat()
    })

@app.route('/', methods=['GET'])
def root():
    """Root endpoint"""
    return jsonify({
        'message': 'Wazuh Integration Webhook API',
        'webhook_url': '/api/wazuh/webhook',
        'stats_url': '/api/wazuh/stats',
        'health_url': '/health'
    })

if __name__ == '__main__':
    print("🚀 Starting Wazuh Integration Webhook API")
    print(f"📡 Webhook URL: http://localhost:5000/api/wazuh/webhook")
    print(f"🔑 API Key: {API_KEY}")
    print(f"📊 Min Rule Level: {MIN_RULE_LEVEL}")
    print(f"💾 Alert Storage: {ALERT_STORAGE_DIR}/")
    print("\n⚠️  IMPORTANT: Update API_KEY in this file before production use!")
    
    app.run(host='0.0.0.0', port=5000, debug=True)