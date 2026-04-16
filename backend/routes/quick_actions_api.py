"""
Quick Actions API - Backend endpoints for frontend quick actions
Provides bulk operations, action logging, and workflow automation
"""
from flask import Blueprint, jsonify, request
from datetime import datetime, timedelta
import logging
import json
import uuid
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

quick_actions_bp = Blueprint('quick_actions', __name__, url_prefix='/api/quick-actions')

# In-memory storage for action logs (replace with database in production)
action_logs = []
workflow_automations = []

def log_action(action_type: str, alert_id: str, analyst: str, details: Dict = None):
    """Log quick action for audit trail"""
    action_log = {
        'log_id': str(uuid.uuid4()),
        'action_type': action_type,
        'alert_id': alert_id,
        'analyst': analyst,
        'timestamp': datetime.utcnow().isoformat(),
        'details': details or {},
        'status': 'completed'
    }
    
    action_logs.append(action_log)
    
    # Keep logs limited to last 1000 entries
    if len(action_logs) > 1000:
        action_logs[:] = action_logs[-1000:]
    
    return action_log

@quick_actions_bp.route('/alerts/<alert_id>/assign', methods=['POST'])
def quick_assign_alert(alert_id: str):
    """Quick assign alert to analyst"""
    try:
        data = request.get_json(silent=True) or {}
        analyst = data.get('analyst')
        reason = data.get('reason', 'Quick assignment')
        
        if not analyst:
            return jsonify({
                'success': False,
                'error': 'Missing analyst parameter'
            }), 400
        
        # For the current system, we'll log the assignment and return success
        # The actual alert assignment is handled by the frontend state management
        # and the Wazuh indexer integration
        
        # Log the action
        action_log = log_action('assign', alert_id, analyst, {
            'reason': reason,
            'method': 'quick_action'
        })
        
        # Update analyst workload (if analyst workload API is available)
        try:
            from routes.analyst_workload_api import update_analyst_activity
            update_analyst_activity(analyst, 'assignment', {'alert_id': alert_id})
        except ImportError:
            logger.warning("Analyst workload API not available")
        
        # Update alert read status to mark as assigned
        try:
            from database.db_config import SessionLocal
            from database.models import AlertReadStatus
            db = SessionLocal()
            
            # Check if alert read status already exists
            existing_status = db.query(AlertReadStatus).filter(
                AlertReadStatus.alert_id == alert_id
            ).first()
            
            if not existing_status:
                # Create new read status record
                read_status = AlertReadStatus(
                    alert_id=alert_id,
                    read_by=analyst,
                    read_at=datetime.utcnow(),
                    action='assigned'
                )
                db.add(read_status)
                logger.info(f"Created alert read status for {alert_id} assigned to {analyst}")
            else:
                # Update existing status
                existing_status.read_by = analyst
                existing_status.read_at = datetime.utcnow()
                existing_status.action = 'assigned'
                logger.info(f"Updated alert read status for {alert_id} assigned to {analyst}")
            
            db.commit()
            db.close()
            
            # Invalidate cache to reflect assignment immediately
            try:
                from services.unified_alert_service import unified_alert_service
                unified_alert_service.invalidate_cache('triage_')
                logger.info(f"Invalidated triage cache for alert {alert_id}")
            except Exception as cache_error:
                logger.warning(f"Could not invalidate cache: {cache_error}")
            
        except Exception as db_error:
            logger.warning(f"Could not update alert read status: {db_error}")
            # Don't fail the assignment if we can't update the read status
        
        return jsonify({
            'success': True,
            'message': f'Alert {alert_id} assigned to {analyst}',
            'action_log_id': action_log['log_id'],
            'timestamp': action_log['timestamp'],
            'alert_id': alert_id,
            'assigned_to': analyst,
            'note': 'Assignment tracked in system. Alert status updated in frontend.'
        })
        
    except Exception as e:
        logger.error(f"Quick assign error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@quick_actions_bp.route('/alerts/<alert_id>/escalate', methods=['POST'])
def quick_escalate_alert(alert_id: str):
    """Quick escalate alert to incident"""
    try:
        data = request.get_json(silent=True) or {}
        title = data.get('title')
        description = data.get('description', 'Quick escalation from alert triage')
        analyst = data.get('analyst', 'escalation_team')
        
        if not title:
            return jsonify({
                'success': False,
                'error': 'Missing title parameter'
            }), 400
        
        # Generate incident ID
        incident_id = f"INC-{datetime.utcnow().strftime('%Y%m%d')}-{len(action_logs) + 1:03d}"
        
        # Log the action
        action_log = log_action('escalate', alert_id, analyst, {
            'incident_id': incident_id,
            'title': title,
            'description': description,
            'method': 'quick_action'
        })
        
        # In a real implementation, this would create an incident in the database
        # For now, we'll just log and return success
        
        return jsonify({
            'success': True,
            'message': f'Alert {alert_id} escalated to incident {incident_id}',
            'incident_id': incident_id,
            'action_log_id': action_log['log_id'],
            'timestamp': action_log['timestamp']
        })
        
    except Exception as e:
        logger.error(f"Quick escalate error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@quick_actions_bp.route('/alerts/<alert_id>/dismiss', methods=['POST'])
def quick_dismiss_alert(alert_id: str):
    """Quick dismiss/alert resolution"""
    try:
        data = request.get_json(silent=True) or {}
        reason = data.get('reason', 'Quick resolution')
        analyst = data.get('analyst', 'system')
        
        # Log the action
        action_log = log_action('dismiss', alert_id, analyst, {
            'reason': reason,
            'method': 'quick_action',
            'resolution_type': 'dismissed'
        })
        
        # Update analyst workload
        try:
            from routes.analyst_workload_api import update_analyst_activity
            update_analyst_activity(analyst, 'resolution', {
                'alert_id': alert_id,
                'response_time': 0  # Quick dismiss has minimal response time
            })
        except ImportError:
            logger.warning("Analyst workload API not available")
        
        return jsonify({
            'success': True,
            'message': f'Alert {alert_id} dismissed',
            'action_log_id': action_log['log_id'],
            'timestamp': action_log['timestamp']
        })
        
    except Exception as e:
        logger.error(f"Quick dismiss error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@quick_actions_bp.route('/alerts/<alert_id>/ignore', methods=['POST'])
def quick_ignore_alert(alert_id: str):
    """Quick ignore alert"""
    try:
        data = request.get_json(silent=True) or {}
        reason = data.get('reason', 'Quick ignore')
        analyst = data.get('analyst', 'system')
        duration = data.get('duration', '24h')  # Default ignore for 24 hours
        
        # Log the action
        action_log = log_action('ignore', alert_id, analyst, {
            'reason': reason,
            'duration': duration,
            'method': 'quick_action'
        })
        
        return jsonify({
            'success': True,
            'message': f'Alert {alert_id} ignored for {duration}',
            'action_log_id': action_log['log_id'],
            'timestamp': action_log['timestamp']
        })
        
    except Exception as e:
        logger.error(f"Quick ignore error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

def _execute_action(alert_id: str, action: str, params: Dict[str, Any], analyst: str) -> Dict[str, Any]:
    """Execute an action without calling Flask route handlers."""
    if action == 'assign':
        target = params.get('analyst')
        if not target:
            raise ValueError('Missing analyst parameter')
        return {'message': f'Alert {alert_id} assigned to {target}'}
    if action == 'escalate':
        title = params.get('title')
        if not title:
            raise ValueError('Missing title parameter')
        incident_id = f"INC-{datetime.utcnow().strftime('%Y%m%d')}-{len(action_logs) + 1:03d}"
        return {'message': f'Alert {alert_id} escalated to incident {incident_id}', 'incident_id': incident_id}
    if action == 'dismiss':
        return {'message': f'Alert {alert_id} dismissed'}
    if action == 'ignore':
        duration = params.get('duration', '24h')
        return {'message': f'Alert {alert_id} ignored for {duration}'}
    if action == 'false_positive':
        return {'message': f'Alert {alert_id} marked as false positive'}
    raise ValueError(f'Unsupported action: {action}')

@quick_actions_bp.route('/alerts/<alert_id>/false-positive', methods=['POST'])
def quick_false_positive(alert_id: str):
    """Quick mark as false positive"""
    try:
        data = request.get_json(silent=True) or {}
        reason = data.get('reason', 'Quick false positive classification')
        analyst = data.get('analyst', 'system')
        
        # Log the action
        action_log = log_action('false_positive', alert_id, analyst, {
            'reason': reason,
            'method': 'quick_action'
        })
        
        # Update false positive engine if available
        try:
            from services.false_positive_engine import false_positive_engine
            from core.wazuh_client import WazuhClient

            client = WazuhClient()
            alert_source = None

            # alert_id format from triage: WAZUH-{rule_id}-{doc_id_prefix}
            parts = (alert_id or '').split('-')
            if (alert_id or '').startswith('WAZUH-') and len(parts) >= 3:
                doc_id_prefix = parts[2]
                hits = client.search_alert_by_doc_id_prefix(doc_id_prefix, hours=720)
                if hits:
                    alert_source = (hits[0] or {}).get('_source') or None

            if not alert_source:
                logger.warning(f"False positive learning: unable to resolve alert source for {alert_id}")
            else:
                fp_alert_data = {
                    'alert_id': alert_id,
                    'rule_id': str((alert_source.get('rule') or {}).get('id') or ''),
                    'source_ip': ((alert_source.get('data') or {}).get('srcip') or (alert_source.get('data') or {}).get('src_ip')),
                    'destination_ip': ((alert_source.get('data') or {}).get('dstip') or (alert_source.get('data') or {}).get('dst_ip')),
                    'username': ((alert_source.get('data') or {}).get('dstuser') or (alert_source.get('data') or {}).get('srcuser') or (alert_source.get('data') or {}).get('user')),
                    'process_name': ((alert_source.get('data') or {}).get('process_name')),
                }
                pattern_id = false_positive_engine.learn_false_positive(fp_alert_data, analyst=analyst)
                logger.info(f"False positive pattern learned {pattern_id} for alert {alert_id}")
        except ImportError:
            logger.warning("False positive engine not available")
        except Exception as fp_err:
            logger.warning(f"False positive learning failed for {alert_id}: {fp_err}")
        
        return jsonify({
            'success': True,
            'message': f'Alert {alert_id} marked as false positive',
            'action_log_id': action_log['log_id'],
            'timestamp': action_log['timestamp']
        })
        
    except Exception as e:
        logger.error(f"Quick false positive error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@quick_actions_bp.route('/bulk', methods=['POST'])
def bulk_actions():
    """Perform bulk actions on multiple alerts"""
    try:
        data = request.get_json(silent=True) or {}
        alert_ids = data.get('alert_ids', [])
        action = data.get('action')
        action_params = data.get('params', {})
        analyst = data.get('analyst', 'system')
        
        if not alert_ids or not action:
            return jsonify({
                'success': False,
                'error': 'Missing alert_ids or action parameter'
            }), 400
        
        # Validate action
        valid_actions = ['assign', 'escalate', 'dismiss', 'ignore', 'false_positive']
        if action not in valid_actions:
            return jsonify({
                'success': False,
                'error': f'Invalid action. Must be one of: {valid_actions}'
            }), 400
        
        # Process bulk action
        results = []
        errors = []
        
        for alert_id in alert_ids:
            try:
                payload = {**action_params, 'analyst': analyst}
                action_result = _execute_action(alert_id, action, payload, analyst)
                log_action(action, alert_id, analyst, {'method': 'bulk_action', **payload})
                results.append({
                    'alert_id': alert_id,
                    'status': 'success',
                    'result': action_result
                })
                    
            except Exception as e:
                errors.append({
                    'alert_id': alert_id,
                    'status': 'error',
                    'error': str(e)
                })
        
        # Log bulk action
        bulk_log = log_action('bulk', 'multiple', analyst, {
            'action': action,
            'alert_count': len(alert_ids),
            'success_count': len(results),
            'error_count': len(errors),
            'method': 'bulk_action'
        })
        
        return jsonify({
            'success': True,
            'message': f'Bulk {action} completed',
            'results': {
                'processed': len(alert_ids),
                'successful': len(results),
                'failed': len(errors),
                'success_rate': (len(results) / len(alert_ids)) * 100 if alert_ids else 0
            },
            'details': {
                'successful_operations': results,
                'failed_operations': errors
            },
            'bulk_log_id': bulk_log['log_id'],
            'timestamp': bulk_log['timestamp']
        })
        
    except Exception as e:
        logger.error(f"Bulk action error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@quick_actions_bp.route('/history', methods=['GET'])
def get_action_history():
    """Get quick action history with filtering"""
    try:
        # Get query parameters
        action_type = request.args.get('action_type')
        analyst = request.args.get('analyst')
        alert_id = request.args.get('alert_id')
        limit = int(request.args.get('limit', 50))
        offset = int(request.args.get('offset', 0))
        
        # Filter action logs
        filtered_logs = []
        for log in action_logs:
            if action_type and log.get('action_type') != action_type:
                continue
            if analyst and log.get('analyst') != analyst:
                continue
            if alert_id and log.get('alert_id') != alert_id:
                continue
            filtered_logs.append(log)
        
        # Sort by timestamp (newest first)
        filtered_logs.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
        
        # Paginate
        total = len(filtered_logs)
        logs = filtered_logs[offset:offset + limit]
        
        return jsonify({
            'success': True,
            'action_history': logs,
            'pagination': {
                'total': total,
                'limit': limit,
                'offset': offset,
                'has_more': offset + limit < total
            },
            'filters_applied': {
                'action_type': action_type,
                'analyst': analyst,
                'alert_id': alert_id
            }
        })
        
    except Exception as e:
        logger.error(f"Get action history error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@quick_actions_bp.route('/analytics', methods=['GET'])
def get_action_analytics():
    """Get quick action analytics and metrics"""
    try:
        # Calculate metrics
        total_actions = len(action_logs)
        
        # Action type distribution
        action_counts = {}
        for log in action_logs:
            action_type = log.get('action_type', 'unknown')
            action_counts[action_type] = action_counts.get(action_type, 0) + 1
        
        # Recent activity (last 24 hours)
        cutoff = datetime.utcnow() - timedelta(hours=24)
        recent_actions = [
            log for log in action_logs
            if datetime.fromisoformat(log['timestamp']) > cutoff
        ]
        
        # Analyst activity
        analyst_counts = {}
        for log in action_logs:
            analyst = log.get('analyst', 'unknown')
            analyst_counts[analyst] = analyst_counts.get(analyst, 0) + 1
        
        return jsonify({
            'success': True,
            'analytics': {
                'total_actions': total_actions,
                'action_distribution': action_counts,
                'recent_24h': len(recent_actions),
                'analyst_activity': analyst_counts,
                'most_common_action': max(action_counts.items(), key=lambda x: x[1])[0] if action_counts else None,
                'last_updated': datetime.utcnow().isoformat()
            }
        })
        
    except Exception as e:
        logger.error(f"Get action analytics error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
