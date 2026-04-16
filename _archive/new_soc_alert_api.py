#!/usr/bin/env python3
"""
Alert Management API for New SOC Platform
Provides endpoints to manage and retrieve Wazuh alerts
"""
from flask import Flask, Blueprint, request, jsonify
import json
import os
import logging
from datetime import datetime, timedelta
import glob

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)

# Configuration
ALERT_STORAGE_DIR = "wazuh_alerts"

# Blueprint for alert management
alerts_bp = Blueprint('alerts', __name__, url_prefix='/api/alerts')

@alerts_bp.route('/', methods=['GET'])
def list_alerts():
    """
    Get list of alerts with pagination and filtering
    
    Query Parameters:
        page (int): Page number (default: 1)
        page_size (int): Items per page (default: 50)
        severity (str): Filter by severity (critical, high, medium, low)
        status (str): Filter by status (new, investigating, resolved)
        hours (int): Time window in hours (default: 24)
    
    Returns:
        JSON response with alerts and pagination info
    """
    try:
        # Get query parameters
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 50))
        severity_filter = request.args.get('severity')
        status_filter = request.args.get('status', 'new')  # Default to new alerts
        hours = int(request.args.get('hours', 24))
        
        # Validate parameters
        if page < 1 or page_size < 1 or page_size > 1000:
            return jsonify({
                'success': False,
                'error': 'Invalid pagination parameters'
            }), 400
        
        # Get alerts from storage
        alerts = load_alerts_from_storage(hours, severity_filter, status_filter)
        
        # Sort by timestamp (newest first)
        alerts.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
        
        # Pagination
        total_count = len(alerts)
        total_pages = (total_count + page_size - 1) // page_size
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        page_alerts = alerts[start_idx:end_idx]
        
        return jsonify({
            'success': True,
            'alerts': page_alerts,
            'pagination': {
                'current_page': page,
                'page_size': page_size,
                'total_count': total_count,
                'total_pages': total_pages,
                'has_next': page < total_pages,
                'has_prev': page > 1
            },
            'filters': {
                'severity': severity_filter,
                'status': status_filter,
                'hours': hours
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error listing alerts: {e}")
        return jsonify({
            'success': False,
            'error': 'Failed to retrieve alerts'
        }), 500


@alerts_bp.route('/<alert_id>', methods=['GET'])
def get_alert_details(alert_id):
    """
    Get detailed information about a specific alert
    
    Parameters:
        alert_id (str): Unique alert identifier
    
    Returns:
        JSON response with alert details
    """
    try:
        alert = load_alert_by_id(alert_id)
        
        if not alert:
            return jsonify({
                'success': False,
                'error': 'Alert not found'
            }), 404
        
        return jsonify({
            'success': True,
            'alert': alert
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting alert details: {e}")
        return jsonify({
            'success': False,
            'error': 'Failed to retrieve alert details'
        }), 500


@alerts_bp.route('/<alert_id>/status', methods=['PUT'])
def update_alert_status(alert_id):
    """
    Update alert status (new, investigating, resolved)
    
    Parameters:
        alert_id (str): Unique alert identifier
    
    Request Body:
        status (str): New status
        reason (str): Reason for status change
        analyst (str): Analyst making the change
    
    Returns:
        JSON response confirming status update
    """
    try:
        data = request.get_json()
        new_status = data.get('status')
        reason = data.get('reason', '')
        analyst = data.get('analyst', 'Unknown')
        
        if not new_status or new_status not in ['new', 'investigating', 'resolved']:
            return jsonify({
                'success': False,
                'error': 'Invalid status. Must be: new, investigating, or resolved'
            }), 400
        
        # Load alert
        alert = load_alert_by_id(alert_id)
        if not alert:
            return jsonify({
                'success': False,
                'error': 'Alert not found'
            }), 404
        
        # Update status
        alert['status'] = new_status
        alert['status_updated_at'] = datetime.utcnow().isoformat()
        alert['status_updated_by'] = analyst
        alert['status_reason'] = reason
        
        # Save updated alert
        save_alert(alert)
        
        return jsonify({
            'success': True,
            'message': f'Alert status updated to {new_status}',
            'alert_id': alert_id,
            'new_status': new_status
        }), 200
        
    except Exception as e:
        logger.error(f"Error updating alert status: {e}")
        return jsonify({
            'success': False,
            'error': 'Failed to update alert status'
        }), 500


@alerts_bp.route('/stats', methods=['GET'])
def get_alert_statistics():
    """
    Get alert statistics and metrics
    
    Query Parameters:
        hours (int): Time window in hours (default: 24)
    
    Returns:
        JSON response with alert statistics
    """
    try:
        hours = int(request.args.get('hours', 24))
        
        # Load all alerts
        alerts = load_alerts_from_storage(hours)
        
        # Calculate statistics
        stats = calculate_alert_statistics(alerts)
        
        return jsonify({
            'success': True,
            'stats': stats,
            'timeframe_hours': hours
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting alert statistics: {e}")
        return jsonify({
            'success': False,
            'error': 'Failed to retrieve alert statistics'
        }), 500


def load_alerts_from_storage(hours=24, severity_filter=None, status_filter=None):
    """Load alerts from file storage with filtering"""
    alerts = []
    
    try:
        # Get time cutoff
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        # Get all alert files
        alert_files = glob.glob(os.path.join(ALERT_STORAGE_DIR, "*.json"))
        
        for filepath in alert_files:
            try:
                # Check file modification time
                file_time = datetime.fromtimestamp(os.path.getmtime(filepath))
                if file_time < cutoff_time:
                    continue
                
                # Load alert data
                with open(filepath, 'r') as f:
                    alert = json.load(f)
                
                # Apply filters
                if severity_filter and alert.get('severity') != severity_filter:
                    continue
                
                if status_filter and alert.get('status', 'new') != status_filter:
                    continue
                
                alerts.append(alert)
                
            except Exception as e:
                logger.warning(f"Error loading alert file {filepath}: {e}")
                continue
        
        return alerts
        
    except Exception as e:
        logger.error(f"Error loading alerts from storage: {e}")
        return []


def load_alert_by_id(alert_id):
    """Load specific alert by ID"""
    try:
        filepath = os.path.join(ALERT_STORAGE_DIR, f"{alert_id}.json")
        
        if not os.path.exists(filepath):
            return None
        
        with open(filepath, 'r') as f:
            return json.load(f)
            
    except Exception as e:
        logger.error(f"Error loading alert {alert_id}: {e}")
        return None


def save_alert(alert):
    """Save alert to file storage"""
    try:
        alert_id = alert['alert_id']
        filepath = os.path.join(ALERT_STORAGE_DIR, f"{alert_id}.json")
        
        with open(filepath, 'w') as f:
            json.dump(alert, f, indent=2, default=str)
        
        logger.info(f"Alert saved: {alert_id}")
        
    except Exception as e:
        logger.error(f"Error saving alert: {e}")


def calculate_alert_statistics(alerts):
    """Calculate statistics from alerts"""
    total_alerts = len(alerts)
    
    # Severity distribution
    severity_dist = {'critical': 0, 'high': 0, 'medium': 0, 'low': 0}
    
    # Status distribution
    status_dist = {'new': 0, 'investigating': 0, 'resolved': 0}
    
    # Rule distribution
    rule_dist = {}
    
    # Host distribution
    host_dist = {}
    
    for alert in alerts:
        # Severity
        severity = alert.get('severity', 'low')
        if severity in severity_dist:
            severity_dist[severity] += 1
        
        # Status
        status = alert.get('status', 'new')
        if status in status_dist:
            status_dist[status] += 1
        
        # Rules
        rule_name = alert.get('rule_name', 'Unknown')
        rule_dist[rule_name] = rule_dist.get(rule_name, 0) + 1
        
        # Hosts
        host = alert.get('target_host', 'Unknown')
        host_dist[host] = host_dist.get(host, 0) + 1
    
    # Top items
    top_rules = sorted(rule_dist.items(), key=lambda x: x[1], reverse=True)[:10]
    top_hosts = sorted(host_dist.items(), key=lambda x: x[1], reverse=True)[:10]
    
    return {
        'total_alerts': total_alerts,
        'severity_distribution': severity_dist,
        'status_distribution': status_dist,
        'top_rules': [{'rule': rule, 'count': count} for rule, count in top_rules],
        'top_hosts': [{'host': host, 'count': count} for host, count in top_hosts],
        'processing_rate': round((status_dist['resolved'] / total_alerts * 100) if total_alerts > 0 else 0, 1)
    }


# Register blueprint
app.register_blueprint(alerts_bp)

# Health check endpoint
@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'new_soc_alert_api',
        'timestamp': datetime.utcnow().isoformat()
    }), 200

# Root endpoint
@app.route('/', methods=['GET'])
def root():
    """Root endpoint"""
    return jsonify({
        'message': 'New SOC Platform - Alert Management API',
        'endpoints': {
            'list_alerts': '/api/alerts/',
            'alert_details': '/api/alerts/<alert_id>',
            'update_status': '/api/alerts/<alert_id>/status',
            'statistics': '/api/alerts/stats',
            'health': '/health'
        }
    }), 200

if __name__ == '__main__':
    print("🚀 Starting New SOC Platform - Alert Management API")
    print(f"📋 Alert Storage: {ALERT_STORAGE_DIR}")
    print("📊 Available endpoints:")
    print("   • GET  /api/alerts/ - List alerts")
    print("   • GET  /api/alerts/<id> - Alert details")
    print("   • PUT  /api/alerts/<id>/status - Update status")
    print("   • GET  /api/alerts/stats - Statistics")
    
    # Run the Flask app
    app.run(
        host='0.0.0.0',
        port=5002,  # Different port for alert management
        debug=True
    )