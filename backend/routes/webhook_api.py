"""
Webhook API for receiving instant alerts from Wazuh
Provides real-time alert ingestion with WebSocket push
"""
from flask import Blueprint, request, jsonify
from datetime import datetime
import logging
from services.websocket_service import websocket_service
from services.unified_alert_service import unified_alert_service

logger = logging.getLogger(__name__)
webhook_bp = Blueprint('webhook', __name__, url_prefix='/api/webhook')

def _handle_wazuh_alert():
    """
    Receive instant alert from Wazuh via webhook
    Immediately pushes to WebSocket clients
    """
    try:
        alert_data = request.get_json()
        
        if not alert_data:
            return jsonify({'error': 'No alert data received'}), 400
        
        ingest_result = unified_alert_service.ingest_external_alert(alert_data, source='webhook')
        alert_id = ingest_result['alert_id']
        enriched_alert = ingest_result['payload']
        is_new = ingest_result['is_new']

        # Immediately push to WebSocket clients
        try:
            if websocket_service.socketio and is_new:
                payload = {
                    'type': 'alert_update',
                    'update_type': 'new',
                    'timestamp': datetime.utcnow().isoformat(),
                    'data': enriched_alert
                }
                websocket_service.socketio.emit('alert_update', payload, room='alerts')
                websocket_service.socketio.emit('new_alert', payload, room='alerts')
            
            logger.info(f"Instant alert pushed via WebSocket: {alert_id}")
            
        except Exception as ws_error:
            logger.error(f"Failed to push alert via WebSocket: {ws_error}")

        return jsonify({
            'success': True,
            'message': 'Alert received and broadcasted' if is_new else 'Duplicate alert received and deduplicated',
            'alert_id': alert_id,
            'duplicate': not is_new
        })
        
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return jsonify({'error': str(e)}), 500


@webhook_bp.route('/wazuh/alert', methods=['POST'])
def receive_wazuh_alert():
    return _handle_wazuh_alert()


@webhook_bp.route('/wazuh/webhook', methods=['POST'])
def receive_wazuh_webhook_alias():
    return _handle_wazuh_alert()


@webhook_bp.route('/wazuh/webhook/test', methods=['GET'])
def test_wazuh_webhook_alias():
    return test_webhook()

def _map_severity(level):
    """Map Wazuh rule level to severity"""
    if level >= 12:
        return 'Critical'
    elif level >= 7:
        return 'High'
    elif level >= 4:
        return 'Medium'
    else:
        return 'Low'

@webhook_bp.route('/test', methods=['GET'])
def test_webhook():
    """Test endpoint for webhook connectivity"""
    return jsonify({
        'status': 'ready',
        'timestamp': datetime.utcnow().isoformat(),
        'message': 'Webhook endpoint is ready to receive Wazuh alerts'
    })

@webhook_bp.route('/health', methods=['GET'])
def webhook_health():
    """Health check for webhook service"""
    try:
        # Check WebSocket service
        ws_status = 'connected' if websocket_service.socketio else 'disconnected'
        client_count = len(websocket_service.connected_clients)
        
        return jsonify({
            'status': 'healthy',
            'websocket_status': ws_status,
            'connected_clients': client_count,
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        logger.error(f"Health check error: {e}")
        return jsonify({'error': str(e)}), 500
