#!/usr/bin/env python3
"""
Wazuh Integration API for New SOC Platform
Receives alerts from Wazuh Manager via webhook
"""
from flask import Flask, Blueprint, request, jsonify
import json
import logging
import os
from datetime import datetime
import hashlib

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)

# Configuration
API_KEY = "your-new-soc-api-key-here"  # Change this!
MIN_RULE_LEVEL = 7  # Minimum alert level to process
ALERT_STORAGE_DIR = "wazuh_alerts"  # Directory to store alerts

# Create alerts directory if it doesn't exist
os.makedirs(ALERT_STORAGE_DIR, exist_ok=True)

# Blueprint for Wazuh integration
wazuh_bp = Blueprint('wazuh', __name__, url_prefix='/api/wazuh')

@wazuh_bp.route('/webhook', methods=['POST'])
def receive_wazuh_alert():
    """
    Webhook endpoint for receiving alerts from Wazuh
    
    Expected URL: http://YOUR_NEW_SOC_IP:PORT/api/wazuh/webhook
    
    Request Headers:
        X-API-Key: Authentication key
        Content-Type: application/json
    
    Request Body: Wazuh alert JSON format
    
    Returns:
        200: Alert processed successfully
        400: Invalid request
        401: Authentication failed
        500: Server error
    """
    try:
        # Verify API key
        api_key = request.headers.get('X-API-Key')
        if not api_key or api_key != API_KEY:
            logger.warning("Invalid API key in Wazuh webhook request")
            return jsonify({
                'success': False,
                'error': 'Invalid API key'
            }), 401
        
        # Get alert data
        alert_data = request.get_json()
        
        if not alert_data:
            return jsonify({
                'success': False,
                'error': 'No alert data provided'
            }), 400
        
        # Process the alert
        result = process_wazuh_alert(alert_data)
        
        if result['success']:
            logger.info(f"Processed Wazuh alert: {result.get('alert_id')}")
            return jsonify(result), 200
        else:
            logger.error(f"Failed to process Wazuh alert: {result.get('error')}")
            return jsonify(result), 400
        
    except Exception as e:
        logger.error(f"Error processing Wazuh webhook: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@wazuh_bp.route('/test', methods=['POST'])
def test_webhook():
    """Test endpoint for Wazuh integration"""
    try:
        test_alert = {
            "rule": {
                "id": 5716,
                "level": 12,
                "description": "Test SSH brute force alert"
            },
            "agent": {
                "id": "001",
                "name": "test-server"
            },
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "data": {
                "srcip": "192.168.1.100",
                "dstip": "192.168.1.50"
            }
        }
        
        result = process_wazuh_alert(test_alert)
        return jsonify({
            'success': True,
            'message': 'Test alert processed',
            'result': result
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@wazuh_bp.route('/stats', methods=['GET'])
def get_integration_stats():
    """Get Wazuh integration statistics"""
    try:
        # Count stored alerts
        alert_files = [f for f in os.listdir(ALERT_STORAGE_DIR) if f.endswith('.json')]
        
        # Get latest alert timestamp
        latest_alert = None
        if alert_files:
            latest_file = max(alert_files, key=lambda f: os.path.getmtime(os.path.join(ALERT_STORAGE_DIR, f)))
            latest_alert = datetime.fromtimestamp(
                os.path.getmtime(os.path.join(ALERT_STORAGE_DIR, latest_file))
            ).isoformat()
        
        return jsonify({
            'success': True,
            'stats': {
                'total_alerts_received': len(alert_files),
                'integration_active': True,
                'last_alert_received': latest_alert,
                'min_rule_level': MIN_RULE_LEVEL,
                'alert_storage_dir': ALERT_STORAGE_DIR
            }
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


def process_wazuh_alert(alert_data):
    """
    Process incoming Wazuh alert and convert to SOC platform format
    """
    try:
        # Validate required fields
        if not isinstance(alert_data, dict):
            return {
                'success': False,
                'error': 'Invalid alert format - must be JSON object'
            }
        
        rule = alert_data.get('rule')
        if not rule or not isinstance(rule, dict):
            return {
                'success': False,
                'error': 'Missing or invalid rule information'
            }
        
        # Extract rule information
        rule_level = rule.get('level', 0)
        
        # Skip low-priority alerts
        if rule_level < MIN_RULE_LEVEL:
            return {
                'success': True,
                'skipped': True,
                'reason': f'Rule level {rule_level} below minimum threshold {MIN_RULE_LEVEL}'
            }
        
        # Generate alert ID
        timestamp = alert_data.get('timestamp', datetime.utcnow().isoformat())
        rule_id = rule.get('id', 'unknown')
        agent_id = alert_data.get('agent', {}).get('id', 'unknown')
        
        # Create unique alert ID
        alert_suffix = generate_alert_suffix(alert_data)
        alert_id = f"WAZUH-{rule_id}-{alert_suffix}"
        
        # Map severity based on rule level
        severity = map_rule_level_to_severity(rule_level)
        
        # Create processed alert format
        processed_alert = {
            'alert_id': alert_id,
            'rule_name': rule.get('description', 'Unknown Rule'),
            'rule_id': rule_id,
            'rule_level': rule_level,
            'severity': severity,
            'status': 'new',
            'timestamp': timestamp,
            'source_ip': alert_data.get('data', {}).get('srcip'),
            'destination_ip': alert_data.get('data', {}).get('dstip'),
            'target_host': alert_data.get('agent', {}).get('name'),
            'agent_id': alert_data.get('agent', {}).get('id'),
            'description': rule.get('description', ''),
            'raw_log': alert_data.get('full_log', json.dumps(alert_data, indent=2)),
            'location': alert_data.get('location', ''),
            'decoder': alert_data.get('decoder', {}).get('name', ''),
            'mitre_tactics': rule.get('mitre', {}).get('tactic', []),
            'mitre_techniques': rule.get('mitre', {}).get('id', []),
            'rule_groups': rule.get('groups', []),
            'wazuh_data': alert_data  # Store original Wazuh data
        }
        
        # Store alert
        store_alert(processed_alert)
        
        return {
            'success': True,
            'alert_id': alert_id,
            'severity': severity,
            'rule_level': rule_level,
            'message': 'Alert processed and stored successfully'
        }
        
    except Exception as e:
        logger.error(f"Error processing Wazuh alert: {str(e)}")
        return {
            'success': False,
            'error': 'Failed to process alert',
            'message': str(e)
        }


def generate_alert_suffix(alert_data):
    """Generate unique suffix for alert ID"""
    # Use timestamp and agent info to create unique suffix
    timestamp = alert_data.get('timestamp', '')
    agent_id = alert_data.get('agent', {}).get('id', '')
    rule_id = alert_data.get('rule', {}).get('id', '')
    
    # Create hash for uniqueness
    unique_string = f"{timestamp}-{agent_id}-{rule_id}"
    return hashlib.md5(unique_string.encode()).hexdigest()[:8]


def map_rule_level_to_severity(rule_level):
    """Map Wazuh rule level to severity"""
    if rule_level >= 12:
        return 'critical'
    elif rule_level >= 9:
        return 'high'
    elif rule_level >= 6:
        return 'medium'
    else:
        return 'low'


def store_alert(alert):
    """Store alert to file system (you can modify this to use database)"""
    try:
        alert_id = alert['alert_id']
        filename = f"{alert_id}.json"
        filepath = os.path.join(ALERT_STORAGE_DIR, filename)
        
        with open(filepath, 'w') as f:
            json.dump(alert, f, indent=2, default=str)
        
        logger.info(f"Alert stored: {filepath}")
        
    except Exception as e:
        logger.error(f"Error storing alert: {e}")


# Register blueprint
app.register_blueprint(wazuh_bp)

# Health check endpoint
@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'new_soc_wazuh_integration',
        'timestamp': datetime.utcnow().isoformat()
    }), 200

# Root endpoint
@app.route('/', methods=['GET'])
def root():
    """Root endpoint"""
    return jsonify({
        'message': 'New SOC Platform - Wazuh Integration API',
        'endpoints': {
            'webhook': '/api/wazuh/webhook',
            'test': '/api/wazuh/test',
            'stats': '/api/wazuh/stats',
            'health': '/health'
        }
    }), 200

if __name__ == '__main__':
    print("🚀 Starting New SOC Platform - Wazuh Integration API")
    print(f"📡 Webhook URL: http://localhost:5001/api/wazuh/webhook")
    print(f"🔑 API Key: {API_KEY}")
    print(f"📊 Min Rule Level: {MIN_RULE_LEVEL}")
    print(f"💾 Alert Storage: {ALERT_STORAGE_DIR}")
    
    # Run the Flask app
    app.run(
        host='0.0.0.0',  # Listen on all interfaces
        port=5001,       # Different port from existing SOC
        debug=True
    )