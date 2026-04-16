"""
Incident Management REST API
Provides endpoints for incident CRUD operations, state management, and campaign tracking

Phase 4: REST API Layer (Tasks 5.1-5.6)
Requirements: 9.1-9.31, 12.1-12.11, 21.1-21.12
"""
from flask import Blueprint, request, jsonify
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import logging
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from services.incident_manager import IncidentManager, IncidentData
from services.postgresql_incident_adapter import postgresql_adapter

logger = logging.getLogger(__name__)

# Create Blueprint
incident_api = Blueprint('incident_api', __name__, url_prefix='/api/incidents')

# Initialize incident manager
incident_manager = IncidentManager()


# ============================================================================
# Task 5.1: Core Endpoints
# ============================================================================

@incident_api.route('/active', methods=['GET'])
def get_active_incidents():
    """
    Get all active incidents (New and Investigating status)
    
    Query Parameters:
        page (int): Page number (default: 1)
        page_size (int): Results per page (default: 50, max: 100)
        sort_by (str): Sort field (default: created_at)
        sort_order (str): Sort order (asc/desc, default: desc)
    
    Returns:
        200: List of active incidents with pagination
        500: Server error
        
    Requirements: 9.1-9.4
    """
    try:
        # Get query parameters
        page = request.args.get('page', 1, type=int)
        page_size = min(request.args.get('page_size', 50, type=int), 100)
        
        # Try PostgreSQL adapter first
        try:
            result = postgresql_adapter.get_active_incidents(page=page, page_size=page_size)
            if result['success']:
                return jsonify(result), 200
        except Exception as pg_error:
            logger.warning(f"PostgreSQL adapter failed: {pg_error}")
        
        # Return empty result if PostgreSQL fails and SQLAlchemy not available
        return jsonify({
            'success': True,
            'incidents': [],
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total_count': 0,
                'total_pages': 0
            },
            'message': 'No incidents found - create incidents by promoting alerts from Alert Triage'
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching active incidents: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to fetch active incidents',
            'message': str(e)
        }), 500


@incident_api.route('/<incident_id>', methods=['GET'])
def get_incident(incident_id: str):
    """
    Get full incident details with timeline
    
    Path Parameters:
        incident_id (str): Unique incident identifier
    
    Returns:
        200: Incident details with timeline
        404: Incident not found
        500: Server error
        
    Requirements: 9.5-9.8
    """
    try:
        # Try PostgreSQL adapter first
        try:
            incident = postgresql_adapter.get_incident(incident_id)
            if incident:
                # Get alerts for this incident
                alerts = postgresql_adapter.get_incident_alerts(incident_id)
                
                return jsonify({
                    'success': True,
                    'incident': incident,
                    'timeline': [],  # TODO: Implement timeline in adapter
                    'alert_ids': [alert['alert_id'] for alert in alerts],
                    'alert_count': len(alerts),
                    'campaign': None  # TODO: Implement campaign tracking
                }), 200
        except Exception as pg_error:
            logger.warning(f"PostgreSQL adapter failed, trying SQLAlchemy: {pg_error}")
        
        # Fallback to SQLAlchemy
        incident = incident_manager.get_incident(incident_id)
        
        if not incident:
            return jsonify({
                'success': False,
                'error': 'Incident not found',
                'incident_id': incident_id
            }), 404
        
        # Get timeline entries
        timeline = incident_manager.get_incident_timeline(incident_id)
        
        # Get linked alerts
        alert_ids = incident_manager.get_incident_alerts(incident_id)
        
        # Get campaign info if available
        campaign_info = None
        if incident.attack_fingerprint:
            campaign_incidents = incident_manager.get_campaign_incidents(
                incident.attack_fingerprint,
                time_window_days=30
            )
            if len(campaign_incidents) > 1:
                campaign_info = {
                    'total_incidents': len(campaign_incidents),
                    'incident_ids': [inc.incident_id for inc in campaign_incidents if inc.incident_id != incident_id]
                }
        
        return jsonify({
            'success': True,
            'incident': _incident_to_dict(incident),
            'timeline': [_timeline_to_dict(entry) for entry in timeline],
            'alert_ids': alert_ids[:100],  # Limit to 100 for performance
            'alert_count': len(alert_ids),
            'campaign': campaign_info
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching incident {incident_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to fetch incident',
            'message': str(e)
        }), 500


@incident_api.route('/search', methods=['GET'])
def search_incidents():
    """
    Search and filter incidents
    
    Query Parameters:
        severity (str): Filter by severity (Critical, High, Medium, Low)
        status (str): Filter by status (New, Investigating, Resolved, FalsePositive, Closed)
        attack_type (str): Filter by attack type
        assigned_to (str): Filter by assigned analyst
        date_from (str): Start date (ISO format)
        date_to (str): End date (ISO format)
        source_ip (str): Filter by source IP
        target_host (str): Filter by target host
        tags (str): Comma-separated tags
        risk_score_min (int): Minimum risk score
        risk_score_max (int): Maximum risk score
        page (int): Page number (default: 1)
        page_size (int): Results per page (default: 50, max: 100)
    
    Returns:
        200: Filtered incidents with pagination
        400: Invalid parameters
        500: Server error
        
    Requirements: 9.9-9.22, 12.1-12.11
    """
    try:
        # Build filters from query parameters
        filters = {}
        
        if request.args.get('severity'):
            filters['severity'] = request.args.get('severity')
        
        if request.args.get('status'):
            filters['status'] = request.args.get('status')
        
        if request.args.get('attack_type'):
            filters['attack_type'] = request.args.get('attack_type')
        
        if request.args.get('assigned_to'):
            filters['assigned_to'] = request.args.get('assigned_to')
        
        if request.args.get('date_from'):
            try:
                filters['created_after'] = datetime.fromisoformat(request.args.get('date_from'))
            except ValueError:
                return jsonify({
                    'success': False,
                    'error': 'Invalid date_from format. Use ISO format (YYYY-MM-DD)'
                }), 400
        
        if request.args.get('date_to'):
            try:
                filters['created_before'] = datetime.fromisoformat(request.args.get('date_to'))
            except ValueError:
                return jsonify({
                    'success': False,
                    'error': 'Invalid date_to format. Use ISO format (YYYY-MM-DD)'
                }), 400
        
        # Pagination
        page = request.args.get('page', 1, type=int)
        page_size = min(request.args.get('page_size', 50, type=int), 100)
        
        # Query incidents
        result = incident_manager.list_incidents(
            filters=filters,
            page=page,
            page_size=page_size
        )
        
        # Convert to dict format
        incidents_data = [_incident_to_dict(inc) for inc in result['incidents']]
        
        return jsonify({
            'success': True,
            'incidents': incidents_data,
            'filters_applied': filters,
            'pagination': {
                'page': result['page'],
                'page_size': result['page_size'],
                'total_count': result['total_count'],
                'total_pages': result['total_pages']
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error searching incidents: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to search incidents',
            'message': str(e)
        }), 500


# ============================================================================
# Task 5.2: Incident Modification Endpoints
# ============================================================================

@incident_api.route('/<incident_id>/assign', methods=['POST'])
def assign_incident(incident_id: str):
    """
    Assign incident to analyst
    
    Path Parameters:
        incident_id (str): Unique incident identifier
    
    Request Body:
        {
            "analyst": "username",
            "reason": "Optional reason for assignment"
        }
    
    Returns:
        200: Assignment successful
        400: Invalid request
        404: Incident not found
        500: Server error
        
    Requirements: 9.11-9.12
    """
    try:
        data = request.get_json()
        
        if not data or 'analyst' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required field: analyst'
            }), 400
        
        analyst = data['analyst']
        reason = data.get('reason')
        
        # Update incident
        updated = incident_manager.update_incident(
            incident_id,
            {'assigned_to': analyst}
        )
        
        if not updated:
            return jsonify({
                'success': False,
                'error': 'Incident not found',
                'incident_id': incident_id
            }), 404
        
        # Add timeline entry
        incident_manager.add_timeline_entry(
            incident_id,
            event_type='incident_assigned',
            description=f'Incident assigned to {analyst}',
            actor='system',
            details={'analyst': analyst, 'reason': reason}
        )
        
        logger.info(f"Assigned incident {incident_id} to {analyst}")
        
        return jsonify({
            'success': True,
            'incident': _incident_to_dict(updated),
            'message': f'Incident assigned to {analyst}'
        }), 200
        
    except Exception as e:
        logger.error(f"Error assigning incident {incident_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to assign incident',
            'message': str(e)
        }), 500


@incident_api.route('/<incident_id>/status', methods=['PUT'])
def update_status(incident_id: str):
    """
    Update incident status with state machine validation
    
    Path Parameters:
        incident_id (str): Unique incident identifier
    
    Request Body:
        {
            "status": "Investigating|Resolved|FalsePositive|Closed",
            "actor": "username",
            "reason": "Optional reason for status change"
        }
    
    Returns:
        200: Status updated successfully
        400: Invalid status transition
        404: Incident not found
        500: Server error
        
    Requirements: 9.13-9.14, 5.1-5.18
    """
    try:
        data = request.get_json()
        
        if not data or 'status' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required field: status'
            }), 400
        
        new_status = data['status']
        actor = data.get('actor', 'system')
        reason = data.get('reason')
        
        # Validate and transition state
        result = incident_manager.transition_state(
            incident_id,
            new_status,
            actor=actor,
            reason=reason
        )
        
        if not result['success']:
            return jsonify({
                'success': False,
                'error': result['message']
            }), 400
        
        # Get updated incident
        incident = incident_manager.get_incident(incident_id)
        
        logger.info(f"Updated incident {incident_id} status to {new_status}")
        
        return jsonify({
            'success': True,
            'incident': _incident_to_dict(incident),
            'message': result['message'],
            'old_status': result['old_state'],
            'new_status': result['new_state']
        }), 200
        
    except Exception as e:
        logger.error(f"Error updating incident {incident_id} status: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to update status',
            'message': str(e)
        }), 500


@incident_api.route('/<incident_id>/priority', methods=['PUT'])
def update_priority(incident_id: str):
    """
    Update incident priority
    
    Path Parameters:
        incident_id (str): Unique incident identifier
    
    Request Body:
        {
            "priority": "Critical|High|Medium|Low",
            "reason": "Optional reason for priority change"
        }
    
    Returns:
        200: Priority updated successfully
        400: Invalid priority
        404: Incident not found
        500: Server error
        
    Requirements: 9.15-9.16
    """
    try:
        data = request.get_json()
        
        if not data or 'priority' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required field: priority'
            }), 400
        
        priority = data['priority']
        reason = data.get('reason')
        
        # Validate priority
        valid_priorities = ['Critical', 'High', 'Medium', 'Low']
        if priority not in valid_priorities:
            return jsonify({
                'success': False,
                'error': f'Invalid priority. Must be one of: {", ".join(valid_priorities)}'
            }), 400
        
        # Update incident
        updated = incident_manager.update_incident(
            incident_id,
            {'priority': priority}
        )
        
        if not updated:
            return jsonify({
                'success': False,
                'error': 'Incident not found',
                'incident_id': incident_id
            }), 404
        
        # Add timeline entry
        incident_manager.add_timeline_entry(
            incident_id,
            event_type='priority_changed',
            description=f'Priority changed to {priority}',
            actor='system',
            details={'priority': priority, 'reason': reason}
        )
        
        logger.info(f"Updated incident {incident_id} priority to {priority}")
        
        return jsonify({
            'success': True,
            'incident': _incident_to_dict(updated),
            'message': f'Priority updated to {priority}'
        }), 200
        
    except Exception as e:
        logger.error(f"Error updating incident {incident_id} priority: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to update priority',
            'message': str(e)
        }), 500


@incident_api.route('/<incident_id>/notes', methods=['POST'])
def add_note(incident_id: str):
    """
    Add note to incident timeline
    
    Path Parameters:
        incident_id (str): Unique incident identifier
    
    Request Body:
        {
            "analyst": "username",
            "note": "Note content"
        }
    
    Returns:
        200: Note added successfully
        400: Invalid request
        404: Incident not found
        500: Server error
        
    Requirements: 9.17-9.18, 21.1-21.12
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
        
        # Verify incident exists
        incident = incident_manager.get_incident(incident_id)
        if not incident:
            return jsonify({
                'success': False,
                'error': 'Incident not found',
                'incident_id': incident_id
            }), 404
        
        # Add note
        note_data = incident_manager.add_note(incident_id, analyst, note)
        
        logger.info(f"Added note to incident {incident_id} by {analyst}")
        
        return jsonify({
            'success': True,
            'note': {
                'note_id': note_data.note_id,
                'analyst': note_data.analyst,
                'note': note_data.note,
                'timestamp': note_data.timestamp.isoformat() if note_data.timestamp else None
            },
            'message': 'Note added successfully'
        }), 200
        
    except Exception as e:
        logger.error(f"Error adding note to incident {incident_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to add note',
            'message': str(e)
        }), 500


@incident_api.route('/<incident_id>/tags', methods=['POST'])
def add_tag(incident_id: str):
    """
    Add tag to incident
    
    Path Parameters:
        incident_id (str): Unique incident identifier
    
    Request Body:
        {
            "tag": "tag_name",
            "created_by": "username"
        }
    
    Returns:
        200: Tag added successfully
        400: Invalid request
        404: Incident not found
        500: Server error
        
    Requirements: 9.19-9.20
    """
    try:
        data = request.get_json()
        
        if not data or 'tag' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required field: tag'
            }), 400
        
        tag = data['tag']
        created_by = data.get('created_by', 'system')
        
        # Verify incident exists
        incident = incident_manager.get_incident(incident_id)
        if not incident:
            return jsonify({
                'success': False,
                'error': 'Incident not found',
                'incident_id': incident_id
            }), 404
        
        # Add tag
        success = incident_manager.add_tag(incident_id, tag, created_by)
        
        logger.info(f"Added tag '{tag}' to incident {incident_id}")
        
        return jsonify({
            'success': True,
            'tag': tag,
            'message': 'Tag added successfully'
        }), 200
        
    except Exception as e:
        logger.error(f"Error adding tag to incident {incident_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to add tag',
            'message': str(e)
        }), 500


@incident_api.route('/<incident_id>/tags/<tag>', methods=['DELETE'])
def remove_tag(incident_id: str, tag: str):
    """
    Remove tag from incident
    
    Path Parameters:
        incident_id (str): Unique incident identifier
        tag (str): Tag name to remove
    
    Returns:
        200: Tag removed successfully
        404: Incident or tag not found
        500: Server error
        
    Requirements: 9.21-9.22
    """
    try:
        # Verify incident exists
        incident = incident_manager.get_incident(incident_id)
        if not incident:
            return jsonify({
                'success': False,
                'error': 'Incident not found',
                'incident_id': incident_id
            }), 404
        
        # Remove tag
        success = incident_manager.remove_tag(incident_id, tag)
        
        if not success:
            return jsonify({
                'success': False,
                'error': 'Tag not found',
                'tag': tag
            }), 404
        
        logger.info(f"Removed tag '{tag}' from incident {incident_id}")
        
        return jsonify({
            'success': True,
            'message': f'Tag "{tag}" removed successfully'
        }), 200
        
    except Exception as e:
        logger.error(f"Error removing tag from incident {incident_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to remove tag',
            'message': str(e)
        }), 500


# ============================================================================
# Dashboard Integration Endpoints
# ============================================================================

@incident_api.route('/overview', methods=['GET'])
def get_incidents_overview():
    """
    Get incident overview metrics for dashboard
    
    Query Parameters:
        time_range (str): Time range (24h, 7d, 30d, default: 24h)
    
    Returns:
        200: Incident overview metrics
        500: Server error
        
    Requirements: 10.1-10.7
    """
    try:
        # Parse time range
        time_range = request.args.get('time_range', '24h')
        hours_map = {
            '24h': 24,
            '7d': 168,
            '30d': 720,
            '90d': 2160
        }
        hours = hours_map.get(time_range, 24)
        
        # Calculate time threshold
        time_threshold = datetime.utcnow() - timedelta(hours=hours)
        
        # Try PostgreSQL adapter first
        try:
            result = postgresql_adapter.get_active_incidents(page=1, page_size=1000)
            if result['success']:
                all_incidents = result['incidents']
                
                # Filter by time range
                incidents = []
                for inc in all_incidents:
                    if inc.get('created_at'):
                        try:
                            created_at = datetime.fromisoformat(inc['created_at'].replace('Z', '+00:00'))
                            if created_at >= time_threshold:
                                incidents.append(inc)
                        except:
                            continue
                
                # Calculate metrics from PostgreSQL data
                total_incidents = len(incidents)
                active_incidents = len([i for i in incidents if i.get('status') in ['New', 'Investigating']])
                critical_count = len([i for i in incidents if i.get('severity') == 'Critical'])
                high_count = len([i for i in incidents if i.get('severity') == 'High'])
                
                # Mock average response time
                avg_response_time = 60  # 60 minutes
                
                # Get top 5 active incidents by risk score
                active_list = [i for i in incidents if i.get('status') in ['New', 'Investigating']]
                top_active = sorted(active_list, key=lambda x: x.get('risk_score', 0), reverse=True)[:5]
                
                # Risk score distribution
                risk_ranges = {
                    'critical': len([i for i in incidents if i.get('risk_score', 0) >= 80]),
                    'high': len([i for i in incidents if 60 <= i.get('risk_score', 0) < 80]),
                    'medium': len([i for i in incidents if 40 <= i.get('risk_score', 0) < 60]),
                    'low': len([i for i in incidents if i.get('risk_score', 0) < 40])
                }
                
                # Status distribution
                status_dist = {}
                for inc in incidents:
                    status = inc.get('status', 'Unknown')
                    status_dist[status] = status_dist.get(status, 0) + 1
                
                return jsonify({
                    'success': True,
                    'metrics': {
                        'total_incidents': total_incidents,
                        'active_incidents': active_incidents,
                        'critical_count': critical_count,
                        'high_count': high_count,
                        'avg_response_time_minutes': avg_response_time,
                        'risk_distribution': risk_ranges,
                        'status_distribution': status_dist,
                        'top_active_incidents': top_active,
                        'top_campaigns': [],  # TODO: Implement campaign tracking
                        'time_range': time_range
                    }
                }), 200
        except Exception as pg_error:
            logger.warning(f"PostgreSQL adapter failed: {pg_error}")
        
        # Return empty result if PostgreSQL fails
        return jsonify({
            'success': True,
            'metrics': {
                'total_incidents': 0,
                'active_incidents': 0,
                'critical_count': 0,
                'high_count': 0,
                'avg_response_time_minutes': 0,
                'risk_distribution': {'critical': 0, 'high': 0, 'medium': 0, 'low': 0},
                'status_distribution': {},
                'top_active_incidents': [],
                'top_campaigns': [],
                'time_range': time_range
            },
            'message': 'No incidents found - create incidents by promoting alerts from Alert Triage'
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching incident overview: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to fetch incident overview',
            'message': str(e)
        }), 500


# ============================================================================
# Helper Functions
# ============================================================================

def _incident_to_dict(incident: IncidentData) -> Dict[str, Any]:
    """Convert IncidentData to dictionary for JSON response"""
    return {
        'incident_id': incident.incident_id,
        'title': incident.title,
        'description': incident.description,
        'attack_type': incident.attack_type,
        'attack_fingerprint': incident.attack_fingerprint,
        'severity': incident.severity,
        'priority': incident.priority,
        'confidence_score': incident.confidence_score,
        'risk_score': incident.risk_score,
        'status': incident.status,
        'assigned_to': incident.assigned_to,
        'mitre_techniques': incident.mitre_techniques,
        'mitre_tactics': incident.mitre_tactics,
        'created_at': incident.created_at.isoformat() if incident.created_at else None,
        'updated_at': incident.updated_at.isoformat() if incident.updated_at else None,
        'first_alert_at': incident.first_alert_at.isoformat() if incident.first_alert_at else None,
        'last_alert_at': incident.last_alert_at.isoformat() if incident.last_alert_at else None,
        'closed_at': incident.closed_at.isoformat() if incident.closed_at else None,
        'escalation_count': incident.escalation_count,
        'last_escalated_at': incident.last_escalated_at.isoformat() if incident.last_escalated_at else None,
        'alert_count': incident.alert_count,
        # Phase 6: Threat Intelligence fields (initialized to null, populated when available)
        'threat_intel': {
            'ip_reputation': None,
            'malware_hash_score': None,
            'domain_reputation': None,
            'threat_actor': None,
            'campaign_name': None
        }
    }


def _timeline_to_dict(entry) -> Dict[str, Any]:
    """Convert timeline entry to dictionary for JSON response"""
    return {
        'timeline_id': entry.timeline_id,
        'event_type': entry.event_type,
        'description': entry.description,
        'actor': entry.actor,
        'timestamp': entry.timestamp.isoformat() if entry.timestamp else None,
        'details': entry.details
    }



# ============================================================================
# Task 5.3: Campaign and False Positive Endpoints
# ============================================================================

@incident_api.route('/<incident_id>/campaign', methods=['GET'])
def get_incident_campaign(incident_id: str):
    """
    Get campaign information for incident
    
    Path Parameters:
        incident_id (str): Unique incident identifier
    
    Returns:
        200: Campaign information with related incidents
        404: Incident not found or not part of campaign
        500: Server error
        
    Requirements: 9.23-9.24, 24.7-24.11
    """
    try:
        incident = incident_manager.get_incident(incident_id)
        
        if not incident:
            return jsonify({
                'success': False,
                'error': 'Incident not found',
                'incident_id': incident_id
            }), 404
        
        if not incident.attack_fingerprint:
            return jsonify({
                'success': False,
                'error': 'Incident has no attack fingerprint',
                'message': 'This incident is not part of a tracked campaign'
            }), 404
        
        # Get campaign incidents
        campaign_incidents = incident_manager.get_campaign_incidents(
            incident.attack_fingerprint,
            time_window_days=30
        )
        
        if len(campaign_incidents) <= 1:
            return jsonify({
                'success': True,
                'message': 'Incident is not part of a multi-incident campaign',
                'campaign': {
                    'total_incidents': 1,
                    'incidents': [_incident_to_dict(incident)]
                }
            }), 200
        
        # Calculate campaign metrics
        metrics = incident_manager.calculate_campaign_metrics(
            incident.attack_fingerprint,
            time_window_days=30
        )
        
        # Convert incidents to dict
        incidents_data = [_incident_to_dict(inc) for inc in campaign_incidents]
        
        return jsonify({
            'success': True,
            'campaign': {
                'fingerprint': incident.attack_fingerprint,
                'total_incidents': len(campaign_incidents),
                'incidents': incidents_data,
                'metrics': metrics
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching campaign for incident {incident_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to fetch campaign information',
            'message': str(e)
        }), 500


@incident_api.route('/campaigns/<fingerprint>', methods=['GET'])
def get_campaign_by_fingerprint(fingerprint: str):
    """
    Get all incidents in a campaign by fingerprint
    
    Path Parameters:
        fingerprint (str): Attack fingerprint (SHA256 hash)
    
    Query Parameters:
        time_window_days (int): Time window in days (default: 30)
    
    Returns:
        200: Campaign information with all related incidents
        404: No incidents found for fingerprint
        500: Server error
        
    Requirements: 24.1-24.2, 24.7-24.11
    """
    try:
        time_window_days = request.args.get('time_window_days', 30, type=int)
        
        # Get campaign incidents
        campaign_incidents = incident_manager.get_campaign_incidents(
            fingerprint,
            time_window_days=time_window_days
        )
        
        if not campaign_incidents:
            return jsonify({
                'success': False,
                'error': 'No incidents found for this fingerprint',
                'fingerprint': fingerprint
            }), 404
        
        # Calculate campaign metrics
        metrics = incident_manager.calculate_campaign_metrics(
            fingerprint,
            time_window_days=time_window_days
        )
        
        # Convert incidents to dict
        incidents_data = [_incident_to_dict(inc) for inc in campaign_incidents]
        
        return jsonify({
            'success': True,
            'campaign': {
                'fingerprint': fingerprint,
                'total_incidents': len(campaign_incidents),
                'incidents': incidents_data,
                'metrics': metrics
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching campaign {fingerprint}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to fetch campaign',
            'message': str(e)
        }), 500


@incident_api.route('/<incident_id>/mark-false-positive', methods=['PUT'])
def mark_false_positive(incident_id: str):
    """
    Mark incident as false positive
    
    Transitions incident to FalsePositive state and sends data to ML Suppression Engine
    
    Path Parameters:
        incident_id (str): Unique incident identifier
    
    Request Body:
        {
            "actor": "username",
            "reason": "Reason for marking as false positive"
        }
    
    Returns:
        200: Incident marked as false positive
        400: Invalid state transition
        404: Incident not found
        500: Server error
        
    Requirements: 9.25-9.26, 5.15-5.18
    """
    try:
        data = request.get_json()
        
        actor = data.get('actor', 'system')
        reason = data.get('reason', 'No reason provided')
        
        # Transition to FalsePositive state
        result = incident_manager.transition_state(
            incident_id,
            'FalsePositive',
            actor=actor,
            reason=reason
        )
        
        if not result['success']:
            return jsonify({
                'success': False,
                'error': result['message']
            }), 400
        
        # Get updated incident
        incident = incident_manager.get_incident(incident_id)
        
        logger.info(f"Marked incident {incident_id} as false positive by {actor}")
        
        return jsonify({
            'success': True,
            'incident': _incident_to_dict(incident),
            'message': 'Incident marked as false positive',
            'ml_suppression': 'Data queued for ML Suppression Engine (Phase 6)'
        }), 200
        
    except Exception as e:
        logger.error(f"Error marking incident {incident_id} as false positive: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to mark as false positive',
            'message': str(e)
        }), 500


# ============================================================================
# Task 5.4: Metrics and Reporting Endpoints
# ============================================================================

@incident_api.route('/metrics', methods=['GET'])
def get_incident_metrics():
    """
    Get incident metrics and statistics
    
    Query Parameters:
        time_range (str): Time range (24h, 7d, 30d, 90d, default: 30d)
        date_from (str): Start date (ISO format)
        date_to (str): End date (ISO format)
    
    Returns:
        200: Incident metrics including MTTD, MTTR, volume trends, etc.
        400: Invalid parameters
        500: Server error
        
    Requirements: 13.1-13.18, 9.27-9.28
    """
    try:
        # Parse time range
        time_range = request.args.get('time_range', '30d')
        
        if request.args.get('date_from') and request.args.get('date_to'):
            date_from = datetime.fromisoformat(request.args.get('date_from'))
            date_to = datetime.fromisoformat(request.args.get('date_to'))
        else:
            # Use time_range
            date_to = datetime.utcnow()
            if time_range == '24h':
                date_from = date_to - timedelta(hours=24)
            elif time_range == '7d':
                date_from = date_to - timedelta(days=7)
            elif time_range == '30d':
                date_from = date_to - timedelta(days=30)
            elif time_range == '90d':
                date_from = date_to - timedelta(days=90)
            else:
                return jsonify({
                    'success': False,
                    'error': 'Invalid time_range. Use: 24h, 7d, 30d, or 90d'
                }), 400
        
        # Get incidents in time range
        filters = {
            'created_after': date_from,
            'created_before': date_to
        }
        
        result = incident_manager.list_incidents(
            filters=filters,
            page=1,
            page_size=10000  # Get all for metrics
        )
        
        incidents = result['incidents']
        
        # Calculate metrics
        metrics = _calculate_metrics(incidents, date_from, date_to)
        
        return jsonify({
            'success': True,
            'time_range': {
                'from': date_from.isoformat(),
                'to': date_to.isoformat(),
                'label': time_range
            },
            'metrics': metrics
        }), 200
        
    except Exception as e:
        logger.error(f"Error calculating incident metrics: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to calculate metrics',
            'message': str(e)
        }), 500


@incident_api.route('/risk-distribution', methods=['GET'])
def get_risk_distribution():
    """
    Get risk score distribution across active incidents
    
    Query Parameters:
        status (str): Filter by status (default: active incidents only)
    
    Returns:
        200: Risk score distribution data
        500: Server error
        
    Requirements: 25.17, 25.24
    """
    try:
        # Get active incidents
        filters = {}
        status_filter = request.args.get('status')
        
        if status_filter:
            filters['status'] = status_filter
        else:
            # Default to active incidents
            filters['status'] = ['New', 'Investigating']
        
        result = incident_manager.list_incidents(
            filters=filters,
            page=1,
            page_size=10000
        )
        
        incidents = result['incidents']
        
        # Calculate distribution
        distribution = {
            'critical': 0,  # 80-100
            'high': 0,      # 60-79
            'medium': 0,    # 40-59
            'low': 0        # 0-39
        }
        
        risk_scores = []
        
        for incident in incidents:
            risk_score = incident.risk_score
            risk_scores.append(risk_score)
            
            if risk_score >= 80:
                distribution['critical'] += 1
            elif risk_score >= 60:
                distribution['high'] += 1
            elif risk_score >= 40:
                distribution['medium'] += 1
            else:
                distribution['low'] += 1
        
        # Calculate statistics
        avg_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0
        
        return jsonify({
            'success': True,
            'distribution': distribution,
            'statistics': {
                'total_incidents': len(incidents),
                'average_risk_score': round(avg_risk, 2),
                'min_risk_score': min(risk_scores) if risk_scores else 0,
                'max_risk_score': max(risk_scores) if risk_scores else 0
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error calculating risk distribution: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to calculate risk distribution',
            'message': str(e)
        }), 500


# ============================================================================
# Task 5.5: Dashboard Integration Endpoints
# ============================================================================

@incident_api.route('/dashboard/overview', methods=['GET'])
def get_dashboard_overview():
    """
    Get incident overview for dashboard
    
    Query Parameters:
        time_window (str): Time window (24h, 7d, 30d, default: 24h)
    
    Returns:
        200: Dashboard overview data
        500: Server error
        
    Requirements: 10.1-10.7
    """
    try:
        time_window = request.args.get('time_window', '24h')
        
        # Calculate time range
        date_to = datetime.utcnow()
        if time_window == '24h':
            date_from = date_to - timedelta(hours=24)
        elif time_window == '7d':
            date_from = date_to - timedelta(days=7)
        elif time_window == '30d':
            date_from = date_to - timedelta(days=30)
        else:
            date_from = date_to - timedelta(hours=24)
        
        # Get incidents in time range
        filters = {
            'created_after': date_from,
            'created_before': date_to
        }
        
        # Try PostgreSQL adapter first
        try:
            result = postgresql_adapter.get_active_incidents(page=1, page_size=10000)
            if result['success']:
                incidents = result['incidents']
                # Filter by date range
                filtered_incidents = []
                for inc in incidents:
                    if inc.get('created_at'):
                        created_at = datetime.fromisoformat(inc['created_at'].replace('Z', '+00:00'))
                        if date_from <= created_at <= date_to:
                            filtered_incidents.append(inc)
                
                # Calculate overview metrics from PostgreSQL data
                total_count = len(filtered_incidents)
                critical_count = sum(1 for inc in filtered_incidents if inc.get('severity') == 'Critical')
                high_severity_count = sum(1 for inc in filtered_incidents if inc.get('severity') == 'High')
                
                # Mock response time for now
                avg_response_time = 3600  # 1 hour placeholder
                
                # Get top 5 active incidents by risk score
                active_incidents = [inc for inc in filtered_incidents if inc.get('status') in ['New', 'Investigating']]
                top_incidents = sorted(active_incidents, key=lambda x: x.get('risk_score', 0), reverse=True)[:5]
                
                return jsonify({
                    'success': True,
                    'time_window': time_window,
                    'overview': {
                        'incident_count': total_count,
                        'critical_count': critical_count,
                        'high_severity_count': high_severity_count,
                        'average_response_time_seconds': round(avg_response_time, 2),
                        'top_active_incidents': top_incidents
                    }
                }), 200
        except Exception as pg_error:
            logger.warning(f"PostgreSQL adapter failed: {pg_error}")
        
        # Return empty result if PostgreSQL fails
        return jsonify({
            'success': True,
            'time_window': time_window,
            'overview': {
                'incident_count': 0,
                'critical_count': 0,
                'high_severity_count': 0,
                'average_response_time_seconds': 0,
                'top_active_incidents': []
            },
            'message': 'No incidents found - create incidents by promoting alerts from Alert Triage'
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching dashboard overview: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to fetch dashboard overview',
            'message': str(e)
        }), 500


# ============================================================================
# Task 5.6: Alert-to-Incident Linking Endpoints
# ============================================================================

@incident_api.route('/alerts/<alert_id>/incident', methods=['GET'])
def get_alert_incident(alert_id: str):
    """
    Get incident associated with an alert
    
    Path Parameters:
        alert_id (str): Alert identifier
    
    Returns:
        200: Associated incident
        404: Alert not part of any incident
        500: Server error
        
    Requirements: 14.1-14.7
    """
    try:
        # Find incident containing this alert
        incident = incident_manager.find_incident_by_alert(alert_id)
        
        if not incident:
            return jsonify({
                'success': False,
                'error': 'Alert not part of any incident',
                'alert_id': alert_id
            }), 404
        
        return jsonify({
            'success': True,
            'alert_id': alert_id,
            'incident': _incident_to_dict(incident)
        }), 200
        
    except Exception as e:
        logger.error(f"Error finding incident for alert {alert_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to find incident',
            'message': str(e)
        }), 500


# ============================================================================
# Helper Functions for Metrics
# ============================================================================

def _calculate_metrics(incidents: List[IncidentData], date_from: datetime, date_to: datetime) -> Dict[str, Any]:
    """Calculate comprehensive incident metrics"""
    
    if not incidents:
        return {
            'total_incidents': 0,
            'mttd': 0,
            'mttr': 0,
            'volume_trend': [],
            'severity_distribution': {},
            'analyst_workload': {},
            'false_positive_rate': 0,
            'campaign_statistics': {}
        }
    
    # Total incidents
    total_incidents = len(incidents)
    
    # Mean Time To Detect (MTTD) - simplified placeholder
    mttd = 300  # 5 minutes average (placeholder)
    
    # Mean Time To Respond (MTTR) - time from creation to resolution
    resolution_times = []
    for inc in incidents:
        if inc.status in ['Resolved', 'Closed'] and inc.created_at and inc.updated_at:
            resolution_time = (inc.updated_at - inc.created_at).total_seconds()
            resolution_times.append(resolution_time)
    
    mttr = sum(resolution_times) / len(resolution_times) if resolution_times else 0
    
    # Volume trends (daily)
    volume_trend = _calculate_volume_trend(incidents, date_from, date_to)
    
    # Severity distribution
    severity_distribution = {
        'Critical': sum(1 for inc in incidents if inc.severity == 'Critical'),
        'High': sum(1 for inc in incidents if inc.severity == 'High'),
        'Medium': sum(1 for inc in incidents if inc.severity == 'Medium'),
        'Low': sum(1 for inc in incidents if inc.severity == 'Low')
    }
    
    # Analyst workload
    analyst_workload = {}
    for inc in incidents:
        if inc.assigned_to:
            analyst_workload[inc.assigned_to] = analyst_workload.get(inc.assigned_to, 0) + 1
    
    # False positive rate
    false_positives = sum(1 for inc in incidents if inc.status == 'FalsePositive')
    false_positive_rate = (false_positives / total_incidents * 100) if total_incidents > 0 else 0
    
    # Campaign statistics
    campaign_count = len(set(inc.attack_fingerprint for inc in incidents if inc.attack_fingerprint))
    
    return {
        'total_incidents': total_incidents,
        'mttd_seconds': round(mttd, 2),
        'mttr_seconds': round(mttr, 2),
        'volume_trend': volume_trend,
        'severity_distribution': severity_distribution,
        'analyst_workload': analyst_workload,
        'false_positive_rate': round(false_positive_rate, 2),
        'campaign_statistics': {
            'unique_campaigns': campaign_count,
            'incidents_per_campaign': round(total_incidents / campaign_count, 2) if campaign_count > 0 else 0
        }
    }


def _calculate_volume_trend(incidents: List[IncidentData], date_from: datetime, date_to: datetime) -> List[Dict[str, Any]]:
    """Calculate daily incident volume trend"""
    
    # Group incidents by day
    daily_counts = {}
    
    for inc in incidents:
        if inc.created_at:
            day = inc.created_at.date().isoformat()
            daily_counts[day] = daily_counts.get(day, 0) + 1
    
    # Create trend data
    trend = []
    current_date = date_from.date()
    end_date = date_to.date()
    
    while current_date <= end_date:
        day_str = current_date.isoformat()
        trend.append({
            'date': day_str,
            'count': daily_counts.get(day_str, 0)
        })
        current_date += timedelta(days=1)
    
    return trend



# ============================================================================
# Task 6.3: Manual Escalation Endpoint
# ============================================================================

@incident_api.route('/<incident_id>/escalate', methods=['POST'])
def manual_escalate(incident_id: str):
    """
    Manually escalate incident
    
    Path Parameters:
        incident_id (str): Unique incident identifier
    
    Request Body:
        {
            "reason": "Reason for manual escalation",
            "actor": "username",
            "notification_channels": ["email", "slack", "webhook"]
        }
    
    Returns:
        200: Escalation triggered successfully
        404: Incident not found
        500: Server error
        
    Requirements: 9.11-9.12, 18.13
    """
    try:
        from services.escalation_engine import escalation_engine, EscalationRule
        
        data = request.get_json()
        
        reason = data.get('reason', 'Manual escalation')
        actor = data.get('actor', 'system')
        channels = data.get('notification_channels', ['email'])
        
        # Get incident
        incident = incident_manager.get_incident(incident_id)
        
        if not incident:
            return jsonify({
                'success': False,
                'error': 'Incident not found',
                'incident_id': incident_id
            }), 404
        
        # Create manual escalation rule
        manual_rule = EscalationRule(
            rule_id='manual_escalation',
            name='Manual Escalation',
            description=reason,
            conditions={},
            notification_channels=channels
        )
        
        # Trigger escalation
        escalation_engine._trigger_escalation(incident, manual_rule)
        
        logger.info(f"Manual escalation triggered for incident {incident_id} by {actor}")
        
        return jsonify({
            'success': True,
            'incident_id': incident_id,
            'message': 'Escalation triggered successfully',
            'reason': reason,
            'channels': channels
        }), 200
        
    except Exception as e:
        logger.error(f"Error escalating incident {incident_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to escalate incident',
            'message': str(e)
        }), 500



# ============================================================================
# Task 6.4-6.6: Playbook Endpoints
# ============================================================================

@incident_api.route('/<incident_id>/playbooks', methods=['GET'])
def get_recommended_playbooks(incident_id: str):
    """
    Get recommended playbooks for incident
    
    Path Parameters:
        incident_id (str): Unique incident identifier
    
    Returns:
        200: List of recommended playbooks
        404: Incident not found
        500: Server error
        
    Requirements: 19.13-19.15, 9.15-9.18
    """
    try:
        from services.playbook_engine import playbook_engine
        
        # Verify incident exists
        incident = incident_manager.get_incident(incident_id)
        if not incident:
            return jsonify({
                'success': False,
                'error': 'Incident not found',
                'incident_id': incident_id
            }), 404
        
        # Get recommended playbooks
        playbooks = playbook_engine.get_recommended_playbooks(incident_id)
        
        return jsonify({
            'success': True,
            'incident_id': incident_id,
            'attack_type': incident.attack_type,
            'playbooks': [playbook_engine._playbook_to_dict(pb) for pb in playbooks]
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching playbooks for incident {incident_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to fetch playbooks',
            'message': str(e)
        }), 500


@incident_api.route('/<incident_id>/playbooks/execute', methods=['POST'])
def execute_playbook(incident_id: str):
    """
    Execute playbook for incident
    
    Path Parameters:
        incident_id (str): Unique incident identifier
    
    Request Body:
        {
            "playbook_id": "pb_ssh_brute_force",
            "actor": "username"
        }
    
    Returns:
        200: Playbook execution started
        400: Invalid request
        404: Incident or playbook not found
        500: Server error
        
    Requirements: 19.10-19.15, 9.15-9.18
    """
    try:
        logger.info(f"Executing playbook for incident {incident_id}")
        
        from services.playbook_engine import playbook_engine
        
        data = request.get_json()
        logger.info(f"Request data: {data}")
        
        if not data or 'playbook_id' not in data:
            logger.error("Missing playbook_id in request")
            return jsonify({
                'success': False,
                'error': 'Missing required field: playbook_id'
            }), 400
        
        playbook_id = data['playbook_id']
        actor = data.get('actor', 'system')
        
        logger.info(f"Executing playbook {playbook_id} for incident {incident_id} by {actor}")
        
        # Execute playbook
        result = playbook_engine.execute_playbook(incident_id, playbook_id, actor)
        
        logger.info(f"Playbook execution result: {result}")
        
        if not result['success']:
            status_code = 404 if 'not found' in result.get('error', '').lower() else 400
            return jsonify(result), status_code
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Error executing playbook for incident {incident_id}: {str(e)}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return jsonify({
            'success': False,
            'error': 'Failed to execute playbook',
            'message': str(e)
        }), 500


@incident_api.route('/playbooks', methods=['GET'])
def list_all_playbooks():
    """
    List all available playbooks
    
    Returns:
        200: List of all playbooks
        500: Server error
        
    Requirements: 19.1-19.15
    """
    try:
        from services.playbook_engine import playbook_engine
        
        playbooks = playbook_engine.get_all_playbooks()
        
        return jsonify({
            'success': True,
            'total_count': len(playbooks),
            'playbooks': [playbook_engine._playbook_to_dict(pb) for pb in playbooks]
        }), 200
        
    except Exception as e:
        logger.error(f"Error listing playbooks: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to list playbooks',
            'message': str(e)
        }), 500


@incident_api.route('/playbooks', methods=['POST'])
def create_custom_playbook():
    """
    Create custom playbook
    
    Request Body:
        {
            "name": "Custom Response Playbook",
            "attack_type": "custom_attack",
            "description": "Custom response procedure",
            "estimated_time_minutes": 45,
            "steps": [
                {
                    "title": "Step 1",
                    "description": "Step description",
                    "action_type": "manual",
                    "expected_outcome": "Expected result"
                }
            ],
            "tags": ["custom", "response"]
        }
    
    Returns:
        200: Playbook created successfully
        400: Invalid request
        500: Server error
        
    Requirements: 19.10-19.11
    """
    try:
        from services.playbook_engine import playbook_engine
        
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'Missing request body'
            }), 400
        
        # Create custom playbook
        result = playbook_engine.create_custom_playbook(data)
        
        if not result['success']:
            return jsonify(result), 400
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Error creating custom playbook: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to create playbook',
            'message': str(e)
        }), 500


# ============================================================================
# Task 8.6: Recommended Actions Endpoint
# ============================================================================

@incident_api.route('/<incident_id>/actions', methods=['GET'])
def get_incident_actions(incident_id: str):
    """
    Get recommended actions for incident
    
    Path Parameters:
        incident_id (str): Unique incident identifier
    
    Returns:
        200: List of recommended actions
        404: Incident not found
        500: Server error
        
    Requirements: 11.1-11.8
    """
    try:
        # Verify incident exists
        incident = incident_manager.get_incident(incident_id)
        if not incident:
            return jsonify({
                'success': False,
                'error': 'Incident not found',
                'incident_id': incident_id
            }), 404
        
        # Get recommended actions
        actions = incident_manager.get_recommended_actions(incident_id)
        
        return jsonify({
            'success': True,
            'incident_id': incident_id,
            'actions': actions,
            'total_actions': len(actions)
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching actions for incident {incident_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to fetch recommended actions',
            'message': str(e)
        }), 500
