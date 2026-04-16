"""
Wazuh Integration API
Webhook endpoint for receiving alerts from Wazuh Manager
Similar to TheHive integration - allows Wazuh to send alerts directly to our SOC platform
"""
from flask import Blueprint, request, jsonify
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging
import json
import hashlib
import hmac
import os

logger = logging.getLogger(__name__)

# Create Blueprint
wazuh_integration_api = Blueprint('wazuh_integration', __name__, url_prefix='/api/wazuh')

# Configuration
WAZUH_WEBHOOK_SECRET = os.getenv('WAZUH_WEBHOOK_SECRET', 'your-secret-key-here')
MIN_RULE_LEVEL = int(os.getenv('WAZUH_MIN_RULE_LEVEL', '7'))  # Only process alerts with level >= 7


@wazuh_integration_api.route('/webhook', methods=['POST'])
def receive_wazuh_alert():
    """
    Webhook endpoint for receiving alerts from Wazuh
    
    This endpoint should be configured in Wazuh as a custom integration
    URL: http://your-soc-platform:5000/api/wazuh/webhook
    
    Request Body: Wazuh alert JSON format
    
    Returns:
        200: Alert processed successfully
        400: Invalid request
        401: Authentication failed
        500: Server error
    """
    try:
        # Verify webhook signature if configured
        if not _verify_webhook_signature(request):
            logger.warning("Wazuh webhook signature verification failed")
            return jsonify({
                'success': False,
                'error': 'Invalid signature'
            }), 401
        
        # Get alert data
        alert_data = request.get_json()
        
        if not alert_data:
            return jsonify({
                'success': False,
                'error': 'No alert data provided'
            }), 400
        
        # Process the alert
        result = _process_wazuh_alert(alert_data)
        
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


@wazuh_integration_api.route('/webhook/test', methods=['POST'])
def test_wazuh_webhook():
    """
    Test endpoint for Wazuh webhook configuration
    
    Returns:
        200: Webhook is working
    """
    try:
        alert_data = request.get_json()
        
        return jsonify({
            'success': True,
            'message': 'Wazuh webhook test successful',
            'received_data': {
                'timestamp': datetime.utcnow().isoformat(),
                'alert_received': bool(alert_data),
                'data_keys': list(alert_data.keys()) if alert_data else []
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error in webhook test: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Test failed',
            'message': str(e)
        }), 500


@wazuh_integration_api.route('/config', methods=['GET'])
def get_wazuh_config():
    """
    Get Wazuh integration configuration information
    
    Returns:
        200: Configuration details for setting up Wazuh integration
    """
    try:
        config = {
            'webhook_url': f"{request.host_url}api/wazuh/webhook",
            'test_url': f"{request.host_url}api/wazuh/test",
            'min_rule_level': MIN_RULE_LEVEL,
            'authentication': 'HMAC-SHA256 signature' if WAZUH_WEBHOOK_SECRET != 'your-secret-key-here' else 'None (configure WAZUH_WEBHOOK_SECRET)',
            'supported_formats': ['JSON'],
            'example_curl': f"""
curl -X POST {request.host_url}api/wazuh/webhook \\
  -H "Content-Type: application/json" \\
  -H "X-Wazuh-Signature: sha256=<signature>" \\
  -d '{{"rule": {{"level": 10, "description": "Test alert"}}, "agent": {{"name": "test-agent"}}}}'
            """.strip()
        }
        
        return jsonify({
            'success': True,
            'config': config
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting config: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to get configuration',
            'message': str(e)
        }), 500


@wazuh_integration_api.route('/stats', methods=['GET'])
def get_integration_stats():
    """
    Get Wazuh integration statistics
    
    Returns:
        200: Integration statistics
    """
    try:
        # Get stats from tracking file
        stats = _get_integration_stats()
        
        return jsonify({
            'success': True,
            'stats': stats
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting stats: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to get statistics',
            'message': str(e)
        }), 500


# ============================================================================
# Helper Functions
# ============================================================================

def _verify_webhook_signature(request) -> bool:
    """
    Verify HMAC signature for webhook security
    Similar to GitHub webhook signature verification
    """
    if WAZUH_WEBHOOK_SECRET == 'your-secret-key-here':
        # No signature verification if default secret
        return True
    
    signature_header = request.headers.get('X-Wazuh-Signature', '')
    
    if not signature_header.startswith('sha256='):
        return False
    
    signature = signature_header[7:]  # Remove 'sha256=' prefix
    
    # Calculate expected signature
    body = request.get_data()
    expected_signature = hmac.new(
        WAZUH_WEBHOOK_SECRET.encode('utf-8'),
        body,
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(signature, expected_signature)


def _process_wazuh_alert(alert_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process incoming Wazuh alert and convert to our format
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
        alert_id = f"WAZUH-{rule_id}-{_generate_alert_suffix(alert_data)}"
        
        # Map severity based on rule level
        severity = _map_rule_level_to_severity(rule_level)
        
        # Extract normalized data
        normalized_data = _extract_normalized_data(alert_data)
        
        # Create our alert format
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
            'assigned_to': None,
            'incident_id': None,
            'normalized_data': normalized_data,
            'wazuh_data': alert_data  # Store original Wazuh data
        }
        
        # Store alert for retrieval
        _store_alert(processed_alert)
        
        # Update integration stats
        _update_integration_stats(processed_alert)
        
        # Invalidate cache when new alert arrives
        try:
            from services.unified_alert_service import unified_alert_service
            unified_alert_service.invalidate_cache()
            
            # Also invalidate dashboard cache
            import requests
            requests.post('http://localhost:5000/api/dashboard/invalidate-cache', 
                         json={'pattern': 'overview'}, timeout=5)
        except Exception as cache_error:
            logger.warning(f"Failed to invalidate cache after new alert: {cache_error}")
        
        # Check for false positive patterns
        suppression_result = _check_false_positive_suppression(processed_alert)
        
        result = {
            'success': True,
            'alert_id': alert_id,
            'severity': severity,
            'rule_level': rule_level,
            'suppression': suppression_result
        }
        
        if suppression_result.get('suppressed'):
            result['message'] = f"Alert suppressed: {suppression_result.get('reason')}"
        else:
            result['message'] = 'Alert processed and added to triage queue'
        
        return result
        
    except Exception as e:
        logger.error(f"Error processing Wazuh alert: {str(e)}")
        return {
            'success': False,
            'error': 'Failed to process alert',
            'message': str(e)
        }


def _generate_alert_suffix(alert_data: Dict[str, Any]) -> str:
    """Generate unique suffix for alert ID"""
    # Use timestamp and agent info to create unique suffix
    timestamp = alert_data.get('timestamp', '')
    agent_id = alert_data.get('agent', {}).get('id', '')
    rule_id = alert_data.get('rule', {}).get('id', '')
    
    # Create hash of key fields
    hash_input = f"{timestamp}-{agent_id}-{rule_id}"
    return hashlib.md5(hash_input.encode()).hexdigest()[:8]


def _map_rule_level_to_severity(rule_level: int) -> str:
    """Map Wazuh rule level to our severity levels"""
    if rule_level >= 12:
        return 'Critical'
    elif rule_level >= 7:
        return 'High'
    elif rule_level >= 4:
        return 'Medium'
    else:
        return 'Low'


def _extract_normalized_data(alert_data: Dict[str, Any]) -> Dict[str, Any]:
    """Extract and normalize data from Wazuh alert"""
    rule = alert_data.get('rule', {})
    data = alert_data.get('data', {})
    agent = alert_data.get('agent', {})
    
    return {
        'event_type': alert_data.get('decoder', {}).get('name', 'unknown'),
        'protocol': data.get('protocol', 'unknown'),
        'source_ip': data.get('srcip'),
        'source_port': data.get('srcport'),
        'destination_ip': data.get('dstip'),
        'destination_port': data.get('dstport'),
        'username': data.get('srcuser') or data.get('dstuser'),
        'result': 'failure' if 'fail' in rule.get('description', '').lower() else 'success',
        'agent_name': agent.get('name'),
        'agent_ip': agent.get('ip'),
        'manager_name': alert_data.get('manager', {}).get('name'),
        'rule_groups': rule.get('groups', []),
        'rule_level': rule.get('level'),
        'location': alert_data.get('location', ''),
        'command': data.get('command'),
        'url': data.get('url'),
        'user_agent': data.get('user_agent'),
        'file_path': alert_data.get('syscheck', {}).get('path'),
        'file_hash': alert_data.get('syscheck', {}).get('sha256'),
        'process_name': data.get('process_name'),
        'parent_process': data.get('parent_process'),
        'rule_description': rule.get('description'),
        'rule_firedtimes': rule.get('firedtimes'),
        'timestamp': alert_data.get('timestamp')
    }


def _store_alert(alert: Dict[str, Any]):
    """Store alert in our system for retrieval"""
    try:
        # Store in JSON file for now (in production, use database)
        import os
        
        alerts_dir = "wazuh_alerts"
        if not os.path.exists(alerts_dir):
            os.makedirs(alerts_dir)
        
        alert_file = os.path.join(alerts_dir, f"{alert['alert_id']}.json")
        
        with open(alert_file, 'w') as f:
            json.dump(alert, f, indent=2, default=str)
        
        # Also add to the main alert tracking system
        # This ensures the alert appears in the triage queue
        try:
            # Import the alert management service
            from services.alert_management_service import alert_management_service
            
            # Convert to format expected by alert management service
            alert_for_service = {
                'alert_id': alert['alert_id'],
                'rule_name': alert['rule_name'],
                'severity': alert['severity'],
                'status': 'new',
                'timestamp': alert['timestamp'],
                'source_ip': alert['source_ip'],
                'target_host': alert['target_host'],
                'description': alert['description']
            }
            
            # Store in alert management system
            result = alert_management_service.create_alert(alert_for_service)
            if result.get('success'):
                logger.info(f"Alert {alert['alert_id']} added to alert management system")
            else:
                logger.warning(f"Failed to add alert to management system: {result.get('error')}")
                
        except Exception as e:
            logger.warning(f"Alert management service not available: {str(e)}")
        
        logger.info(f"Stored alert {alert['alert_id']} to {alert_file}")
        
    except Exception as e:
        logger.error(f"Error storing alert: {str(e)}")


def _check_false_positive_suppression(alert: Dict[str, Any]) -> Dict[str, Any]:
    """Check if alert should be suppressed based on false positive patterns"""
    try:
        from services.false_positive_engine import false_positive_engine
        
        # Convert to format expected by FP engine
        alert_data = {
            'alert_id': alert['alert_id'],
            'rule_id': alert['rule_id'],
            'source_ip': alert['source_ip'],
            'destination_ip': alert['destination_ip'],
            'username': alert['normalized_data'].get('username'),
            'process_name': alert['normalized_data'].get('process_name'),
            'rule_name': alert['rule_name'],
            'target_host': alert['target_host'],
            'rule_groups': alert['rule_groups']
        }
        
        result = false_positive_engine.check_false_positive(alert_data)
        
        return {
            'suppressed': result.action.value == 'suppress',
            'action': result.action.value,
            'confidence': result.confidence,
            'pattern_id': result.pattern_id,
            'reason': result.reason,
            'requires_confirmation': result.requires_confirmation
        }
        
    except Exception as e:
        logger.error(f"Error checking false positive suppression: {str(e)}")
        return {
            'suppressed': False,
            'error': str(e)
        }


def _update_integration_stats(alert: Dict[str, Any]):
    """Update integration statistics"""
    try:
        stats_file = "wazuh_integration_stats.json"
        
        # Load existing stats
        if os.path.exists(stats_file):
            with open(stats_file, 'r') as f:
                stats = json.load(f)
        else:
            stats = {
                'total_alerts': 0,
                'alerts_by_severity': {'Critical': 0, 'High': 0, 'Medium': 0, 'Low': 0},
                'alerts_by_rule': {},
                'last_alert': None,
                'first_alert': None
            }
        
        # Update stats
        stats['total_alerts'] += 1
        stats['alerts_by_severity'][alert['severity']] += 1
        
        rule_name = alert['rule_name']
        if rule_name not in stats['alerts_by_rule']:
            stats['alerts_by_rule'][rule_name] = 0
        stats['alerts_by_rule'][rule_name] += 1
        
        stats['last_alert'] = {
            'alert_id': alert['alert_id'],
            'timestamp': alert['timestamp'],
            'severity': alert['severity'],
            'rule_name': alert['rule_name']
        }
        
        if not stats['first_alert']:
            stats['first_alert'] = stats['last_alert'].copy()
        
        # Save updated stats
        with open(stats_file, 'w') as f:
            json.dump(stats, f, indent=2)
        
    except Exception as e:
        logger.error(f"Error updating integration stats: {str(e)}")


def _get_integration_stats() -> Dict[str, Any]:
    """Get integration statistics"""
    try:
        stats_file = "wazuh_integration_stats.json"
        
        if os.path.exists(stats_file):
            with open(stats_file, 'r') as f:
                stats = json.load(f)
        else:
            stats = {
                'total_alerts': 0,
                'alerts_by_severity': {'Critical': 0, 'High': 0, 'Medium': 0, 'Low': 0},
                'alerts_by_rule': {},
                'last_alert': None,
                'first_alert': None
            }
        
        # Add calculated fields
        stats['integration_active'] = stats['total_alerts'] > 0
        stats['top_rules'] = sorted(
            stats['alerts_by_rule'].items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]
        
        return stats
        
    except Exception as e:
        logger.error(f"Error getting integration stats: {str(e)}")
        return {
            'total_alerts': 0,
            'error': str(e)
        }