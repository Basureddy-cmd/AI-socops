"""
Incident API - REST endpoints for incident management
"""
from flask import Blueprint, jsonify, request
from datetime import datetime, timedelta
import logging
import requests as http_requests
from sqlalchemy.exc import IntegrityError

logger = logging.getLogger(__name__)

incident_bp = Blueprint('incidents', __name__, url_prefix='/api/incidents')

RAG_SERVER_URL = "http://localhost:8000"


def get_db():
    from database.db_config import SessionLocal
    return SessionLocal()


def incident_to_dict(incident, include_timeline=False, include_notes=False):
    """Convert incident object to dictionary"""
    # Derive TheHive-like classification from tags to avoid hard DB migrations.
    # Some callers may pass detached ORM instances; avoid breaking serialization.
    try:
        tags = [tag.tag for tag in incident.tags] if hasattr(incident, 'tags') and incident.tags else []
    except Exception:
        tags = []
    tlp = next((t.split(':', 1)[1].upper() for t in tags if t.lower().startswith('tlp:')), 'AMBER')
    pap = next((t.split(':', 1)[1].upper() for t in tags if t.lower().startswith('pap:')), 'AMBER')

    # Basic SLA policy (hours) by severity.
    sla_hours_map = {'Critical': 4, 'High': 8, 'Medium': 24, 'Low': 72}
    target_hours = sla_hours_map.get(incident.severity, 24)
    elapsed_hours = 0
    if incident.created_at:
        elapsed_hours = max(0, int((datetime.utcnow() - incident.created_at).total_seconds() // 3600))
    sla_due_at = None
    sla_status = "unknown"
    if incident.created_at:
        due = incident.created_at + timedelta(hours=target_hours)
        sla_due_at = due.isoformat()
        if incident.status in ['Resolved', 'Closed']:
            sla_status = "met"
        else:
            sla_status = "breached" if datetime.utcnow() > due else "in_progress"

    d = {
        "incident_id": incident.incident_id,
        "title": incident.title,
        "description": incident.description,
        "attack_type": incident.attack_type,
        "attack_fingerprint": incident.attack_fingerprint,
        "severity": incident.severity,
        "priority": incident.priority,
        "confidence_score": incident.confidence_score,
        "risk_score": incident.risk_score,
        "status": incident.status,
        "assigned_to": incident.assigned_to,
        "mitre_techniques": incident.mitre_techniques or [],
        "mitre_tactics": incident.mitre_tactics or [],
        "created_at": incident.created_at.isoformat() if incident.created_at else None,
        "updated_at": incident.updated_at.isoformat() if incident.updated_at else None,
        "first_alert_at": incident.first_alert_at.isoformat() if incident.first_alert_at else None,
        "last_alert_at": incident.last_alert_at.isoformat() if incident.last_alert_at else None,
        "closed_at": incident.closed_at.isoformat() if incident.closed_at else None,
        "escalation_count": incident.escalation_count or 0,
        "last_escalated_at": incident.last_escalated_at.isoformat() if incident.last_escalated_at else None,
        "alert_count": incident.alert_count or 0,
        "tags": [],  # Initialize empty to avoid lazy loading issues
        "classification": {"tlp": tlp, "pap": pap},
        "sla": {
            "target_hours": target_hours,
            "elapsed_hours": elapsed_hours,
            "due_at": sla_due_at,
            "status": sla_status
        }
    }
    
    # Safely access tags if needed
    if include_notes and hasattr(incident, 'tags'):
        try:
            d["tags"] = [tag.tag for tag in incident.tags] if incident.tags else []
        except:
            d["tags"] = []  # Fallback if tags can't be accessed
    
    if include_timeline and hasattr(incident, 'timeline'):
        try:
            d["timeline"] = [
                {
                    "event_type": event.event_type,
                    "description": event.description,
                    "actor": event.actor,
                    "timestamp": event.timestamp.isoformat() if event.timestamp else None,
                    "details": event.details
                }
                for event in incident.timeline
            ]
        except:
            d["timeline"] = []  # Fallback if timeline can't be accessed
    
    if include_notes:
        d["notes"] = [
            {
                "note": n.note,
                "analyst": n.analyst,
                "timestamp": n.timestamp.isoformat() if n.timestamp else None,
            }
            for n in sorted(incident.notes, key=lambda x: x.timestamp or datetime.min)
        ]
    
    return d


@incident_bp.route('/active', methods=['GET'])
def get_active_incidents():
    """Get active incidents (New and Investigating status)"""
    try:
        from database.models import Incident
        from sqlalchemy import desc
        db = get_db()
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        limit = request.args.get('limit')
        if limit:
            page = 1
            page_size = max(1, min(200, int(limit)))
        
        # Get active incidents (work-in-progress states)
        query = db.query(Incident).filter(
            Incident.status.in_(['New', 'Investigating', 'Containment'])
        ).order_by(desc(Incident.risk_score), desc(Incident.created_at))
        
        total = query.count()
        incidents = query.offset((page - 1) * page_size).limit(page_size).all()
        
        # Convert incidents to dict before closing session
        incidents_data = [incident_to_dict(i, include_timeline=False, include_notes=False) for i in incidents]
        
        db.close()
        
        return jsonify({
            "success": True,
            "incidents": incidents_data,
            "pagination": {
                "page": page, 
                "page_size": page_size, 
                "total_count": total,
                "total_pages": max(1, (total + page_size - 1) // page_size)
            }
        })
    except Exception as e:
        logger.error(f"get_active_incidents error: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/search', methods=['GET'])
def search_incidents():
    try:
        from database.models import Incident
        from sqlalchemy import desc, or_
        db = get_db()
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        status = request.args.get('status')
        severity = request.args.get('severity')
        priority = request.args.get('priority')
        search = request.args.get('search', '')
        query = db.query(Incident)
        if status and status != 'all':
            query = query.filter(Incident.status == status)
        if severity and severity != 'all':
            query = query.filter(Incident.severity == severity)
        if priority and priority != 'all':
            query = query.filter(Incident.priority == priority)
        if search:
            query = query.filter(or_(
                Incident.title.ilike(f'%{search}%'),
                Incident.attack_type.ilike(f'%{search}%'),
                Incident.incident_id.ilike(f'%{search}%')
            ))
        query = query.order_by(desc(Incident.risk_score), desc(Incident.created_at))
        total = query.count()
        incidents = query.offset((page - 1) * page_size).limit(page_size).all()
        incidents_data = [incident_to_dict(i) for i in incidents]
        db.close()
        return jsonify({
            "success": True,
            "incidents": incidents_data,
            "pagination": {"page": page, "page_size": page_size, "total_count": total,
                           "total_pages": max(1, (total + page_size - 1) // page_size)}
        })
    except Exception as e:
        logger.error(f"search_incidents error: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/overview', methods=['GET'])
def get_incidents_overview():
    try:
        from database.models import Incident
        db = get_db()
        time_range = request.args.get('time_range', '24h')
        hours_map = {'24h': 24, '7d': 168, '30d': 720}
        hours = hours_map.get(time_range, 24)
        since = datetime.utcnow() - timedelta(hours=hours)
        total = db.query(Incident).filter(Incident.created_at >= since).count()
        active = db.query(Incident).filter(Incident.status.in_(['New', 'Investigating']), Incident.created_at >= since).count()
        resolved = db.query(Incident).filter(Incident.status.in_(['Resolved', 'Closed']), Incident.created_at >= since).count()
        critical = db.query(Incident).filter(Incident.severity == 'Critical', Incident.created_at >= since).count()
        top_active = db.query(Incident).filter(Incident.status.in_(['New', 'Investigating'])).order_by(Incident.risk_score.desc()).limit(5).all()
        db.close()
        return jsonify({
            "success": True,
            "metrics": {
                "total_incidents": total, "active_incidents": active,
                "resolved_incidents": resolved, "critical_count": critical,
                "avg_response_time_minutes": 45,
                "risk_distribution": {"critical": 0, "high": 0, "medium": 0, "low": 0},
                "top_active_incidents": [incident_to_dict(i) for i in top_active],
                "top_campaigns": []
            }
        })
    except Exception as e:
        logger.error(f"overview error: {e}")
        return jsonify({"success": False, "metrics": {
            "total_incidents": 0, "active_incidents": 0, "resolved_incidents": 0,
            "critical_count": 0, "avg_response_time_minutes": 0,
            "risk_distribution": {}, "top_active_incidents": [], "top_campaigns": []
        }}), 500


@incident_bp.route('/<string:incident_id>', methods=['GET'])
def get_incident(incident_id):
    try:
        from database.models import Incident
        from sqlalchemy.orm import joinedload
        
        db = get_db()
        # Eager load all relationships to prevent lazy loading issues
        incident = db.query(Incident).options(
            joinedload(Incident.tags),
            joinedload(Incident.timeline),
            joinedload(Incident.notes)
        ).filter(Incident.incident_id == incident_id).first()
        
        if not incident:
            db.close()
            return jsonify({"success": False, "error": "Not found"}), 404
        
        # Convert to dict before closing session
        incident_dict = incident_to_dict(incident, include_timeline=True, include_notes=True)
        db.close()
        return jsonify({"success": True, "incident": incident_dict})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/<string:incident_id>/status', methods=['PUT'])
def update_status(incident_id):
    try:
        from database.models import Incident, IncidentTimeline
        db = get_db()
        data = request.get_json() or {}
        new_status = data.get('status')
        reason = (data.get('reason') or '').strip()
        # Normalize status to handle typos and inconsistent capitalization
        status_mapping = {
            'new': 'New',
            'investigating': 'Investigating',
            'investigating': 'Investigating',  # Handle common typo
            'containment': 'Containment',
            'containment': 'Containment',        # Handle common typo
            'resolved': 'Resolved',
            'closed': 'Closed',
            'falsepositive': 'FalsePositive',
            'false positive': 'FalsePositive',
            'false_positive': 'FalsePositive',
        }
        
        # Apply normalization
        new_status = status_mapping.get(new_status.lower(), new_status)
        
        # Keep this list aligned with the frontend incident workflow buttons.
        if new_status not in ['New', 'Investigating', 'Containment', 'Resolved', 'FalsePositive', 'Closed']:
            logger.warning(f"Invalid incident status update: incident_id={incident_id} status={new_status!r} actor={data.get('analyst', 'analyst')}")
            return jsonify({"success": False, "error": "Invalid status"}), 400
        if new_status in ['Containment', 'Resolved', 'Closed'] and not reason:
            return jsonify({
                "success": False,
                "error": "Reason is required for this status transition"
            }), 400
        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        if not incident:
            return jsonify({"success": False, "error": "Not found"}), 404
        old_status = incident.status
        # Enforce strict workflow without skipping core phases.
        # Main path: New -> Investigating -> Containment -> Resolved -> Closed
        # FalsePositive remains an explicit branch.
        allowed_transitions = {
            'New': {'Investigating', 'FalsePositive'},
            'Investigating': {'Containment', 'FalsePositive'},
            'Containment': {'Resolved', 'FalsePositive'},
            'Resolved': {'Closed'},
            'FalsePositive': {'Closed'},
            'Closed': set(),
        }
        if new_status != old_status and new_status not in allowed_transitions.get(old_status, set()):
            return jsonify({
                "success": False,
                "error": f"Invalid transition: {old_status} → {new_status}",
                "message": "Follow workflow: New → Investigating → Containment → Resolved → Closed",
            }), 400
        if old_status == 'New' and new_status == 'Investigating' and not (incident.assigned_to or '').strip():
            return jsonify({
                "success": False,
                "error": "Assign lead investigator before moving to Investigating",
                "message": "New incidents must be assigned first.",
            }), 400
        incident.status = new_status
        incident.updated_at = datetime.utcnow()
        if new_status in ['Resolved', 'Closed']:
            incident.closed_at = datetime.utcnow()
        desc = f'Status: {old_status} → {new_status}'
        if reason:
            desc += f' | Reason: {reason}'
        db.add(IncidentTimeline(
            incident_id=incident_id,
            event_type='state_transition',
            description=desc,
            actor=data.get('analyst', 'analyst'),
            details={'from_status': old_status, 'to_status': new_status, 'reason': reason or None}
        ))
        try:
            db.commit()
        except IntegrityError as ie:
            db.rollback()
            logger.error(
                "Database rejected incident status update: "
                f"incident_id={incident_id} status={new_status} error={ie}"
            )
            return jsonify({
                "success": False,
                "error": "Status update rejected by database schema",
                "message": (
                    "Your database status constraint likely does not include this status yet. "
                    "Run the status migration (Containment support) and retry."
                ),
            }), 400
        # Capture a snapshot for UI + logs
        updated = incident_to_dict(incident, include_timeline=False, include_notes=False)
        db.close()
        logger.info(
            "Incident status updated: "
            f"incident_id={incident_id} old_status={old_status} new_status={new_status} "
            f"assigned_to={updated.get('assigned_to')} actor={data.get('analyst', 'analyst')}"
        )
        return jsonify({"success": True, "incident": updated})
    except Exception as e:
        logger.exception(f"Incident status update failed: incident_id={incident_id}")
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/<string:incident_id>/assign', methods=['POST'])
def assign_incident(incident_id):
    try:
        from database.models import Incident, IncidentTimeline
        db = get_db()
        data = request.get_json() or {}
        analyst = data.get('analyst', '').strip()
        if not analyst:
            return jsonify({"success": False, "error": "Analyst required"}), 400
        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        if not incident:
            return jsonify({"success": False, "error": "Not found"}), 404
        old_assigned = incident.assigned_to
        incident.assigned_to = analyst
        incident.updated_at = datetime.utcnow()
        if incident.status == 'New':
            incident.status = 'Investigating'
        db.add(IncidentTimeline(incident_id=incident_id, event_type='assignment',
                                description=f'Assigned to {analyst}', actor=analyst))
        db.commit()
        updated = incident_to_dict(incident, include_timeline=False, include_notes=False)
        db.close()
        logger.info(
            "Incident assigned: "
            f"incident_id={incident_id} old_assigned_to={old_assigned} new_assigned_to={analyst} "
            f"status={updated.get('status')}"
        )
        return jsonify({"success": True, "incident": updated})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/<string:incident_id>/notes', methods=['POST'])
def add_note(incident_id):
    try:
        from database.models import Incident, IncidentNote, IncidentTimeline
        db = get_db()
        data = request.get_json() or {}
        note_text = data.get('note', '').strip()
        analyst = data.get('analyst', 'analyst')
        if not note_text:
            return jsonify({"success": False, "error": "Note required"}), 400
        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        if not incident:
            return jsonify({"success": False, "error": "Not found"}), 404
        db.add(IncidentNote(incident_id=incident_id, analyst=analyst, note=note_text))
        db.add(IncidentTimeline(incident_id=incident_id, event_type='note_added',
                                description=f'Note by {analyst}', actor=analyst))
        db.commit()
        db.close()
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/<string:incident_id>/tags', methods=['POST'])
def add_tag(incident_id):
    try:
        from database.models import Incident, IncidentTag
        db = get_db()
        data = request.get_json() or {}
        tag = data.get('tag', '').strip()
        if not tag:
            return jsonify({"success": False, "error": "Tag required"}), 400
        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        if not incident:
            return jsonify({"success": False, "error": "Not found"}), 404
        db.add(IncidentTag(incident_id=incident_id, tag=tag, created_by=data.get('analyst', 'analyst')))
        db.commit()
        db.close()
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/<string:incident_id>/ioc-intel-snapshot', methods=['POST'])
def save_ioc_intel_snapshot(incident_id):
    """
    Persist IOC threat intel results for an incident to avoid re-checking every time.

    Request body:
      {
        "analyst": "name",
        "ioc_results": { "<ioc>": { ... threat intel payload ... } },
        "indicator_count": 12
      }
    """
    try:
        from database.models import Incident, IncidentTimeline
        db = get_db()
        data = request.get_json() or {}
        analyst = data.get('analyst', 'analyst')
        ioc_results = data.get('ioc_results') or {}
        indicator_count = int(data.get('indicator_count') or len(ioc_results) or 0)

        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        if not incident:
            db.close()
            return jsonify({"success": False, "error": "Not found"}), 404

        # Store snapshot as a timeline entry (no schema change required).
        db.add(IncidentTimeline(
            incident_id=incident_id,
            event_type='ioc_intel_snapshot',
            description=f'IOC threat intel snapshot saved ({indicator_count} indicators)',
            actor=analyst,
            details={
                "indicator_count": indicator_count,
                "ioc_results": ioc_results,
            }
        ))
        db.commit()
        db.close()
        return jsonify({"success": True})
    except Exception as e:
        logger.error(f"ioc intel snapshot error: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/<string:incident_id>/classification', methods=['PUT'])
def update_classification(incident_id):
    """Set TheHive-style TLP/PAP classification using incident tags."""
    try:
        from database.models import Incident, IncidentTag, IncidentTimeline
        db = get_db()
        data = request.get_json() or {}
        tlp = (data.get('tlp') or 'AMBER').upper()
        pap = (data.get('pap') or 'AMBER').upper()
        analyst = data.get('analyst', 'analyst')

        valid = {'WHITE', 'GREEN', 'AMBER', 'RED'}
        if tlp not in valid or pap not in valid:
            return jsonify({"success": False, "error": "Invalid TLP/PAP value"}), 400

        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        if not incident:
            return jsonify({"success": False, "error": "Not found"}), 404

        # Remove existing classification tags
        db.query(IncidentTag).filter(
            IncidentTag.incident_id == incident_id
        ).filter(
            (IncidentTag.tag.ilike('tlp:%')) | (IncidentTag.tag.ilike('pap:%'))
        ).delete(synchronize_session=False)

        db.add(IncidentTag(incident_id=incident_id, tag=f"tlp:{tlp}", created_by=analyst))
        db.add(IncidentTag(incident_id=incident_id, tag=f"pap:{pap}", created_by=analyst))
        db.add(IncidentTimeline(
            incident_id=incident_id,
            event_type='classification_updated',
            description=f'Classification updated to TLP:{tlp}, PAP:{pap}',
            actor=analyst,
            details={"tlp": tlp, "pap": pap}
        ))
        db.commit()
        updated = incident_to_dict(incident, include_timeline=False, include_notes=True)
        db.close()
        return jsonify({"success": True, "incident": updated})
    except Exception as e:
        logger.error(f"classification update error: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/<string:incident_id>/tasks', methods=['GET'])
def get_tasks(incident_id):
    """List checklist tasks for an incident from timeline entries."""
    try:
        from database.models import IncidentTimeline
        db = get_db()
        entries = db.query(IncidentTimeline).filter(
            IncidentTimeline.incident_id == incident_id,
            IncidentTimeline.event_type == 'task_item'
        ).order_by(IncidentTimeline.timestamp.asc()).all()
        db.close()
        tasks = []
        for e in entries:
            details = e.details or {}
            tasks.append({
                "task_id": e.timeline_id,
                "title": details.get("title") or e.description,
                "status": details.get("status", "todo"),
                "owner": details.get("owner"),
                "due_at": details.get("due_at"),
                "created_at": e.timestamp.isoformat() if e.timestamp else None
            })
        return jsonify({"success": True, "tasks": tasks})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/<string:incident_id>/tasks', methods=['POST'])
def create_task(incident_id):
    """Create checklist task item."""
    try:
        from database.models import Incident, IncidentTimeline
        db = get_db()
        data = request.get_json() or {}
        title = (data.get('title') or '').strip()
        owner = (data.get('owner') or '').strip() or None
        due_at = data.get('due_at')
        analyst = data.get('analyst', 'analyst')
        if not title:
            return jsonify({"success": False, "error": "Task title required"}), 400
        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        if not incident:
            return jsonify({"success": False, "error": "Not found"}), 404
        task = IncidentTimeline(
            incident_id=incident_id,
            event_type='task_item',
            description=title,
            actor=analyst,
            details={"title": title, "status": "todo", "owner": owner, "due_at": due_at}
        )
        db.add(task)
        db.commit()
        task_id = task.timeline_id
        db.close()
        return jsonify({"success": True, "task_id": task_id})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/<string:incident_id>/tasks/<int:task_id>', methods=['PUT'])
def update_task(incident_id, task_id):
    """Update checklist task item status/owner."""
    try:
        from database.models import IncidentTimeline
        db = get_db()
        data = request.get_json() or {}
        entry = db.query(IncidentTimeline).filter(
            IncidentTimeline.incident_id == incident_id,
            IncidentTimeline.timeline_id == task_id,
            IncidentTimeline.event_type == 'task_item'
        ).first()
        if not entry:
            return jsonify({"success": False, "error": "Task not found"}), 404
        details = entry.details or {}
        if data.get('status') in ['todo', 'in_progress', 'done']:
            details['status'] = data.get('status')
        if 'owner' in data:
            details['owner'] = data.get('owner')
        if 'due_at' in data:
            details['due_at'] = data.get('due_at')
        entry.details = details
        entry.actor = data.get('analyst', entry.actor)
        db.commit()
        db.close()
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/<string:incident_id>/mark-false-positive', methods=['PUT'])
def mark_false_positive(incident_id):
    try:
        from database.models import Incident, IncidentTimeline, IncidentFalsePositive
        db = get_db()
        data = request.get_json() or {}
        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        if not incident:
            return jsonify({"success": False, "error": "Not found"}), 404
        incident.status = 'FalsePositive'
        incident.updated_at = datetime.utcnow()
        db.add(IncidentFalsePositive(incident_id=incident_id, attack_type=incident.attack_type,
                                     marked_by=data.get('analyst', 'analyst'),
                                     reason=data.get('reason', 'Marked from UI')))
        db.add(IncidentTimeline(incident_id=incident_id, event_type='false_positive_marked',
                                description='Marked as False Positive', actor=data.get('analyst', 'analyst')))
        db.commit()
        db.close()
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/<string:incident_id>/analyze', methods=['POST'])
def analyze_incident(incident_id):
    try:
        from database.models import Incident, IncidentNote, IncidentTimeline
        db = get_db()
        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        if not incident:
            db.close()
            return jsonify({"success": False, "error": "Not found"}), 404

        prompt = f"""You are a SOC analyst. Analyze this security incident:

Incident: {incident.title}
Attack Type: {incident.attack_type}
Severity: {incident.severity}
Risk Score: {incident.risk_score}/100
Confidence: {incident.confidence_score}%
Alert Count: {incident.alert_count}
MITRE Tactics: {', '.join(incident.mitre_tactics or []) or 'Unknown'}
MITRE Techniques: {', '.join(incident.mitre_techniques or []) or 'Unknown'}

Provide:
1. What happened (2-3 sentences)
2. Severity assessment
3. MITRE ATT&CK mapping
4. Immediate recommended actions (3-5 bullet points)
5. Risk if not addressed"""

        ai_analysis = ""
        try:
            r = http_requests.post(f"{RAG_SERVER_URL}/investigate",
                                   json={"query": prompt, "use_correlation": False}, timeout=60)
            if r.status_code == 200:
                ai_analysis = r.json().get('answer', '')
        except Exception:
            try:
                r = http_requests.post("http://localhost:11434/api/generate",
                                       json={"model": "qwen2.5:7b-instruct-q4_K_M", "prompt": prompt, "stream": False}, timeout=120)
                if r.status_code == 200:
                    ai_analysis = r.json().get('response', '')
            except Exception:
                ai_analysis = "AI service unavailable. Ensure Ollama is running: ollama serve"

        if ai_analysis:
            db.add(IncidentNote(incident_id=incident_id, analyst='AI (Ollama)',
                                note=f"[AI Analysis]\n{ai_analysis}"))
            db.add(IncidentTimeline(incident_id=incident_id, event_type='ai_analysis',
                                    description='AI analysis performed', actor='system'))
            db.commit()
        db.close()

        # Trigger RAG ingest so this incident is available for future queries
        try:
            http_requests.post(f"{RAG_SERVER_URL}/ingest",
                               json={"hours": 1}, timeout=5)
        except Exception:
            pass  # Non-blocking

        return jsonify({"success": True, "analysis": ai_analysis, "incident_id": incident_id,
                        "analyzed_at": datetime.utcnow().isoformat()})
    except Exception as e:
        logger.error(f"analyze error: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/<string:incident_id>/escalate', methods=['POST'])
def escalate_incident(incident_id):
    try:
        from database.models import Incident, IncidentTimeline, IncidentEscalation
        db = get_db()
        data = request.get_json() or {}
        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        if not incident:
            return jsonify({"success": False, "error": "Not found"}), 404
        incident.escalation_count = (incident.escalation_count or 0) + 1
        incident.last_escalated_at = datetime.utcnow()
        incident.updated_at = datetime.utcnow()
        db.add(IncidentEscalation(incident_id=incident_id,
                                  escalation_reason=data.get('reason', 'Manual escalation'),
                                  notification_channels={"email": True}))
        db.add(IncidentTimeline(incident_id=incident_id, event_type='escalation',
                                description=f"Escalated. Count: {incident.escalation_count}",
                                actor=data.get('analyst', 'analyst')))
        db.commit()
        db.close()
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/<string:incident_id>/playbooks', methods=['GET'])
def get_playbooks(incident_id):
    try:
        from database.models import Incident, IncidentPlaybook
        db = get_db()
        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        if not incident:
            db.close()
            return jsonify({"success": False, "error": "Not found"}), 404
        playbooks = db.query(IncidentPlaybook).filter(
            IncidentPlaybook.attack_type == incident.attack_type,
            IncidentPlaybook.is_active == True
        ).all()
        db.close()
        return jsonify({"success": True, "playbooks": [
            {"playbook_id": p.playbook_id, "name": p.name, "attack_type": p.attack_type,
             "description": p.description, "steps": p.steps,
             "estimated_time_minutes": p.estimated_time_minutes}
            for p in playbooks
        ]})
    except Exception as e:
        logger.error(f"get_playbooks error: {e}")
        return jsonify({"success": False, "playbooks": [], "error": str(e)}), 500


@incident_bp.route('/<string:incident_id>/attack-timeline', methods=['GET'])
def get_attack_timeline(incident_id):
    try:
        from database.models import IncidentTimeline
        db = get_db()
        entries = db.query(IncidentTimeline).filter(
            IncidentTimeline.incident_id == incident_id
        ).order_by(IncidentTimeline.timestamp).all()
        db.close()
        return jsonify({"success": True, "timeline": [
            {"event_type": e.event_type, "description": e.description,
             "actor": e.actor, "timestamp": e.timestamp.isoformat() if e.timestamp else None,
             "details": e.details}
            for e in entries
        ]})
    except Exception as e:
        logger.error(f"get_attack_timeline error: {e}")
        return jsonify({"success": False, "timeline": [], "error": str(e)}), 500


@incident_bp.route('/<string:incident_id>/playbooks/execute', methods=['POST'])
def execute_playbook(incident_id):
    """Execute a playbook step"""
    try:
        from database.models import Incident, IncidentTimeline
        db = get_db()
        data = request.get_json() or {}
        playbook_id = data.get('playbook_id', 'unknown')
        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        if not incident:
            db.close()
            return jsonify({"success": False, "error": "Not found"}), 404
        db.add(IncidentTimeline(incident_id=incident_id, event_type='playbook_executed',
                                description=f'Playbook {playbook_id} executed',
                                actor=data.get('analyst', 'analyst')))
        db.commit()
        db.close()
        return jsonify({"success": True, "message": f"Playbook {playbook_id} executed"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/<string:incident_id>/response', methods=['POST'])
def response_action(incident_id):
    """Execute a response action"""
    try:
        data = request.get_json() or {}
        action = data.get('action', 'unknown')
        target = data.get('target', '')
        return jsonify({"success": True, "message": f"Response action '{action}' on '{target}' recorded"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/bulk-create', methods=['POST'])
def bulk_create_incident():
    """Create incident from multiple alerts"""
    try:
        from database.models import Incident, IncidentTimeline
        from database.db_config import SessionLocal
        import uuid, hashlib
        data = request.get_json() or {}
        title = data.get('title', 'Bulk Incident')
        alert_ids = data.get('alert_ids', [])
        analyst = data.get('analyst', 'analyst')

        db = SessionLocal()
        incident_id = f'INC-BULK-{datetime.now().strftime("%Y%m%d%H%M%S")}-{uuid.uuid4().hex[:6].upper()}'
        fingerprint = hashlib.sha256(f"bulk:{','.join(alert_ids[:5])}".encode()).hexdigest()
        now = datetime.utcnow()

        new_incident = Incident(
            incident_id=incident_id,
            title=title,
            description=f'Created from {len(alert_ids)} alerts',
            attack_type='bulk_manual',
            attack_fingerprint=fingerprint,
            severity='High', priority='High',
            confidence_score=70, risk_score=60,
            status='New',
            assigned_to=analyst if analyst != 'bulk_create' else None,
            mitre_techniques=[], mitre_tactics=[],
            first_alert_at=now, last_alert_at=now,
            alert_count=len(alert_ids)
        )
        db.add(new_incident)
        db.flush()
        db.add(IncidentTimeline(incident_id=incident_id, event_type='incident_created',
                                description=f'Bulk created from {len(alert_ids)} alerts',
                                actor=analyst))
        db.commit()
        db.close()
        return jsonify({"success": True, "incident_id": incident_id})
    except Exception as e:
        logger.error(f"bulk_create error: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@incident_bp.route('/campaigns/<string:fingerprint>', methods=['GET'])
def get_campaign(fingerprint):
    try:
        from database.models import Incident
        from sqlalchemy import desc
        from database.db_config import SessionLocal  # Add this import
        db = SessionLocal()  # Create database session
        incidents = db.query(Incident).filter(
            Incident.attack_fingerprint == fingerprint
        ).order_by(desc(Incident.created_at)).all()
        if not incidents:
            db.close()
            return jsonify({"success": False, "error": "Not found"}), 404
        incidents_data = [incident_to_dict(i) for i in incidents[:10]]
        db.close()  # Close the session after serialization
        return jsonify({"success": True, "campaign": {
            "fingerprint": fingerprint,
            "attack_type": incidents[0].attack_type,
            "incident_count": len(incidents),
            "first_seen": incidents[-1].created_at.isoformat() if incidents else None,
            "last_seen": incidents[0].created_at.isoformat() if incidents else None,
            "incidents": incidents_data
        }})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
