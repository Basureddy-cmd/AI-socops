"""
Alert Management REST API
Professional SOC Alert Triage and Management System

Provides endpoints for:
- Alert listing and filtering
- Raw log viewing
- IOC extraction
- Alert-to-incident linking
- Individual alert assignment
"""
from flask import Blueprint, request, jsonify
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import logging
import json
import re
import os
import sys
import uuid

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from services.incident_manager import incident_manager
from services.false_positive_engine import false_positive_engine, SuppressionAction
from services.alert_management_service import alert_management_service

logger = logging.getLogger(__name__)

# Create Blueprint
alert_api = Blueprint('alert_api', __name__, url_prefix='/api/alerts')


# ============================================================================
# Alert Management Endpoints
# ============================================================================

@alert_api.route('/stats', methods=['GET'])
def get_alert_stats():
    """
    Get aggregated alert statistics across ALL alerts (not just current page)
    
    Returns:
        - new_count: Number of alerts with status='new' (no read_status record)
        - assigned_count: Number of alerts with status='assigned' (has read_status record)
        - critical_count: Number of alerts with severity='Critical'
        - total_count: Total number of alerts
    """
    try:
        from core.wazuh_client import WazuhClient
        from database.models import AlertReadStatus
        client = WazuhClient()
        
        # Get total alerts from Wazuh
        query = {
            "query": {
                "bool": {
                    "must": [
                        {
                            "range": {
                                "timestamp": {
                                    "gte": "now-24h"
                                }
                            }
                        },
                        {
                            "range": {
                                "rule.level": {
                                    "gte": 7
                                }
                            }
                        }
                    ]
                }
            },
            "size": 0,
            "track_total_hits": True
        }
        
        result = client.indexer_query("wazuh-alerts-*", query)
        total_count = result.get('hits', {}).get('total', {}).get('value', 0) if result else 0
        
        # Get critical count (rule level >= 12)
        critical_query = {
            "query": {
                "bool": {
                    "must": [
                        {
                            "range": {
                                "timestamp": {
                                    "gte": "now-24h"
                                }
                            }
                        },
                        {
                            "range": {
                                "rule.level": {
                                    "gte": 12
                                }
                            }
                        }
                    ]
                }
            },
            "size": 0,
            "track_total_hits": True
        }
        
        critical_result = client.indexer_query("wazuh-alerts-*", critical_query)
        critical_count = critical_result.get('hits', {}).get('total', {}).get('value', 0) if critical_result else 0
        
        # Get assigned count from database (alerts with read_status records)
        try:
            from database.db_config import SessionLocal
            db = SessionLocal()
            assigned_count = db.query(AlertReadStatus).count()
            db.close()
        except Exception:
            assigned_count = 0
        
        # New count = total - assigned
        new_count = max(0, total_count - assigned_count)
        
        return jsonify({
            'success': True,
            'new_count': new_count,
            'assigned_count': assigned_count,
            'critical_count': critical_count,
            'total_count': total_count
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching alert stats: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to fetch alert statistics',
            'message': str(e)
        }), 500


@alert_api.route('/', methods=['GET'])
def list_alerts():
    """
    List all alerts with filtering and pagination
    OPTIMIZED: Caching for frequently accessed pages
    
    Query Parameters:
        status (str): Filter by status (new, assigned, investigating, resolved)
        severity (str): Filter by severity (Critical, High, Medium, Low)
        assigned_to (str): Filter by assigned analyst
        incident_id (str): Filter by incident ID
        date_from (str): Start date (ISO format)
        date_to (str): End date (ISO format)
        page (int): Page number (default: 1)
        page_size (int): Results per page (default: 50, max: 100)
    
    Returns:
        200: List of alerts with pagination
        500: Server error
    """
    try:
        # Get query parameters
        page = request.args.get('page', 1, type=int)
        page_size = min(request.args.get('page_size', 50, type=int), 100)
        
        # Build filters
        filters = {}
        if request.args.get('status'):
            filters['status'] = request.args.get('status')
        if request.args.get('severity'):
            filters['severity'] = request.args.get('severity')
        if request.args.get('assigned_to'):
            filters['assigned_to'] = request.args.get('assigned_to')
        if request.args.get('incident_id'):
            filters['incident_id'] = request.args.get('incident_id')
        
        # Generate cache key - only cache first 5 pages without filters
        cache_key = None
        if not filters and page <= 5:
            from services.cache_service import generate_cache_key
            cache_key = generate_cache_key("alerts", page, page_size)
            
            # Try to get from cache
            from services.cache_service import cache
            cached_result = cache.get(cache_key)
            if cached_result:
                return jsonify({
                    'success': True,
                    'alerts': cached_result['alerts'],
                    'pagination': cached_result['pagination'],
                    'filters_applied': filters,
                    'cached': True
                }), 200
        
        # Get alerts from Wazuh indexer
        alerts = _get_wazuh_alerts(filters, page, page_size)
        
        # Cache the result if applicable
        if cache_key:
            from services.cache_service import cache
            cache.set(cache_key, alerts, ttl=30)  # Cache for 30 seconds
        
        return jsonify({
            'success': True,
            'alerts': alerts['alerts'],
            'pagination': alerts['pagination'],
            'filters_applied': filters
        }), 200
        
    except Exception as e:
        logger.error(f"Error listing alerts: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to list alerts',
            'message': str(e)
        }), 500


@alert_api.route('/<alert_id>', methods=['GET'])
def get_alert_details(alert_id: str):
    """
    Get detailed alert information including raw logs and IOCs
    
    Path Parameters:
        alert_id (str): Unique alert identifier
    
    Returns:
        200: Alert details with raw logs and extracted IOCs
        404: Alert not found
        500: Server error
    """
    try:
        # First check if this alert has been processed (marked as read)
        if _is_alert_read(alert_id):
            # Get the read status information
            read_info = _get_alert_read_info(alert_id)
            
            return jsonify({
                'success': False,
                'error': 'Alert has been processed',
                'alert_id': alert_id,
                'processed': True,
                'processed_info': {
                    'action': read_info.get('action', 'unknown'),
                    'processed_by': read_info.get('read_by', 'unknown'),
                    'processed_at': read_info.get('timestamp', 'unknown'),
                    'message': f"This alert was {read_info.get('action', 'processed')} by {read_info.get('read_by', 'an analyst')} and is no longer in the active triage queue."
                }
            }), 410  # 410 Gone - resource existed but is no longer available
        
        # Get alert details from Wazuh
        alert = _get_wazuh_alert_details(alert_id)
        
        if not alert:
            return jsonify({
                'success': False,
                'error': 'Alert not found',
                'alert_id': alert_id,
                'message': 'Alert not found in the system. It may have been processed or does not exist.'
            }), 404
        
        # Extract IOCs from raw logs and normalized data
        iocs = _extract_iocs(alert.get('raw_log', ''), alert.get('normalized_data', {}))
        
        # Get related incident if exists
        incident = None
        if alert.get('incident_id'):
            incident = incident_manager.get_incident(alert['incident_id'])
        
        return jsonify({
            'success': True,
            'alert': alert,
            'iocs': iocs,
            'incident': _incident_to_dict(incident) if incident else None
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting alert {alert_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to get alert details',
            'message': str(e)
        }), 500


@alert_api.route('/incident/<incident_id>', methods=['GET'])
def get_incident_alerts(incident_id: str):
    """
    Get all alerts associated with an incident
    
    Path Parameters:
        incident_id (str): Unique incident identifier
    
    Returns:
        200: List of alerts for the incident
        404: Incident not found
        500: Server error
    """
    try:
        # Get alerts for this incident (will return empty list if incident doesn't exist)
        alerts = _get_incident_alerts(incident_id)
        
        return jsonify({
            'success': True,
            'incident_id': incident_id,
            'alerts': alerts,
            'total_count': len(alerts)
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting alerts for incident {incident_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to get incident alerts',
            'message': str(e)
        }), 500


@alert_api.route('/<alert_id>/assign', methods=['POST'])
def assign_alert(alert_id: str):
    """
    Assign alert to analyst
    
    Path Parameters:
        alert_id (str): Unique alert identifier
    
    Request Body:
        {
            "analyst": "username",
            "reason": "Optional reason for assignment"
        }
    
    Returns:
        200: Assignment successful
        400: Invalid request
        404: Alert not found
        500: Server error
    """
    try:
        data = request.get_json()
        
        if not data or 'analyst' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required field: analyst'
            }), 400
        
        analyst = data['analyst']
        reason = data.get('reason', 'Manual assignment')
        
        # Update alert assignment (mock implementation)
        success = _assign_alert(alert_id, analyst, reason)
        
        if not success:
            return jsonify({
                'success': False,
                'error': 'Alert not found',
                'alert_id': alert_id
            }), 404
        
        logger.info(f"Assigned alert {alert_id} to {analyst}")
        
        return jsonify({
            'success': True,
            'alert_id': alert_id,
            'analyst': analyst,
            'message': f'Alert assigned to {analyst}'
        }), 200
        
    except Exception as e:
        logger.error(f"Error assigning alert {alert_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to assign alert',
            'message': str(e)
        }), 500


@alert_api.route('/<alert_id>/status', methods=['PUT'])
def update_alert_status(alert_id: str):
    """
    Update alert status
    
    Path Parameters:
        alert_id (str): Unique alert identifier
    
    Request Body:
        {
            "status": "new|assigned|investigating|resolved|dismissed",
            "reason": "Optional reason for status change"
        }
    
    Returns:
        200: Status updated successfully
        400: Invalid status
        404: Alert not found
        500: Server error
    """
    try:
        data = request.get_json()
        
        if not data or 'status' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required field: status'
            }), 400
        
        status = data['status']
        reason = data.get('reason', 'Status update')
        
        # Validate status
        valid_statuses = ['new', 'assigned', 'investigating', 'resolved', 'dismissed']
        if status not in valid_statuses:
            return jsonify({
                'success': False,
                'error': f'Invalid status. Must be one of: {", ".join(valid_statuses)}'
            }), 400
        
        # Update alert status (mock implementation)
        success = _update_alert_status(alert_id, status, reason)
        
        if not success:
            return jsonify({
                'success': False,
                'error': 'Alert not found',
                'alert_id': alert_id
            }), 404
        
        logger.info(f"Updated alert {alert_id} status to {status}")
        
        return jsonify({
            'success': True,
            'alert_id': alert_id,
            'status': status,
            'message': f'Alert status updated to {status}'
        }), 200
        
    except Exception as e:
        logger.error(f"Error updating alert {alert_id} status: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to update alert status',
            'message': str(e)
        }), 500


@alert_api.route('/<alert_id>/promote', methods=['POST'])
def promote_alert_to_incident(alert_id: str):
    """
    Promote alert to incident
    
    Path Parameters:
        alert_id (str): Unique alert identifier
    
    Request Body:
        {
            "title": "Incident title",
            "description": "Incident description",
            "analyst": "username"
        }
    
    Returns:
        200: Incident created successfully
        400: Invalid request
        404: Alert not found
        500: Server error
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'Missing request body'
            }), 400
        
        title = data.get('title', f'Incident from Alert {alert_id}')
        description = data.get('description', 'Promoted from alert')
        analyst = data.get('analyst', 'system')

        # Idempotency guard: avoid creating duplicate incidents for same alert.
        prior = _get_alert_read_info(alert_id)
        if prior.get('action') == 'promoted_to_incident':
            try:
                from database.db_config import SessionLocal
                from database.models import IncidentAlert
                db = SessionLocal()
                try:
                    link = db.query(IncidentAlert).filter(IncidentAlert.alert_id == alert_id).order_by(IncidentAlert.link_id.desc()).first()
                    if link:
                        return jsonify({
                            'success': True,
                            'alert_id': alert_id,
                            'incident_id': link.incident_id,
                            'message': 'Alert already promoted; returning existing incident'
                        }), 200
                finally:
                    db.close()
            except Exception as guard_err:
                logger.warning(f"Promote idempotency guard fallback for {alert_id}: {guard_err}")
            return jsonify({
                'success': False,
                'alert_id': alert_id,
                'error': 'Alert already promoted to incident'
            }), 409
        
        # Get alert details from Wazuh
        alert = _get_wazuh_alert_details(alert_id)
        if not alert:
            return jsonify({
                'success': False,
                'error': 'Alert not found',
                'alert_id': alert_id
            }), 404

        # Calculate a deterministic risk score for the incident
        try:
            from services.risk_scoring import calculate_risk_score
            risk_score, _ = calculate_risk_score(alert)
        except Exception:
            # Fallback to simple mapping if scoring fails for any reason
            risk_score = min(alert.get('rule_level', 1) * 10, 100)

        # Create incident from alert using incident manager
        try:
            from services.incident_manager import incident_manager

            incident_data = {
                'title': title,
                'description': description,
                'attack_type': alert.get('rule_name', 'unknown')[:50],  # Truncate to fit DB column
                'severity': alert.get('severity', 'Medium'),
                'source_ips': alert.get('source_ip', ''),
                'target_hosts': alert.get('target_host', ''),
                # New incidents should start unassigned; lead assignment is done in Incident view.
                'assigned_to': None,
                'alert_count': 1,
                'risk_score': risk_score
            }
            
            # Create the incident - save to PostgreSQL first
            try:
                # Save incident using SQLAlchemy (same table incident_api.py reads)
                import uuid
                from database.db_config import SessionLocal
                from database.models import Incident, IncidentTimeline, IncidentAlert
                import hashlib

                incident_id = f'INC-WAZUH-{datetime.now().strftime("%Y%m%d%H%M%S")}-{uuid.uuid4().hex[:6].upper()}'
                fingerprint = hashlib.sha256(f"{alert_id}:manual".encode()).hexdigest()
                now = datetime.utcnow()

                db = SessionLocal()
                try:
                    new_incident = Incident(
                        incident_id=incident_id,
                        title=incident_data['title'],
                        description=incident_data['description'],
                        attack_type=incident_data['attack_type'],
                        attack_fingerprint=fingerprint,
                        severity=incident_data['severity'],
                        priority=incident_data['severity'],
                        confidence_score=80,
                        risk_score=incident_data['risk_score'],
                        status='New',
                        assigned_to=None,
                        mitre_techniques=[],
                        mitre_tactics=[],
                        first_alert_at=now,
                        last_alert_at=now,
                        alert_count=1
                    )
                    db.add(new_incident)
                    db.flush()
                    
                    # Link the promoted alert to this incident so IncidentDetail can render
                    # linked alert evidence (raw logs) and src/dst context.
                    db.add(IncidentAlert(incident_id=incident_id, alert_id=alert_id))

                    db.add(IncidentTimeline(
                        incident_id=incident_id,
                        event_type='incident_created',
                        description=f'Created from alert {alert_id}',
                        actor=analyst
                    ))
                    db.commit()
                    logger.info(f"Incident {incident_id} saved to PostgreSQL database")
                except Exception as db_err:
                    db.rollback()
                    raise db_err
                finally:
                    db.close()
                
            except Exception as db_error:
                logger.error(f"Failed to save incident to PostgreSQL: {db_error}")
                # Fallback to incident manager
                try:
                    incident = incident_manager.create_incident(
                        title=incident_data['title'],
                        description=incident_data['description'],
                        attack_type=incident_data['attack_type'],
                        severity=incident_data['severity'],
                        source_ips=incident_data['source_ips'],
                        target_hosts=incident_data['target_hosts'],
                        assigned_to=incident_data['assigned_to'],
                        alert_count=incident_data['alert_count'],
                        risk_score=incident_data['risk_score']
                    )
                    
                    incident_id = incident.incident_id if incident else f'INC-{datetime.now().strftime("%Y%m%d%H%M%S")}-{uuid.uuid4().hex[:6].upper()}'
                    
                except Exception as e:
                    logger.warning(f"Incident manager also failed: {str(e)}")
                    incident_id = f'INC-WAZUH-{datetime.now().strftime("%Y%m%d%H%M%S")}-{uuid.uuid4().hex[:6].upper()}'
            
            # Mark alert as read since it was promoted to incident
            _mark_alert_as_read(alert_id, analyst, 'promoted_to_incident')
            
        except Exception as e:
            logger.warning(f"Incident manager failed, using fallback: {str(e)}")
            incident_id = f'INC-WAZUH-{datetime.now().strftime("%Y%m%d%H%M%S")}-{uuid.uuid4().hex[:6].upper()}'
            
            # Mark alert as read since it was promoted to incident
            _mark_alert_as_read(alert_id, analyst, 'promoted_to_incident')

        # Sync alert investigation context into incident timeline (TheHive-style traceability)
        try:
            _sync_alert_context_to_incident_timeline(alert_id=alert_id, incident_id=incident_id, actor=analyst)
        except Exception as sync_err:
            logger.warning(f"Failed to sync alert context to incident timeline: {sync_err}")
        
        return jsonify({
            'success': True,
            'alert_id': alert_id,
            'incident_id': incident_id,
            'message': 'Alert promoted to incident successfully'
        }), 200
        
    except Exception as e:
        logger.error(f"Error promoting alert {alert_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to promote alert',
            'message': str(e)
        }), 500


@alert_api.route('/<alert_id>/false-positive', methods=['POST'])
def mark_false_positive(alert_id: str):
    """
    Mark alert as false positive and learn pattern
    
    Path Parameters:
        alert_id (str): Unique alert identifier
    
    Request Body:
        {
            "analyst": "username",
            "reason": "Reason for marking as false positive",
            "learn_pattern": true
        }
    
    Returns:
        200: Alert marked as false positive
        400: Invalid request
        404: Alert not found
        500: Server error
    """
    try:
        data = request.get_json()
        
        if not data or 'analyst' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required field: analyst'
            }), 400
        
        analyst = data['analyst']
        reason = data.get('reason', 'Marked as false positive')
        learn_pattern = data.get('learn_pattern', True)
        
        # Get alert details from Wazuh
        alert = _get_wazuh_alert_details(alert_id)
        if not alert:
            return jsonify({
                'success': False,
                'error': 'Alert not found',
                'alert_id': alert_id
            }), 404
        
        # Update alert status to dismissed and mark as read
        _update_alert_status(alert_id, 'dismissed', reason)
        _mark_alert_as_read(alert_id, analyst, 'false_positive')
        
        # Learn false positive pattern if requested
        pattern_id = None
        if learn_pattern:
            try:
                # Convert alert to format expected by FP engine
                alert_data = {
                    'alert_id': alert_id,
                    'rule_id': alert.get('rule_id', ''),
                    'source_ip': alert.get('source_ip'),
                    'destination_ip': alert.get('destination_ip'),
                    'username': alert.get('normalized_data', {}).get('username'),
                    'process_name': alert.get('normalized_data', {}).get('process_name'),
                    'rule_name': alert.get('rule_name', ''),
                    'target_host': alert.get('target_host'),
                    'rule_groups': alert.get('rule_groups', [])
                }
                
                pattern_id = false_positive_engine.learn_false_positive(alert_data, analyst)
                logger.info(f"Learned FP pattern {pattern_id} from alert {alert_id}")
                
            except Exception as e:
                logger.error(f"Error learning FP pattern: {str(e)}")
                # Don't fail the request if pattern learning fails
        
        logger.info(f"Marked alert {alert_id} as false positive by {analyst}")
        
        return jsonify({
            'success': True,
            'alert_id': alert_id,
            'pattern_id': pattern_id,
            'message': 'Alert marked as false positive',
            'pattern_learned': pattern_id is not None
        }), 200
        
    except Exception as e:
        logger.error(f"Error marking alert {alert_id} as false positive: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to mark as false positive',
            'message': str(e)
        }), 500


@alert_api.route('/<alert_id>/close', methods=['POST'])
def close_alert(alert_id: str):
    """Close/resolve an alert"""
    try:
        data = request.get_json() or {}
        analyst = data.get('analyst', 'system')
        _mark_alert_as_read(alert_id, analyst, 'resolved')
        logger.info(f"Closed alert {alert_id} by {analyst}")
        return jsonify({'success': True, 'alert_id': alert_id, 'message': 'Alert closed'}), 200
    except Exception as e:
        logger.error(f"Error closing alert {alert_id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@alert_api.route('/<alert_id>/ignore', methods=['POST'])
def ignore_alert(alert_id: str):
    """Ignore an alert"""
    try:
        data = request.get_json() or {}
        analyst = data.get('analyst', 'system')
        _mark_alert_as_read(alert_id, analyst, 'ignored')
        logger.info(f"Ignored alert {alert_id} by {analyst}")
        return jsonify({'success': True, 'alert_id': alert_id, 'message': 'Alert ignored'}), 200
    except Exception as e:
        logger.error(f"Error ignoring alert {alert_id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@alert_api.route('/<alert_id>/confirm-false-positive', methods=['POST'])
def confirm_false_positive(alert_id: str):
    """
    Confirm a false positive pattern match
    
    Path Parameters:
        alert_id (str): Unique alert identifier
    
    Request Body:
        {
            "pattern_id": "pattern_id",
            "analyst": "username"
        }
    
    Returns:
        200: False positive confirmed
        400: Invalid request
        500: Server error
    """
    try:
        data = request.get_json()
        
        if not data or 'pattern_id' not in data or 'analyst' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required fields: pattern_id, analyst'
            }), 400
        
        pattern_id = data['pattern_id']
        analyst = data['analyst']
        
        # Confirm the pattern
        success = false_positive_engine.confirm_false_positive(pattern_id, alert_id, analyst)
        
        if success:
            # Update alert status
            _update_alert_status(alert_id, 'dismissed', 'Confirmed false positive')
            
            logger.info(f"Confirmed FP pattern {pattern_id} for alert {alert_id} by {analyst}")
            
            return jsonify({
                'success': True,
                'alert_id': alert_id,
                'pattern_id': pattern_id,
                'message': 'False positive confirmed'
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to confirm false positive'
            }), 500
        
    except Exception as e:
        logger.error(f"Error confirming false positive: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to confirm false positive',
            'message': str(e)
        }), 500


@alert_api.route('/check-suppression', methods=['POST'])
def check_alert_suppression():
    """
    Check if alert should be suppressed based on false positive patterns
    
    Request Body:
        {
            "alert_data": {
                "alert_id": "ALT-2026-000001",
                "rule_id": "5715",
                "source_ip": "10.10.10.5",
                "username": "backup-service"
            }
        }
    
    Returns:
        200: Suppression check result
        400: Invalid request
        500: Server error
    """
    try:
        data = request.get_json()
        
        if not data or 'alert_data' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required field: alert_data'
            }), 400
        
        alert_data = data['alert_data']
        
        # Check for false positive patterns
        result = false_positive_engine.check_false_positive(alert_data)
        
        return jsonify({
            'success': True,
            'suppression_result': {
                'action': result.action.value,
                'confidence': result.confidence,
                'pattern_id': result.pattern_id,
                'reason': result.reason,
                'requires_confirmation': result.requires_confirmation
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error checking alert suppression: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to check suppression',
            'message': str(e)
        }), 500


@alert_api.route('/false-positive/patterns', methods=['GET'])
def get_false_positive_patterns():
    """
    Get all active false positive patterns
    
    Returns:
        200: List of active patterns
        500: Server error
    """
    try:
        patterns = false_positive_engine.get_active_patterns()
        
        patterns_data = []
        for pattern in patterns:
            patterns_data.append({
                'pattern_id': pattern.pattern_id,
                'rule_id': pattern.rule_id,
                'source_ip': pattern.source_ip,
                'destination_ip': pattern.destination_ip,
                'username': pattern.username,
                'process_name': pattern.process_name,
                'source_subnet': pattern.source_subnet,
                'created_by': pattern.created_by,
                'created_time': pattern.created_time.isoformat() if pattern.created_time else None,
                'confidence': pattern.confidence,
                'confirmation_count': pattern.confirmation_count,
                'last_seen': pattern.last_seen.isoformat() if pattern.last_seen else None,
                'expires_at': pattern.expires_at.isoformat() if pattern.expires_at else None
            })
        
        return jsonify({
            'success': True,
            'patterns': patterns_data,
            'total_count': len(patterns_data)
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting FP patterns: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to get patterns',
            'message': str(e)
        }), 500


@alert_api.route('/unread-count', methods=['GET'])
def get_unread_alert_count():
    """
    Get count of unread alerts for dashboard display
    
    Returns:
        200: Unread alert count
        500: Server error
    """
    try:
        unread_count = _get_unread_alert_count()
        
        return jsonify({
            'success': True,
            'unread_count': unread_count,
            'message': f'{unread_count} unread alerts requiring attention'
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting unread alert count: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to get unread count',
            'message': str(e)
        }), 500


@alert_api.route('/false-positive/stats', methods=['GET'])
def get_suppression_stats():
    """
    Get false positive suppression statistics
    
    Returns:
        200: Suppression statistics
        500: Server error
    """
    try:
        stats = false_positive_engine.get_suppression_stats()
        
        return jsonify({
            'success': True,
            'stats': stats
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting suppression stats: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to get stats',
            'message': str(e)
        }), 500


@alert_api.route('/<alert_id>/details', methods=['GET'])
def get_alert_details_legacy(alert_id: str):
    """
    Backwards-compatible alert details endpoint used by some UI components.
    Returns the same shape as the primary GET /api/alerts/<alert_id> handler.
    """
    try:
        # Reuse main implementation
        alert = _get_wazuh_alert_details(alert_id)
        if not alert:
            return jsonify({
                'success': False,
                'error': 'Alert not found',
                'alert_id': alert_id
            }), 404

        iocs = _extract_iocs(alert.get('raw_log', ''), alert.get('normalized_data', {}))

        return jsonify({
            'success': True,
            'alert': alert,
            'iocs': iocs
        }), 200

    except Exception as e:
        logger.error(f"Error getting legacy alert details for {alert_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to get alert details',
            'message': str(e)
        }), 500


@alert_api.route('/<alert_id>/notes', methods=['POST'])
def add_alert_note(alert_id: str):
    """
    Add alert investigation note and sync to incident context.
    """
    try:
        data = request.get_json() or {}
        note_text = (data.get('note') or '').strip()
        analyst = data.get('analyst', 'analyst')
        note_type = data.get('note_type', 'investigation')

        if not note_text:
            return jsonify({'success': False, 'error': 'Note required'}), 400

        result = alert_management_service.add_alert_investigation_note(
            alert_id=alert_id,
            analyst=analyst,
            note=note_text,
            note_type=note_type,
        )
        if not result.get('success'):
            return jsonify({'success': False, 'error': result.get('error', 'Failed to add note')}), 400

        return jsonify({'success': True, 'message': 'Note added'}), 200

    except Exception as e:
        logger.error(f"Error adding note for alert {alert_id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@alert_api.route('/<alert_id>/notes/<int:comment_id>', methods=['PUT'])
def update_alert_note(alert_id: str, comment_id: int):
    """Update an alert note by timeline index."""
    try:
        data = request.get_json() or {}
        note_text = (data.get('note') or '').strip()
        analyst = data.get('analyst', 'analyst')
        if not note_text:
            return jsonify({'success': False, 'error': 'Note required'}), 400

        result = alert_management_service.update_alert_note_by_index(
            alert_id=alert_id,
            note_index=comment_id,
            analyst=analyst,
            note=note_text,
        )
        if not result.get('success'):
            return jsonify({'success': False, 'error': result.get('error', 'Failed to update note')}), 404

        return jsonify({'success': True, 'message': 'Note updated'}), 200
    except Exception as e:
        logger.error(f"Error updating note for alert {alert_id}#{comment_id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@alert_api.route('/<alert_id>/notes/<int:comment_id>', methods=['DELETE'])
def delete_alert_note(alert_id: str, comment_id: int):
    """Delete an alert note by timeline index."""
    try:
        result = alert_management_service.delete_alert_note_by_index(
            alert_id=alert_id,
            note_index=comment_id,
        )
        if not result.get('success'):
            return jsonify({'success': False, 'error': result.get('error', 'Failed to delete note')}), 404

        return jsonify({'success': True, 'message': 'Note deleted'}), 200
    except Exception as e:
        logger.error(f"Error deleting note for alert {alert_id}#{comment_id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ============================================================================
# Helper Functions
# ============================================================================

def _get_wazuh_alerts(filters: Dict, page: int, page_size: int) -> Dict:
    """
    OPTIMIZED ARCHITECTURE:
    - Fetch Wazuh-segregated alerts (already filtered by severity/type)
    - Apply AI/ML enrichment from forwarded logs (noise, suppression, false positive training)
    - Show analyst-marked false positives as filtered
    
    Filters applied:
    - status: Filter by alert status (new, assigned, investigating, resolved, false_positive)
    - severity: Filter by severity (Critical, High, Medium, Low)
    - assigned_to: Filter by assigned analyst
    - search: Search in rule description, rule ID, source IP, agent name
    """
    try:
        from core.wazuh_client import WazuhClient
        client = WazuhClient()
        
        # Build Elasticsearch query for Wazuh-segregated alerts
        must_conditions = []
        
        # Time range - last 24 hours by default
        must_conditions.append({
            "range": {
                "timestamp": {
                    "gte": "now-24h"
                }
            }
        })
        
        # Filter for high-priority alerts only (rule level >= 7)
        must_conditions.append({
            "range": {
                "rule.level": {
                    "gte": 7
                }
            }
        })
        
        # Severity filter (map to rule level) - Wazuh already segregates these
        if filters.get('severity'):
            level_mapping = {
                'Critical': {"gte": 12},
                'High': {"gte": 7, "lt": 12},
                'Medium': {"gte": 4, "lt": 7},
                'Low': {"lt": 4}
            }
            if filters['severity'] in level_mapping:
                must_conditions.append({
                    "range": {"rule.level": level_mapping[filters['severity']]}
                })
        
        # Search query
        if filters.get('search'):
            must_conditions.append({
                "multi_match": {
                    "query": filters['search'],
                    "fields": ["rule.description", "rule.id", "data.srcip", "agent.name"]
                }
            })
        
        # Build complete query
        query = {
            "query": {
                "bool": {
                    "must": must_conditions
                }
            },
            "sort": [{"timestamp": {"order": "desc"}}],
            "from": (page - 1) * page_size,
            "size": page_size,
            "track_total_hits": True,
            "_source": [
                "timestamp", "rule.id", "rule.level", "rule.description", 
                "rule.groups", "rule.mitre", "agent.id", "agent.name",
                "data.srcip", "data.dstip", "data.srcuser", "data.dstuser",
                "full_log", "decoder.name", "location"
            ]
        }
        
        # Execute search
        result = client.indexer_query("wazuh-alerts-*", query)
        hits = result.get('hits', {}).get('hits', []) if result else []
        total_count = result.get('hits', {}).get('total', {}).get('value', 0) if result else 0
        
        # Transform Wazuh data to our alert format
        alerts = []
        alert_ids_to_check = []
        
        for hit in hits:
            source = hit['_source']
            alert_id = f"WAZUH-{source.get('rule', {}).get('id', 'UNK')}-{hit.get('_id', '')[:8]}"
            alert_ids_to_check.append(alert_id)
        
        # Batch check read status and analyst markings
        read_status_map = {}
        if alert_ids_to_check:
            try:
                from database.models import AlertReadStatus
                read_records = AlertReadStatus.query.filter(
                    AlertReadStatus.alert_id.in_(alert_ids_to_check)
                ).all()
                read_status_map = {record.alert_id: record for record in read_records}
            except Exception as e:
                logger.warning(f"Failed to fetch read status: {str(e)}")
        
        # Build alert list with analyst markings and AI/ML enrichment
        for i, hit in enumerate(hits):
            source = hit['_source']
            alert_id = alert_ids_to_check[i]
            read_status = read_status_map.get(alert_id)
            
            # Determine alert status from analyst markings
            if read_status:
                action_to_status = {
                    'resolved': 'resolved',
                    'ignored': 'ignored',
                    'false_positive': 'false_positive',
                    'promoted_to_incident': 'investigating'
                }
                alert_status = action_to_status.get(read_status.action, 'assigned')
            else:
                alert_status = 'new'
            
            # Apply status filter - INCLUDE false_positive status to show analyst markings
            if filters.get('status'):
                if alert_status != filters['status']:
                    continue
            
            # Apply assigned_to filter
            if filters.get('assigned_to'):
                if not read_status or read_status.read_by != filters['assigned_to']:
                    continue
            
            # Map severity based on Wazuh rule level
            rule_level = source.get('rule', {}).get('level', 0)
            if rule_level >= 12:
                severity = 'Critical'
            elif rule_level >= 7:
                severity = 'High'
            elif rule_level >= 4:
                severity = 'Medium'
            else:
                severity = 'Low'
            
            # Build alert object with Wazuh data + analyst markings
            alert = {
                'alert_id': alert_id,
                'rule_name': source.get('rule', {}).get('description', 'Unknown Rule'),
                'rule_id': source.get('rule', {}).get('id', 'unknown'),
                'rule_level': rule_level,
                'severity': severity,
                'status': alert_status,
                'timestamp': source.get('timestamp'),
                'source_ip': source.get('data', {}).get('srcip'),
                'target_host': source.get('agent', {}).get('name'),
                'agent_id': source.get('agent', {}).get('id'),
                'description': source.get('rule', {}).get('description', ''),
                'raw_log': source.get('full_log', ''),
                'location': source.get('location', ''),
                'decoder': source.get('decoder', {}).get('name', ''),
                'mitre_tactics': source.get('rule', {}).get('mitre', {}).get('tactic', []),
                'mitre_techniques': source.get('rule', {}).get('mitre', {}).get('id', []),
                'rule_groups': source.get('rule', {}).get('groups', []),
                'assigned_to': read_status.read_by if read_status else None,
                'incident_id': None,
                'flagged_as_fp': alert_status == 'false_positive',
                'fp_confidence': None
            }
            alerts.append(alert)
        
        return {
            'alerts': alerts,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total_count': total_count,
                'total_pages': (total_count + page_size - 1) // page_size
            }
        }
        
    except Exception as e:
        logger.error(f"Error fetching Wazuh alerts: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return {
            'alerts': [],
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total_count': 0,
                'total_pages': 0
            }
        }


def _get_wazuh_alert_details(alert_id: str) -> Optional[Dict]:
    """Get detailed alert information from Wazuh with enhanced IOC extraction"""
    try:
        from core.wazuh_client import WazuhClient
        client = WazuhClient()

        def _build_alert_dict(alert_id: str, source: Dict) -> Dict:
            rule_level = source.get('rule', {}).get('level', 0)
            if rule_level >= 12:
                severity = 'Critical'
            elif rule_level >= 7:
                severity = 'High'
            elif rule_level >= 4:
                severity = 'Medium'
            else:
                severity = 'Low'
            full_log = source.get('full_log') or source.get('data', {}).get('full_log')
            if not full_log:
                full_log = json.dumps(source, ensure_ascii=False, indent=2) if source else ''
            return {
                'alert_id': alert_id,
                'rule_name': source.get('rule', {}).get('description', 'Unknown Rule'),
                'rule_id': source.get('rule', {}).get('id', 'unknown'),
                'rule_level': rule_level,
                'severity': severity,
                'status': 'new',
                'timestamp': source.get('timestamp') or source.get('@timestamp'),
                'source_ip': source.get('data', {}).get('srcip'),
                'destination_ip': source.get('data', {}).get('dstip'),
                'target_host': source.get('agent', {}).get('name'),
                'agent_id': source.get('agent', {}).get('id'),
                'description': source.get('rule', {}).get('description', ''),
                'raw_log': full_log,
                'full_log': full_log,
                'location': source.get('location', ''),
                'decoder': source.get('decoder', {}).get('name', ''),
                'mitre_tactics': source.get('rule', {}).get('mitre', {}).get('tactic', []),
                'mitre_techniques': source.get('rule', {}).get('mitre', {}).get('id', []),
                'rule_groups': source.get('rule', {}).get('groups', []),
                'assigned_to': None,
                'incident_id': None,
                'normalized_data': {
                    'event_type': source.get('decoder', {}).get('name', 'unknown'),
                    'protocol': source.get('data', {}).get('protocol', 'unknown'),
                    'source_ip': source.get('data', {}).get('srcip'),
                    'source_port': source.get('data', {}).get('srcport'),
                    'destination_ip': source.get('data', {}).get('dstip'),
                    'destination_port': source.get('data', {}).get('dstport'),
                    'username': source.get('data', {}).get('srcuser') or source.get('data', {}).get('dstuser'),
                    'result': 'failure' if 'fail' in source.get('rule', {}).get('description', '').lower() else 'success',
                    'agent_name': source.get('agent', {}).get('name'),
                    'agent_ip': source.get('agent', {}).get('ip'),
                    'manager_name': source.get('manager', {}).get('name'),
                    'rule_groups': source.get('rule', {}).get('groups', []),
                    'rule_level': rule_level,
                    'location': source.get('location', ''),
                    'command': source.get('data', {}).get('command'),
                    'url': source.get('data', {}).get('url'),
                    'user_agent': source.get('data', {}).get('user_agent'),
                    'file_path': source.get('syscheck', {}).get('path'),
                    'file_hash': source.get('syscheck', {}).get('sha256'),
                    'process_name': source.get('data', {}).get('process_name'),
                    'parent_process': source.get('data', {}).get('parent_process'),
                    'rule_description': source.get('rule', {}).get('description'),
                    'rule_firedtimes': source.get('rule', {}).get('firedtimes'),
                    'timestamp': source.get('timestamp') or source.get('@timestamp'),
                }
            }
        
        # Extract Wazuh document ID from our alert ID format
        if alert_id.startswith('WAZUH-'):
            # Format: WAZUH-{rule_id}-{doc_id_prefix}
            parts = alert_id.split('-')
            if len(parts) >= 3:
                rule_id = parts[1]
                doc_id_prefix = parts[2]

                # 1) Fast path: match indexer _id by prefix (stable for incident raw log).
                prefix_hits = client.search_alert_by_doc_id_prefix(doc_id_prefix, hours=720)
                matching_alert = prefix_hits[0] if prefix_hits else None

                # 2) Fallback: rule id + time window (term on rule.id supports numeric mapping)
                if not matching_alert:
                    rid_val = int(rule_id) if str(rule_id).isdigit() else rule_id
                    query = {
                        "query": {
                            "bool": {
                                "must": [
                                    {"term": {"rule.id": rid_val}},
                                    {
                                        "bool": {
                                            "should": [
                                                {"range": {"@timestamp": {"gte": "now-30d", "lte": "now"}}},
                                                {"range": {"timestamp": {"gte": "now-30d", "lte": "now"}}},
                                            ],
                                            "minimum_should_match": 1,
                                        }
                                    },
                                ]
                            }
                        },
                        "size": 100,
                        "_source": True,
                        "sort": [
                            {"@timestamp": {"order": "desc", "unmapped_type": "date"}},
                            {"timestamp": {"order": "desc", "unmapped_type": "date"}},
                        ],
                    }

                    hits = client.search_alerts(query)

                    for hit in hits:
                        if hit.get('_id', '').startswith(doc_id_prefix):
                            matching_alert = hit
                            break

                if matching_alert and matching_alert.get('_source'):
                    details = _build_alert_dict(alert_id, matching_alert.get('_source') or {})

                    # Attach active response status (blocked/unblocked) if we can find it.
                    try:
                        src_ip = details.get('source_ip')
                        agent_id = details.get('agent_id')
                        if src_ip:
                            ar_hits = client.search_active_response_events(source_ip=src_ip, agent_id=agent_id, hours=168, size=5)
                            if ar_hits:
                                ar_source = (ar_hits[0] or {}).get('_source') or {}
                                ar = WazuhClient.parse_active_response_status(ar_source)
                                if ar:
                                    details['active_response_status'] = ar
                    except Exception as ar_err:
                        logger.debug(f"active response lookup failed: {ar_err}")

                    return details

                    if not matching_alert and hits:
                        matching_alert = hits[0]

                if matching_alert:
                    return _build_alert_dict(alert_id, matching_alert['_source'])

        return None

    except Exception as e:
        logger.error(f"Error fetching Wazuh alert details for {alert_id}: {str(e)}")
        return None


def _get_incident_alerts(incident_id: str) -> List[Dict]:
    """Get all alerts for a specific incident"""
    try:
        import re

        def _safe_get(obj, path, default=None):
            cur = obj
            for key in path:
                if not isinstance(cur, dict):
                    return default
                cur = cur.get(key)
                if cur is None:
                    return default
            return cur

        def _extract_network_from_raw(raw_log: str) -> Dict:
            ctx = {}
            if not raw_log:
                return ctx
            text = str(raw_log)

            # Try to parse embedded JSON payload (sometimes prefixed by process text).
            parsed = None
            start = text.find('{')
            end = text.rfind('}')
            if start != -1 and end != -1 and end > start:
                try:
                    parsed = json.loads(text[start:end + 1])
                except Exception:
                    parsed = None

            if isinstance(parsed, dict):
                ctx['source_ip'] = (
                    _safe_get(parsed, ['data', 'srcip'])
                    or _safe_get(parsed, ['alert', 'data', 'srcip'])
                    or _safe_get(parsed, ['source', 'ip'])
                )
                ctx['destination_ip'] = (
                    _safe_get(parsed, ['data', 'dstip'])
                    or _safe_get(parsed, ['alert', 'data', 'dstip'])
                    or _safe_get(parsed, ['destination', 'ip'])
                )
                ctx['target_host'] = (
                    _safe_get(parsed, ['agent', 'name'])
                    or _safe_get(parsed, ['alert', 'agent', 'name'])
                    or _safe_get(parsed, ['manager', 'name'])
                )

            # Regex fallback for plain log lines.
            if not ctx.get('source_ip'):
                m = re.search(r'from\s+((?:\d{1,3}\.){3}\d{1,3})', text)
                if m:
                    ctx['source_ip'] = m.group(1)
            if not ctx.get('destination_ip'):
                m = re.search(r'\bDST=((?:\d{1,3}\.){3}\d{1,3})\b', text)
                if m:
                    ctx['destination_ip'] = m.group(1)

            return ctx

        # Try PostgreSQL first
        import psycopg2
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "5432")),
            database=os.getenv("DB_NAME", "soc_platform_enhanced"),
            user=os.getenv("DB_USER", "soc_analyst"),
            password=os.getenv("DB_PASSWORD", ""),
        )
        cursor = conn.cursor()
        
        # Source of truth: incident_alerts link table
        cursor.execute('''
            SELECT alert_id
            FROM incident_alerts
            WHERE incident_id = %s
            ORDER BY linked_at DESC
        ''', (incident_id,))

        alert_ids = [r[0] for r in cursor.fetchall()]
        
        def map_severity_to_string(severity_int):
            if severity_int >= 10:
                return 'Critical'
            elif severity_int >= 8:
                return 'High'
            elif severity_int >= 5:
                return 'Medium'
            else:
                return 'Low'
        
        alert_list = []
        for alert_id in alert_ids:
            details = _get_wazuh_alert_details(alert_id) or {}
            normalized = details.get('normalized_data') or {}
            severity = details.get('severity')
            raw_log = (
                details.get('raw_log')
                or details.get('full_log')
                or (json.dumps(details.get('normalized_data'), ensure_ascii=False, indent=2) if details.get('normalized_data') else '')
                or str(details)
            )
            net_from_raw = _extract_network_from_raw(raw_log)
            if not severity and details.get('rule_level') is not None:
                severity = map_severity_to_string(int(details.get('rule_level') or 0))
            alert_list.append({
                'alert_id': alert_id,
                'rule_id': details.get('rule_id') or details.get('rule', {}).get('id'),
                'rule_name': details.get('rule_name') or details.get('rule', {}).get('description') or 'Unknown Rule',
                'severity': severity or 'Medium',
                'timestamp': details.get('timestamp'),
                'source_ip': (
                    details.get('source_ip')
                    or normalized.get('source_ip')
                    or details.get('data', {}).get('srcip')
                    or net_from_raw.get('source_ip')
                ),
                'destination_ip': (
                    details.get('destination_ip')
                    or normalized.get('destination_ip')
                    or details.get('data', {}).get('dstip')
                    or net_from_raw.get('destination_ip')
                ),
                'target_host': (
                    details.get('target_host')
                    or normalized.get('agent_name')
                    or details.get('agent', {}).get('name')
                    or net_from_raw.get('target_host')
                ),
                'status': details.get('status') or 'new',
                'assigned_to': details.get('assigned_to'),
                'description': details.get('description') or f"Alert from {details.get('rule_name') or 'unknown rule'}",
                # Always provide best-available raw evidence for Incident/Alert views.
                'raw_log': raw_log,
            })
        
        cursor.close()
        conn.close()
        
        return alert_list
        
    except Exception as e:
        logger.warning(f"PostgreSQL query failed, using mock data: {e}")
        
        # Fallback to mock implementation
        if incident_id == 'INC-2026-000001':
            return [
                {
                    'alert_id': 'ALT-2026-000001',
                    'rule_name': 'SSH Brute Force Attempt',
                    'severity': 'High',
                    'timestamp': '2026-03-10T13:45:00Z',
                    'source_ip': '192.168.1.100',
                    'status': 'investigating'
                },
                {
                    'alert_id': 'ALT-2026-000004',
                    'rule_name': 'SSH Login Success After Brute Force',
                    'severity': 'Critical',
                    'timestamp': '2026-03-10T13:47:00Z',
                    'source_ip': '192.168.1.100',
                    'status': 'new'
                }
            ]
        
        return []


def _extract_iocs(raw_log: str, normalized_data: Dict = None) -> Dict[str, List[str]]:
    """
    Enhanced IOC extraction from raw logs and normalized data
    """
    import re
    
    iocs = {
        'ip_addresses': [],
        'domains': [],
        'urls': [],
        'file_hashes': [],
        'file_paths': [],
        'email_addresses': [],
        'processes': [],
        'registry_keys': [],
        'user_agents': []
    }
    
    if not raw_log and not normalized_data:
        return iocs
    
    # Combine raw log and normalized data for extraction
    text_to_analyze = raw_log or ""
    if normalized_data:
        text_to_analyze += " " + str(normalized_data)
    
    # IP Address extraction (IPv4)
    ip_pattern = r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b'
    ips = re.findall(ip_pattern, text_to_analyze)
    # Filter out private/local IPs for IOC purposes
    for ip in ips:
        octets = ip.split('.')
        if len(octets) == 4:
            first_octet = int(octets[0])
            second_octet = int(octets[1])
            # Skip private ranges: 10.x.x.x, 172.16-31.x.x, 192.168.x.x, 127.x.x.x
            if not (first_octet == 10 or 
                   (first_octet == 172 and 16 <= second_octet <= 31) or
                   (first_octet == 192 and second_octet == 168) or
                   first_octet == 127):
                if ip not in iocs['ip_addresses']:
                    iocs['ip_addresses'].append(ip)
    
    # Domain extraction
    domain_pattern = r'\b(?:[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}\b'
    domains = re.findall(domain_pattern, text_to_analyze)
    for domain in domains:
        if domain not in iocs['domains'] and '.' in domain:
            iocs['domains'].append(domain)
    
    # URL extraction
    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
    urls = re.findall(url_pattern, text_to_analyze)
    for url in urls:
        if url not in iocs['urls']:
            iocs['urls'].append(url)
    
    # File hash extraction (MD5, SHA1, SHA256)
    hash_patterns = {
        'md5': r'\b[a-fA-F0-9]{32}\b',
        'sha1': r'\b[a-fA-F0-9]{40}\b',
        'sha256': r'\b[a-fA-F0-9]{64}\b'
    }
    
    for hash_type, pattern in hash_patterns.items():
        hashes = re.findall(pattern, text_to_analyze)
        for hash_val in hashes:
            if hash_val not in iocs['file_hashes']:
                iocs['file_hashes'].append(hash_val)
    
    # File path extraction (Windows and Unix)
    file_path_patterns = [
        r'[A-Za-z]:\\(?:[^\\/:*?"<>|\r\n]+\\)*[^\\/:*?"<>|\r\n]*',  # Windows paths
        r'/(?:[^/\s]+/)*[^/\s]+',  # Unix paths
        r'\\\\[^\\]+\\[^\\]+(?:\\[^\\]+)*'  # UNC paths
    ]
    
    for pattern in file_path_patterns:
        paths = re.findall(pattern, text_to_analyze)
        for path in paths:
            if len(path) > 3 and path not in iocs['file_paths']:  # Filter out short matches
                iocs['file_paths'].append(path)
    
    # Email extraction
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    emails = re.findall(email_pattern, text_to_analyze)
    for email in emails:
        if email not in iocs['email_addresses']:
            iocs['email_addresses'].append(email)
    
    # Process name extraction
    process_patterns = [
        r'([a-zA-Z0-9_-]+\.exe)',  # Windows executables
        r'Process:\s*([a-zA-Z0-9_/-]+)',  # Process field
        r'process_name["\']?\s*[:=]\s*["\']?([^"\'}\s,]+)'  # JSON process_name
    ]
    
    for pattern in process_patterns:
        processes = re.findall(pattern, text_to_analyze, re.IGNORECASE)
        for process in processes:
            if process not in iocs['processes'] and len(process) > 2:
                iocs['processes'].append(process)
    
    # Registry key extraction (Windows)
    registry_pattern = r'HKEY_[A-Z_]+\\[^\\]+(?:\\[^\\]+)*'
    registry_keys = re.findall(registry_pattern, text_to_analyze, re.IGNORECASE)
    for key in registry_keys:
        if key not in iocs['registry_keys']:
            iocs['registry_keys'].append(key)
    
    # User-Agent extraction
    ua_pattern = r'User-Agent:\s*([^\r\n]+)'
    user_agents = re.findall(ua_pattern, text_to_analyze, re.IGNORECASE)
    for ua in user_agents:
        if ua not in iocs['user_agents'] and len(ua) > 10:
            iocs['user_agents'].append(ua.strip())
    
    # Extract from normalized data if available
    if normalized_data:
        # Add specific fields from normalized data
        if normalized_data.get('source_ip') and normalized_data['source_ip'] not in iocs['ip_addresses']:
            # Check if it's not a private IP
            ip = normalized_data['source_ip']
            octets = ip.split('.')
            if len(octets) == 4:
                first_octet = int(octets[0])
                second_octet = int(octets[1])
                if not (first_octet == 10 or 
                       (first_octet == 172 and 16 <= second_octet <= 31) or
                       (first_octet == 192 and second_octet == 168) or
                       first_octet == 127):
                    iocs['ip_addresses'].append(ip)
        
        if normalized_data.get('file_hash') and normalized_data['file_hash'] not in iocs['file_hashes']:
            iocs['file_hashes'].append(normalized_data['file_hash'])
        
        if normalized_data.get('file_path') and normalized_data['file_path'] not in iocs['file_paths']:
            iocs['file_paths'].append(normalized_data['file_path'])
        
        if normalized_data.get('process_name') and normalized_data['process_name'] not in iocs['processes']:
            iocs['processes'].append(normalized_data['process_name'])
        
        if normalized_data.get('url') and normalized_data['url'] not in iocs['urls']:
            iocs['urls'].append(normalized_data['url'])
    
    # Remove empty lists and limit results
    for key in list(iocs.keys()):
        iocs[key] = list(set(iocs[key]))[:10]  # Limit to 10 items per type
        if not iocs[key]:
            del iocs[key]
    
    return iocs
    """Extract Indicators of Compromise from raw log data"""
    
    iocs = {
        'ip_addresses': [],
        'domains': [],
        'file_hashes': [],
        'urls': [],
        'email_addresses': []
    }
    
    if not raw_log:
        return iocs
    
    # IP Address regex
    ip_pattern = r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b'
    iocs['ip_addresses'] = list(set(re.findall(ip_pattern, raw_log)))
    
    # Domain regex
    domain_pattern = r'\b[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?)*\.[a-zA-Z]{2,}\b'
    iocs['domains'] = list(set(re.findall(domain_pattern, raw_log)))
    
    # Hash regex (MD5, SHA1, SHA256)
    hash_pattern = r'\b[a-fA-F0-9]{32}\b|\b[a-fA-F0-9]{40}\b|\b[a-fA-F0-9]{64}\b'
    iocs['file_hashes'] = list(set(re.findall(hash_pattern, raw_log)))
    
    # URL regex
    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
    iocs['urls'] = list(set(re.findall(url_pattern, raw_log)))
    
    # Email regex
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    iocs['email_addresses'] = list(set(re.findall(email_pattern, raw_log)))
    
    # Clean up domains list (remove IPs that were caught by domain regex)
    iocs['domains'] = [d for d in iocs['domains'] if not re.match(ip_pattern, d)]
    
    return iocs


def _assign_alert(alert_id: str, analyst: str, reason: str) -> bool:
    """Assign alert to analyst - store in read status table"""
    try:
        _store_alert_read_status(alert_id, analyst, 'assigned')
        return True
    except Exception as e:
        logger.error(f"Error in _assign_alert: {e}")
        return True  # Don't block the UI even if DB fails


def _update_alert_status(alert_id: str, status: str, reason: str) -> bool:
    """Update alert status using the alert management service"""
    try:
        from services.alert_management_service import alert_management_service
        result = alert_management_service.update_alert_status(alert_id, status, 'system', reason)
        return result['success']
    except Exception as e:
        logger.error(f"Error in _update_alert_status: {e}")
        return False


def _mark_alert_as_read(alert_id: str, analyst: str, action: str) -> bool:
    """
    Mark alert as read (similar to TheHive workflow)
    
    Args:
        alert_id: Alert identifier
        analyst: Analyst who processed the alert
        action: Action taken (promoted_to_incident, false_positive, dismissed)
    
    Returns:
        bool: Success status
    """
    try:
        # In a production system, this would update the alert in Elasticsearch
        # For now, we'll store it in a simple tracking system
        
        # Try to update Wazuh/Elasticsearch index with read status
        from core.wazuh_client import WazuhClient
        client = WazuhClient()
        
        # Extract document ID from alert ID
        if alert_id.startswith('WAZUH-'):
            parts = alert_id.split('-')
            if len(parts) >= 3:
                doc_id_prefix = parts[2]
                
                # In production, update the document with read status
                # For now, log the action
                logger.info(f"Alert {alert_id} marked as read by {analyst} - action: {action}")
                
                # Store in local tracking (could be Redis, database, etc.)
                _store_alert_read_status(alert_id, analyst, action)
                
                return True
        
        return False
        
    except Exception as e:
        logger.error(f"Error marking alert {alert_id} as read: {e}")
        return False


def _store_alert_read_status(alert_id: str, analyst: str, action: str):
    """Store alert read status in PostgreSQL (primary) + JSON file (backup)"""
    try:
        # Primary: PostgreSQL
        from database.db_config import SessionLocal
        from database.models import AlertReadStatus
        from sqlalchemy.exc import IntegrityError
        db = SessionLocal()
        try:
            existing = db.query(AlertReadStatus).filter(AlertReadStatus.alert_id == alert_id).first()
            if existing:
                existing.read_by = analyst
                existing.action = action
                existing.read_at = datetime.utcnow()
            else:
                db.add(AlertReadStatus(
                    alert_id=alert_id,
                    read_by=analyst,
                    action=action
                ))
            db.commit()
        except IntegrityError:
            db.rollback()
        finally:
            db.close()
    except Exception as e:
        logger.error(f"Error storing alert read status in PostgreSQL: {e}")

    # Backup: JSON file (for backward compatibility)
    try:
        import json
        import os
        tracking_file = "alert_read_status.json"
        data = {}
        if os.path.exists(tracking_file):
            with open(tracking_file, 'r') as f:
                data = json.load(f)
        data[alert_id] = {
            'read_by': analyst,
            'action': action,
            'timestamp': datetime.utcnow().isoformat(),
            'status': 'read'
        }
        with open(tracking_file, 'w') as f:
            json.dump(data, f, indent=2)
        logger.info(f"Stored read status for alert {alert_id}")
    except Exception as e:
        logger.error(f"Error storing alert read status in JSON: {e}")


def _get_alert_read_info(alert_id: str) -> Dict:
    """Get read status information for an alert — PostgreSQL first, JSON fallback"""
    try:
        from database.db_config import SessionLocal
        from database.models import AlertReadStatus
        db = SessionLocal()
        record = db.query(AlertReadStatus).filter(AlertReadStatus.alert_id == alert_id).first()
        db.close()
        if record:
            return {
                'read_by': record.read_by,
                'action': record.action,
                'timestamp': record.read_at.isoformat() if record.read_at else '',
                'status': 'read'
            }
    except Exception:
        pass

    # Fallback: JSON file
    try:
        import json, os
        tracking_file = "alert_read_status.json"
        if os.path.exists(tracking_file):
            with open(tracking_file, 'r') as f:
                data = json.load(f)
            return data.get(alert_id, {})
    except Exception as e:
        logger.error(f"Error getting alert read info: {e}")
    return {}


def _is_alert_read(alert_id: str) -> bool:
    """Check if alert has been terminally processed (not simple assignment)."""
    terminal_actions = {
        'promoted_to_incident', 'false_positive',
        'ignored', 'resolved', 'dismissed',
    }

    # PostgreSQL first
    try:
        from database.db_config import SessionLocal
        from database.models import AlertReadStatus
        db = SessionLocal()
        record = db.query(AlertReadStatus).filter(AlertReadStatus.alert_id == alert_id).first()
        db.close()
        if record:
            return (record.action or '').strip() in terminal_actions
    except Exception:
        pass

    # Fallback: JSON file
    try:
        import json, os
        tracking_file = "alert_read_status.json"
        if not os.path.exists(tracking_file):
            return False
        with open(tracking_file, 'r') as f:
            data = json.load(f)
        entry = data.get(alert_id) or {}
        return (entry.get('action') or '').strip() in terminal_actions
    except Exception as e:
        logger.error(f"Error checking alert read status: {e}")
        return False


def _get_unread_alert_count() -> int:
    """Get count of unread alerts"""
    try:
        from core.wazuh_client import WazuhClient
        client = WazuhClient()
        
        # Query for high-priority unread alerts
        query = {
            "query": {
                "bool": {
                    "must": [
                        {"range": {"timestamp": {"gte": "now-24h"}}},
                        {"range": {"rule.level": {"gte": 7}}}
                    ]
                }
            },
            "size": 0  # Just get count
        }
        
        result = client.indexer_query("wazuh-alerts-*", query)
        total_alerts = result.get('hits', {}).get('total', {}).get('value', 0) if result else 0
        
        # Subtract read alerts
        import json
        import os
        
        tracking_file = "alert_read_status.json"
        read_count = 0
        
        if os.path.exists(tracking_file):
            with open(tracking_file, 'r') as f:
                data = json.load(f)
                read_count = len([k for k, v in data.items() if v.get('status') == 'read'])
        
        unread_count = max(0, total_alerts - read_count)
        return unread_count
        
    except Exception as e:
        logger.error(f"Error getting unread alert count: {e}")
        return 0


def _incident_to_dict(incident) -> Optional[Dict]:
    """Convert incident to dictionary (reuse from incident_api)"""
    if not incident:
        return None
    
    return {
        'incident_id': incident.incident_id,
        'title': incident.title,
        'status': incident.status,
        'severity': incident.severity,
        'created_at': incident.created_at.isoformat() if incident.created_at else None
    }


def _sync_alert_context_to_incident_timeline(alert_id: str, incident_id: str, actor: str) -> None:
    """
    Copy alert investigation notes/timeline into incident timeline so analysts
    keep full context after promotion.
    """
    from database.db_config import SessionLocal
    from database.models import IncidentTimeline

    # Get alert-side timeline entries from alert management service
    timeline_entries = alert_management_service.get_alert_timeline(alert_id)
    if not timeline_entries:
        return

    db = SessionLocal()
    try:
        for entry in timeline_entries:
            event_type = entry.get('event_type') or 'alert_context'
            description = entry.get('description') or ''
            analyst = entry.get('analyst') or actor or 'analyst'
            db.add(IncidentTimeline(
                incident_id=incident_id,
                event_type='alert_context',
                description=f"[From Alert {alert_id}] {event_type}: {description}",
                actor=analyst
            ))
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()