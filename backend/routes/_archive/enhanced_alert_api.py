"""
Enhanced Alert Management API
Individual alert tracking, assignment, and investigation workflow
"""
from flask import Blueprint, request, jsonify
from typing import Dict, Any, List
import logging
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from services.alert_management_service import alert_management_service

logger = logging.getLogger(__name__)

# Create Blueprint
enhanced_alert_api = Blueprint('enhanced_alert_api', __name__, url_prefix='/api/alerts')

@enhanced_alert_api.route('/<alert_id>/assign', methods=['POST'])
def assign_alert(alert_id: str):
    """
    Assign specific alert to analyst
    
    Request Body:
        {
            "analyst": "analyst_username",
            "reason": "Optional reason for assignment"
        }
    """
    try:
        data = request.get_json()
        if not data or 'analyst' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required field: analyst'
            }), 400
        
        analyst = data['analyst']
        reason = data.get('reason', '')
        
        result = alert_management_service.assign_alert(alert_id, analyst, reason)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 404 if 'not found' in result.get('error', '').lower() else 400
            
    except Exception as e:
        logger.error(f"Error assigning alert {alert_id}: {e}")
        return jsonify({
            'success': False,
            'error': 'Failed to assign alert',
            'message': str(e)
        }), 500

@enhanced_alert_api.route('/<alert_id>/status', methods=['PUT'])
def update_alert_status(alert_id: str):
    """
    Update alert investigation status
    
    Request Body:
        {
            "status": "investigating|analyzed|resolved|false_positive|escalated",
            "analyst": "analyst_username",
            "notes": "Optional investigation notes"
        }
    """
    try:
        data = request.get_json()
        if not data or 'status' not in data or 'analyst' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required fields: status, analyst'
            }), 400
        
        status = data['status']
        analyst = data['analyst']
        notes = data.get('notes', '')
        
        result = alert_management_service.update_alert_status(alert_id, status, analyst, notes)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 404 if 'not found' in result.get('error', '').lower() else 400
            
    except Exception as e:
        logger.error(f"Error updating alert status {alert_id}: {e}")
        return jsonify({
            'success': False,
            'error': 'Failed to update alert status',
            'message': str(e)
        }), 500

@enhanced_alert_api.route('/<alert_id>/notes', methods=['POST'])
def add_investigation_note(alert_id: str):
    """
    Add investigation note to specific alert
    
    Request Body:
        {
            "analyst": "analyst_username",
            "note": "Investigation findings or actions taken",
            "note_type": "investigation|analysis|action|escalation"
        }
    """
    try:
        data = request.get_json()
        if not data or 'analyst' not in data or 'note' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required fields: analyst, note'
            }), 400
        
        analyst = data['analyst']
        note = data['note']
        note_type = data.get('note_type', 'investigation')
        
        result = alert_management_service.add_alert_investigation_note(alert_id, analyst, note, note_type)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 404 if 'not found' in result.get('error', '').lower() else 400
            
    except Exception as e:
        logger.error(f"Error adding note to alert {alert_id}: {e}")
        return jsonify({
            'success': False,
            'error': 'Failed to add investigation note',
            'message': str(e)
        }), 500

@enhanced_alert_api.route('/<alert_id>/timeline', methods=['GET'])
def get_alert_timeline(alert_id: str):
    """Get investigation timeline for specific alert"""
    try:
        timeline = alert_management_service.get_alert_timeline(alert_id)
        
        return jsonify({
            'success': True,
            'alert_id': alert_id,
            'timeline': timeline,
            'total_events': len(timeline)
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting timeline for alert {alert_id}: {e}")
        return jsonify({
            'success': False,
            'error': 'Failed to get alert timeline',
            'message': str(e)
        }), 500

@enhanced_alert_api.route('/server/<incident_id>/<target_host>', methods=['GET'])
def get_alerts_by_server(incident_id: str, target_host: str):
    """Get all alerts for specific server in an incident"""
    try:
        alerts = alert_management_service.get_alerts_by_server(incident_id, target_host)
        
        return jsonify({
            'success': True,
            'incident_id': incident_id,
            'target_host': target_host,
            'alerts': alerts,
            'total_alerts': len(alerts)
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting alerts for server {target_host}: {e}")
        return jsonify({
            'success': False,
            'error': 'Failed to get server alerts',
            'message': str(e)
        }), 500

@enhanced_alert_api.route('/investigation-summary/<incident_id>', methods=['GET'])
def get_investigation_summary(incident_id: str):
    """Get investigation summary showing progress per server/alert"""
    try:
        summary = alert_management_service.get_investigation_summary(incident_id)
        
        if summary['success']:
            return jsonify(summary), 200
        else:
            return jsonify(summary), 500
            
    except Exception as e:
        logger.error(f"Error getting investigation summary for {incident_id}: {e}")
        return jsonify({
            'success': False,
            'error': 'Failed to get investigation summary',
            'message': str(e)
        }), 500

@enhanced_alert_api.route('/bulk-assign', methods=['POST'])
def bulk_assign_alerts():
    """
    Bulk assign multiple alerts to analysts
    
    Request Body:
        {
            "assignments": [
                {
                    "alert_id": "ALERT-001",
                    "analyst": "analyst1",
                    "reason": "Server expertise"
                },
                {
                    "alert_id": "ALERT-002", 
                    "analyst": "analyst2"
                }
            ]
        }
    """
    try:
        data = request.get_json()
        if not data or 'assignments' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required field: assignments'
            }), 400
        
        assignments = data['assignments']
        results = []
        
        for assignment in assignments:
            if 'alert_id' not in assignment or 'analyst' not in assignment:
                results.append({
                    'alert_id': assignment.get('alert_id', 'unknown'),
                    'success': False,
                    'error': 'Missing alert_id or analyst'
                })
                continue
            
            result = alert_management_service.assign_alert(
                assignment['alert_id'],
                assignment['analyst'],
                assignment.get('reason', '')
            )
            results.append(result)
        
        successful = sum(1 for r in results if r['success'])
        
        return jsonify({
            'success': True,
            'total_assignments': len(assignments),
            'successful_assignments': successful,
            'failed_assignments': len(assignments) - successful,
            'results': results
        }), 200
        
    except Exception as e:
        logger.error(f"Error in bulk assignment: {e}")
        return jsonify({
            'success': False,
            'error': 'Failed to process bulk assignment',
            'message': str(e)
        }), 500