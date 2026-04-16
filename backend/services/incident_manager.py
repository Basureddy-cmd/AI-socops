"""
Incident Manager Service
Core business logic layer for incident lifecycle management

This service sits between the Correlation Engine and REST API, managing:
- Incident CRUD operations
- Lifecycle state transitions
- Risk score calculations
- Timeline and note management
- Database session handling

Requirements: 22.1-22.15
"""
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
from contextlib import contextmanager
import hashlib
import logging

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc

from database.db_config import get_db_session
from database.models import (
    Incident, IncidentAlert, IncidentTimeline, IncidentNote,
    IncidentTag, IncidentThreatIntel, IncidentCampaignLink,
    IncidentFalsePositive, IncidentEscalation
)
from services.cache_service import cached, CACHE_TTLS, generate_cache_key

logger = logging.getLogger(__name__)


# ============================================================================
# State Machine Configuration
# ============================================================================

# Valid state transitions for incident lifecycle
VALID_TRANSITIONS = {
    'New': ['Investigating', 'FalsePositive'],
    'Investigating': ['Resolved', 'FalsePositive'],
    'Resolved': ['Closed'],
    'FalsePositive': ['Closed'],
    'Closed': []  # Terminal state - no transitions out
}


# ============================================================================
# Core Dataclasses
# ============================================================================

@dataclass
class IncidentData:
    """Core incident data transfer object"""
    incident_id: str
    title: str
    description: str
    attack_type: str
    attack_fingerprint: str
    severity: str
    priority: str
    confidence_score: int
    risk_score: int
    status: str
    assigned_to: Optional[str] = None
    mitre_techniques: List[str] = field(default_factory=list)
    mitre_tactics: List[str] = field(default_factory=list)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    first_alert_at: Optional[datetime] = None
    last_alert_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    escalation_count: int = 0
    last_escalated_at: Optional[datetime] = None
    alert_count: int = 0


@dataclass
class TimelineEntryData:
    """Timeline entry data transfer object"""
    timeline_id: Optional[int] = None
    incident_id: Optional[str] = None
    event_type: str = ""
    description: str = ""
    details: Optional[Dict] = None
    actor: Optional[str] = None
    timestamp: Optional[datetime] = None


@dataclass
class IncidentNoteData:
    """Incident note data transfer object"""
    note_id: Optional[int] = None
    incident_id: Optional[str] = None
    analyst: str = ""
    note: str = ""
    timestamp: Optional[datetime] = None


@dataclass
class ThreatIntelligenceData:
    """Threat intelligence data transfer object"""
    ip_reputation: Optional[int] = None
    malware_hash_score: Optional[int] = None
    domain_reputation: Optional[int] = None
    threat_actor: Optional[str] = None
    campaign_name: Optional[str] = None
    intel_source: Optional[str] = None
    enriched_at: Optional[datetime] = None


@dataclass
class PlaybookExecutionData:
    """Playbook execution data transfer object"""
    playbook_id: str
    incident_id: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    status: str = "in_progress"
    steps_completed: int = 0


# ============================================================================
# Incident Manager Service
# ============================================================================

class IncidentManager:
    """
    Core service for incident management operations
    
    Provides:
    - CRUD operations for incidents
    - Timeline and note management
    - Tag and alert linking
    - Database session management
    """
    
    def __init__(self):
        """Initialize the incident manager"""
        self.logger = logging.getLogger(__name__)
    
    # ========================================================================
    # Database Session Management
    # ========================================================================
    
    @contextmanager
    def get_session(self):
        """
        Context manager for safe database session handling
        
        Usage:
            with incident_manager.get_session() as session:
                # Use session
                pass
        """
        session = get_db_session()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            self.logger.error(f"Database error: {str(e)}")
            raise
        finally:
            session.close()
    
    # ========================================================================
    # Incident ID Generation
    # ========================================================================
    
    def generate_incident_id(self, session: Session) -> str:
        """
        Generate globally unique incident ID
        Format: INC-YYYY-NNNNNN (e.g., INC-2026-000012)
        
        Args:
            session: Database session
            
        Returns:
            Unique incident ID string
        """
        current_year = datetime.utcnow().year
        
        # Get the highest incident number for current year
        prefix = f"INC-{current_year}-"
        last_incident = session.query(Incident).filter(
            Incident.incident_id.like(f"{prefix}%")
        ).order_by(desc(Incident.incident_id)).first()
        
        if last_incident:
            # Extract number and increment
            last_number = int(last_incident.incident_id.split('-')[-1])
            next_number = last_number + 1
        else:
            # First incident of the year
            next_number = 1
        
        # Format with zero padding
        incident_id = f"{prefix}{next_number:06d}"
        return incident_id
    
    # ========================================================================
    # Basic CRUD Operations
    # ========================================================================
    
    def create_incident(self, incident_data: Dict[str, Any], alert_ids: List[str]) -> IncidentData:
        """
        Create new incident with timeline entry
        
        Args:
            incident_data: Dictionary containing incident fields
            alert_ids: List of alert IDs to link to this incident
            
        Returns:
            IncidentData object with created incident
        """
        with self.get_session() as session:
            # Generate unique incident ID
            incident_id = self.generate_incident_id(session)
            
            # Create incident record
            incident = Incident(
                incident_id=incident_id,
                title=incident_data['title'],
                description=incident_data.get('description', ''),
                attack_type=incident_data['attack_type'],
                attack_fingerprint=incident_data['attack_fingerprint'],
                severity=incident_data['severity'],
                priority=incident_data['priority'],
                confidence_score=incident_data['confidence_score'],
                risk_score=incident_data['risk_score'],
                status='New',
                assigned_to=incident_data.get('assigned_to'),
                mitre_techniques=incident_data.get('mitre_techniques', []),
                mitre_tactics=incident_data.get('mitre_tactics', []),
                first_alert_at=incident_data['first_alert_at'],
                last_alert_at=incident_data['last_alert_at'],
                alert_count=len(alert_ids)
            )
            
            session.add(incident)
            session.flush()  # Get incident_id for relationships
            
            # Link alerts to incident
            for alert_id in alert_ids:
                incident_alert = IncidentAlert(
                    incident_id=incident_id,
                    alert_id=alert_id
                )
                session.add(incident_alert)
            
            # Create initial timeline entry
            self._add_timeline_entry_internal(
                session,
                incident_id,
                event_type='incident_created',
                description=f'Incident created: {incident.title}',
                actor='system',
                details={
                    'alert_count': len(alert_ids),
                    'attack_type': incident.attack_type,
                    'severity': incident.severity
                }
            )
            
            session.commit()
            
            self.logger.info(f"Created incident {incident_id} with {len(alert_ids)} alerts")
            
            return self._incident_to_dataclass(incident)
    
    def get_incident(self, incident_id: str) -> Optional[IncidentData]:
        """
        Retrieve incident with all related data
        
        Args:
            incident_id: Unique incident identifier
            
        Returns:
            IncidentData object or None if not found
        """
        with self.get_session() as session:
            incident = session.query(Incident).filter(
                Incident.incident_id == incident_id
            ).first()
            
            if not incident:
                return None
            
            return self._incident_to_dataclass(incident)
    
    def update_incident(self, incident_id: str, updates: Dict[str, Any]) -> Optional[IncidentData]:
        """
        Update incident fields
        
        Args:
            incident_id: Unique incident identifier
            updates: Dictionary of fields to update
            
        Returns:
            Updated IncidentData object or None if not found
        """
        with self.get_session() as session:
            incident = session.query(Incident).filter(
                Incident.incident_id == incident_id
            ).first()
            
            if not incident:
                return None
            
            # Update allowed fields
            allowed_fields = [
                'title', 'description', 'severity', 'priority', 'status',
                'assigned_to', 'risk_score', 'confidence_score',
                'mitre_techniques', 'mitre_tactics'
            ]
            
            for field, value in updates.items():
                if field in allowed_fields and hasattr(incident, field):
                    setattr(incident, field, value)
            
            incident.updated_at = datetime.utcnow()
            
            session.commit()
            
            self.logger.info(f"Updated incident {incident_id}")
            
            return self._incident_to_dataclass(incident)
    
    @cached(ttl=CACHE_TTLS['active_incidents'], key_prefix="incidents_list")
    def list_incidents(
        self,
        filters: Optional[Dict[str, Any]] = None,
        page: int = 1,
        page_size: int = 50
    ) -> Dict[str, Any]:
        """
        Query incidents with filtering and pagination
        
        Args:
            filters: Dictionary of filter criteria
            page: Page number (1-indexed)
            page_size: Number of results per page
            
        Returns:
            Dictionary with incidents list and pagination info
        """
        with self.get_session() as session:
            query = session.query(Incident)
            
            # Apply filters
            if filters:
                if 'status' in filters:
                    status_filter = filters['status']
                    if isinstance(status_filter, list):
                        query = query.filter(Incident.status.in_(status_filter))
                    else:
                        query = query.filter(Incident.status == status_filter)
                
                if 'severity' in filters:
                    query = query.filter(Incident.severity == filters['severity'])
                
                if 'priority' in filters:
                    query = query.filter(Incident.priority == filters['priority'])
                
                if 'attack_type' in filters:
                    query = query.filter(Incident.attack_type == filters['attack_type'])
                
                if 'assigned_to' in filters:
                    query = query.filter(Incident.assigned_to == filters['assigned_to'])
                
                if 'created_after' in filters:
                    query = query.filter(Incident.created_at >= filters['created_after'])
                
                if 'created_before' in filters:
                    query = query.filter(Incident.created_at <= filters['created_before'])
            
            # Get total count
            total_count = query.count()
            
            # Apply pagination
            offset = (page - 1) * page_size
            incidents = query.order_by(desc(Incident.created_at)).offset(offset).limit(page_size).all()
            
            return {
                'incidents': [self._incident_to_dataclass(inc) for inc in incidents],
                'total_count': total_count,
                'page': page,
                'page_size': page_size,
                'total_pages': (total_count + page_size - 1) // page_size
            }
    
    def delete_incident(self, incident_id: str) -> bool:
        """
        Soft delete incident (mark as Closed)
        
        Args:
            incident_id: Unique incident identifier
            
        Returns:
            True if successful, False if not found
        """
        with self.get_session() as session:
            incident = session.query(Incident).filter(
                Incident.incident_id == incident_id
            ).first()
            
            if not incident:
                return False
            
            # Soft delete by marking as Closed
            incident.status = 'Closed'
            incident.closed_at = datetime.utcnow()
            incident.updated_at = datetime.utcnow()
            
            # Add timeline entry
            self._add_timeline_entry_internal(
                session,
                incident_id,
                event_type='incident_closed',
                description='Incident closed (soft delete)',
                actor='system'
            )
            
            session.commit()
            
            self.logger.info(f"Soft deleted incident {incident_id}")
            
            return True
    
    # ========================================================================
    # State Machine Operations
    # ========================================================================
    
    def transition_state(
        self,
        incident_id: str,
        new_state: str,
        actor: str = 'system',
        reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Transition incident to new state with validation
        
        Validates state transitions against allowed paths and handles special cases:
        - False Positive → Send data to ML Suppression Engine
        - Closed → Terminal state (no further transitions)
        
        Args:
            incident_id: Unique incident identifier
            new_state: Target state to transition to
            actor: User or system performing the transition
            reason: Optional reason for the transition
            
        Returns:
            Dictionary with success status and message
            
        Raises:
            ValueError: If transition is invalid
        """
        with self.get_session() as session:
            # Get incident
            incident = session.query(Incident).filter(
                Incident.incident_id == incident_id
            ).first()
            
            if not incident:
                return {
                    'success': False,
                    'message': f'Incident {incident_id} not found'
                }
            
            old_state = incident.status
            
            # Validate transition
            if new_state not in VALID_TRANSITIONS.get(old_state, []):
                valid_transitions = ', '.join(VALID_TRANSITIONS.get(old_state, []))
                return {
                    'success': False,
                    'message': f'Invalid transition from {old_state} to {new_state}. Valid transitions: {valid_transitions or "none (terminal state)"}'
                }
            
            # Update incident state
            incident.status = new_state
            incident.updated_at = datetime.utcnow()
            
            # Handle special cases
            if new_state == 'Closed':
                incident.closed_at = datetime.utcnow()
            
            # Record state transition in timeline
            timeline_description = f'State changed: {old_state} → {new_state}'
            if reason:
                timeline_description += f' (Reason: {reason})'
            
            self._add_timeline_entry_internal(
                session,
                incident_id,
                event_type='state_transition',
                description=timeline_description,
                actor=actor,
                details={
                    'old_state': old_state,
                    'new_state': new_state,
                    'reason': reason
                }
            )
            
            # Special handling for False Positive
            if new_state == 'FalsePositive':
                self._handle_false_positive(session, incident, actor, reason)
            
            session.commit()
            
            self.logger.info(
                f"Transitioned incident {incident_id} from {old_state} to {new_state} by {actor}"
            )
            
            return {
                'success': True,
                'message': f'Successfully transitioned from {old_state} to {new_state}',
                'old_state': old_state,
                'new_state': new_state
            }
    
    def _handle_false_positive(
        self,
        session: Session,
        incident: Incident,
        actor: str,
        reason: Optional[str]
    ):
        """
        Handle false positive marking
        
        - Records false positive in database
        - Adds "False Positive" tag
        - Prepares data for ML Suppression Engine (Phase 6)
        
        Args:
            session: Database session
            incident: Incident object
            actor: User marking as false positive
            reason: Reason for false positive marking
        """
        # Record false positive
        false_positive = IncidentFalsePositive(
            incident_id=incident.incident_id,
            attack_type=incident.attack_type,
            marked_by=actor,
            reason=reason or 'No reason provided'
        )
        session.add(false_positive)
        
        # Add "False Positive" tag
        existing_tag = session.query(IncidentTag).filter(
            and_(
                IncidentTag.incident_id == incident.incident_id,
                IncidentTag.tag == 'False Positive'
            )
        ).first()
        
        if not existing_tag:
            fp_tag = IncidentTag(
                incident_id=incident.incident_id,
                tag='False Positive',
                created_by=actor
            )
            session.add(fp_tag)
        
        # Add timeline entry for false positive marking
        self._add_timeline_entry_internal(
            session,
            incident.incident_id,
            event_type='false_positive_marked',
            description=f'Marked as False Positive by {actor}',
            actor=actor,
            details={
                'reason': reason,
                'attack_type': incident.attack_type
            }
        )
        
        # Phase 6: Send data to ML Suppression Engine
        self._send_false_positive_to_ml(incident, actor, reason)
        
        self.logger.info(
            f"Incident {incident.incident_id} marked as False Positive. "
            f"ML Suppression Engine integration complete"
        )
    
    def _send_false_positive_to_ml(self, incident: Incident, actor: str, reason: Optional[str]):
        """
        Send false positive data to ML Suppression Engine
        
        Args:
            incident: Incident object
            actor: User marking as false positive
            reason: Reason for false positive marking
        """
        try:
            from services.integration_service import IntegrationService
            integration = IntegrationService()
            
            # Get alerts for this incident
            alert_ids = self.get_incident_alerts(incident.incident_id)
            
            # In production, we would fetch the actual alert data
            # For now, we'll use placeholder data
            placeholder_alerts = [{
                'rule': {
                    'id': incident.attack_type,
                    'description': f'False positive in {incident.attack_type}',
                    'level': 5,
                    'groups': ['alerts']
                },
                'data': {},
                'agent': {}
            }]
            
            result = integration.send_false_positive_to_ml(
                incident_id=incident.incident_id,
                attack_type=incident.attack_type,
                alerts=placeholder_alerts,
                reason=reason or 'No reason provided'
            )
            
            if result.get('success'):
                self.logger.info(
                    f"Sent false positive data to ML for incident {incident.incident_id}"
                )
            else:
                self.logger.warning(
                    f"Failed to send false positive to ML: {result.get('error')}"
                )
                
        except Exception as e:
            self.logger.warning(f"ML Suppression Engine unavailable: {str(e)}")
    
    # ========================================================================
    # Risk Score Calculation (Task 2.4)
    # ========================================================================
    
    def calculate_unified_risk_score(
        self,
        session: Session,
        incident: Incident,
        alerts: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Calculate unified risk score (0-100) with breakdown
        
        Formula: 40% alert_risk + 25% asset_criticality + 20% threat_intel + 15% attack_pattern
        
        Args:
            session: Database session
            incident: Incident object
            alerts: List of enriched alert dictionaries
            
        Returns:
            Dictionary with risk_score and breakdown
        """
        # Component 1: Alert Risk (40%)
        alert_risks = []
        for alert in alerts:
            risk = alert.get('risk_score', 50)
            alert_risks.append(risk)
        
        avg_alert_risk = sum(alert_risks) / len(alert_risks) if alert_risks else 50
        alert_component = avg_alert_risk * 0.40
        
        # Component 2: Asset Criticality (25%)
        target_hosts = self._extract_target_hosts(alerts)
        asset_criticality_score = self._get_asset_criticality_score(target_hosts)
        asset_component = asset_criticality_score * 0.25
        
        # Component 3: Threat Intelligence (20%)
        threat_intel_score = self._get_threat_intel_score(incident)
        threat_component = threat_intel_score * 0.20
        
        # Component 4: Attack Pattern (15%)
        pattern_score = self._get_attack_pattern_score(incident.attack_type)
        pattern_component = pattern_score * 0.15
        
        # Calculate final score
        risk_score = int(alert_component + asset_component + threat_component + pattern_component)
        
        # Auto-escalate if risk exceeds threshold
        if risk_score >= 85:
            incident.priority = 'Critical'
            self.logger.info(f"Auto-escalated incident {incident.incident_id} to Critical priority (risk_score={risk_score})")
        
        # Build breakdown for transparency
        breakdown = {
            'alert_risk': {
                'value': int(avg_alert_risk),
                'contribution': round(alert_component, 2),
                'weight': '40%'
            },
            'asset_criticality': {
                'value': int(asset_criticality_score),
                'contribution': round(asset_component, 2),
                'weight': '25%'
            },
            'threat_intel': {
                'value': int(threat_intel_score),
                'contribution': round(threat_component, 2),
                'weight': '20%'
            },
            'attack_pattern': {
                'value': int(pattern_score),
                'contribution': round(pattern_component, 2),
                'weight': '15%'
            }
        }
        
        return {
            'risk_score': risk_score,
            'breakdown': breakdown,
            'classification': self._classify_risk_score(risk_score)
        }
    
    def _extract_target_hosts(self, alerts: List[Dict[str, Any]]) -> List[str]:
        """Extract unique target hosts from alerts"""
        hosts = set()
        for alert in alerts:
            agent = alert.get('agent', {})
            host = agent.get('name') or agent.get('hostname')
            if host:
                hosts.add(host)
        return list(hosts)
    
    def _get_asset_criticality_score(self, target_hosts: List[str]) -> int:
        """
        Get asset criticality score from Asset Service
        
        Mapping: Critical=100, High=75, Medium=50, Low=25
        Default: Medium=50 when unavailable
        
        Requirements: 23.1-23.2, 25.4
        """
        if not target_hosts:
            return 50  # Default to medium
        
        try:
            from services.asset_service import AssetService
            asset_service = AssetService()
            
            # Get criticality scores for all target hosts
            criticality_scores_map = asset_service.get_asset_criticality(target_hosts)
            
            # Calculate average criticality
            scores = list(criticality_scores_map.values())
            avg_score = int(sum(scores) / len(scores)) if scores else 50
            
            self.logger.info(
                f"Asset criticality calculated: {len(target_hosts)} hosts, "
                f"average score: {avg_score}"
            )
            
            return avg_score
            
        except Exception as e:
            self.logger.warning(f"Asset Service unavailable, using default criticality: {str(e)}")
            return 50  # Default to medium when service unavailable
    
    def _get_threat_intel_score(self, incident: Incident) -> int:
        """
        Get threat intelligence score
        
        Uses ip_reputation and threat_actor fields when available
        Default: 50 when unavailable (Phase 6 integration)
        """
        # Query threat intel table
        threat_intel = self._get_incident_threat_intel(incident.incident_id)
        
        if not threat_intel:
            return 50  # Default to neutral
        
        # Use IP reputation as base score
        threat_score = threat_intel.ip_reputation or 50
        
        # Boost if threat actor is attributed
        if threat_intel.threat_actor:
            threat_score = min(threat_score * 1.5, 100)
        
        return int(threat_score)
    
    def _get_incident_threat_intel(self, incident_id: str) -> Optional[Any]:
        """Get threat intelligence data for incident"""
        try:
            with self.get_session() as session:
                threat_intel = session.query(IncidentThreatIntel).filter(
                    IncidentThreatIntel.incident_id == incident_id
                ).first()
                return threat_intel
        except Exception as e:
            self.logger.warning(f"Could not get threat intel for incident {incident_id}: {str(e)}")
            return None
    
    def _get_attack_pattern_score(self, attack_type: str) -> int:
        """
        Get attack pattern score based on attack type
        
        Scoring:
        - malware_detection: 100
        - privilege_escalation: 90
        - vulnerability_exploit: 85
        - ssh_brute_force: 70
        - windows_auth_failure: 65
        - web_attack: 60
        - file_integrity: 55
        - default: 50
        """
        pattern_scores = {
            'malware_detection': 100,
            'privilege_escalation': 90,
            'vulnerability_exploit': 85,
            'ssh_brute_force': 70,
            'windows_auth_failure': 65,
            'web_attack': 60,
            'file_integrity': 55
        }
        
        return pattern_scores.get(attack_type, 50)
    
    def _classify_risk_score(self, risk_score: int) -> str:
        """
        Classify risk score into categories
        
        Critical: 80-100
        High: 60-79
        Medium: 40-59
        Low: 0-39
        """
        if risk_score >= 80:
            return 'Critical'
        elif risk_score >= 60:
            return 'High'
        elif risk_score >= 40:
            return 'Medium'
        else:
            return 'Low'
    
    
    def update_incident_with_new_alerts(
        self,
        incident_id: str,
        new_alert_ids: List[str],
        enriched_alerts: List[Dict[str, Any]]
    ) -> Optional[IncidentData]:
        """
        Update existing incident with new alerts and recalculate scores
        
        Args:
            incident_id: Unique incident identifier
            new_alert_ids: List of new alert IDs to add
            enriched_alerts: List of ALL enriched alerts (existing + new) for recalculation
            
        Returns:
            Updated IncidentData object or None if not found
        """
        with self.get_session() as session:
            incident = session.query(Incident).filter(
                Incident.incident_id == incident_id
            ).first()
            
            if not incident:
                return None
            
            # Store old values for timeline
            old_risk_score = incident.risk_score
            old_severity = incident.severity
            old_priority = incident.priority
            old_confidence = incident.confidence_score
            
            # Link new alerts to incident
            for alert_id in new_alert_ids:
                # Check if already linked
                existing_link = session.query(IncidentAlert).filter(
                    and_(
                        IncidentAlert.incident_id == incident_id,
                        IncidentAlert.alert_id == alert_id
                    )
                ).first()
                
                if not existing_link:
                    incident_alert = IncidentAlert(
                        incident_id=incident_id,
                        alert_id=alert_id
                    )
                    session.add(incident_alert)
            
            # Update alert count and timestamp
            incident.alert_count += len(new_alert_ids)
            incident.last_alert_at = datetime.utcnow()
            incident.updated_at = datetime.utcnow()
            
            # Recalculate risk score with all alerts
            risk_data = self.calculate_unified_risk_score(session, incident, enriched_alerts)
            incident.risk_score = risk_data['risk_score']
            
            # Recalculate severity based on new risk score
            incident.severity = self._calculate_severity_from_risk(incident.risk_score, len(enriched_alerts))
            
            # Recalculate priority based on severity and asset criticality
            incident.priority = self._calculate_priority(incident.severity, risk_data['breakdown']['asset_criticality']['value'])
            
            # Recalculate confidence score
            incident.confidence_score = self._recalculate_confidence(enriched_alerts)
            
            # Add timeline entry for update
            changes = []
            if incident.risk_score != old_risk_score:
                changes.append(f"risk_score: {old_risk_score} → {incident.risk_score}")
            if incident.severity != old_severity:
                changes.append(f"severity: {old_severity} → {incident.severity}")
            if incident.priority != old_priority:
                changes.append(f"priority: {old_priority} → {incident.priority}")
            if incident.confidence_score != old_confidence:
                changes.append(f"confidence: {old_confidence} → {incident.confidence_score}")
            
            self._add_timeline_entry_internal(
                session,
                incident_id,
                event_type='alerts_added',
                description=f'Added {len(new_alert_ids)} new alerts to incident',
                actor='system',
                details={
                    'new_alert_count': len(new_alert_ids),
                    'total_alert_count': incident.alert_count,
                    'changes': changes,
                    'risk_breakdown': risk_data['breakdown']
                }
            )
            
            session.commit()
            
            self.logger.info(
                f"Updated incident {incident_id} with {len(new_alert_ids)} new alerts, "
                f"risk_score={incident.risk_score}, severity={incident.severity}"
            )
            
            return self._incident_to_dataclass(incident)
    
    def _calculate_severity_from_risk(self, risk_score: int, alert_count: int) -> str:
        """
        Calculate severity based on risk score and alert count
        
        Base severity from risk score:
        - 80+: Critical
        - 60-79: High
        - 40-59: Medium
        - <40: Low
        
        Increase by one level if alert_count > 100
        """
        # Base severity from risk score
        if risk_score >= 80:
            severity = 'Critical'
        elif risk_score >= 60:
            severity = 'High'
        elif risk_score >= 40:
            severity = 'Medium'
        else:
            severity = 'Low'
        
        # Escalate if high alert volume
        if alert_count > 100:
            severity_levels = ['Low', 'Medium', 'High', 'Critical']
            current_index = severity_levels.index(severity)
            if current_index < len(severity_levels) - 1:
                severity = severity_levels[current_index + 1]
        
        return severity
    
    def _calculate_priority(self, severity: str, asset_criticality: int) -> str:
        """
        Calculate priority based on severity and asset criticality
        
        Matrix:
        - Critical severity + Critical asset (75+): Critical priority
        - Critical severity + Low asset (<50): High priority
        - Medium severity + Critical asset (75+): High priority
        - Low severity + Low asset (<50): Low priority
        """
        severity_scores = {'Critical': 4, 'High': 3, 'Medium': 2, 'Low': 1}
        severity_score = severity_scores.get(severity, 2)
        
        # Normalize asset criticality to 1-4 scale
        if asset_criticality >= 75:
            asset_score = 4  # Critical
        elif asset_criticality >= 50:
            asset_score = 3  # High
        elif asset_criticality >= 25:
            asset_score = 2  # Medium
        else:
            asset_score = 1  # Low
        
        # Calculate combined priority score
        combined_score = (severity_score + asset_score) / 2
        
        if combined_score >= 3.5:
            return 'Critical'
        elif combined_score >= 2.5:
            return 'High'
        elif combined_score >= 1.5:
            return 'Medium'
        else:
            return 'Low'
    
    def _recalculate_confidence(self, alerts: List[Dict[str, Any]]) -> int:
        """
        Recalculate confidence score based on alert correlation
        
        Base score: 50
        + 10 points: Same source IP across all alerts
        + 10 points: Same target host across all alerts
        + 15 points: Same user across all alerts
        + 10 points: Alerts within tight time window
        + 15 points: Same MITRE technique across alerts
        
        Cap at 100
        """
        if not alerts:
            return 50
        
        score = 50
        
        # Check source IP consistency
        source_ips = set()
        for alert in alerts:
            src_ip = alert.get('source_ip') or alert.get('data', {}).get('srcip')
            if src_ip:
                source_ips.add(src_ip)
        
        if len(source_ips) == 1:
            score += 10
        
        # Check target host consistency
        target_hosts = set()
        for alert in alerts:
            agent = alert.get('agent', {})
            host = agent.get('name') or agent.get('hostname')
            if host:
                target_hosts.add(host)
        
        if len(target_hosts) == 1:
            score += 10
        
        # Check user consistency
        users = set()
        for alert in alerts:
            user = alert.get('user') or alert.get('data', {}).get('dstuser')
            if user:
                users.add(user)
        
        if len(users) == 1:
            score += 15
        
        # Check MITRE technique consistency
        mitre_techniques = set()
        for alert in alerts:
            techniques = alert.get('mitre_techniques', [])
            if techniques:
                mitre_techniques.update(techniques)
        
        if len(mitre_techniques) == 1:
            score += 15
        
        # Check temporal clustering (alerts within 10% of time window)
        timestamps = []
        for alert in alerts:
            ts = alert.get('timestamp')
            if ts:
                if isinstance(ts, str):
                    ts = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                timestamps.append(ts)
        
        if len(timestamps) > 1:
            timestamps.sort()
            time_span = (timestamps[-1] - timestamps[0]).total_seconds()
            # If all alerts within 10 minutes, add points
            if time_span < 600:  # 10 minutes
                score += 10
        
        return min(score, 100)
    
    # ========================================================================
    # Helper Methods
    # ========================================================================
    
    def add_timeline_entry(
        self,
        incident_id: str,
        event_type: str,
        description: str,
        actor: Optional[str] = None,
        details: Optional[Dict] = None
    ) -> TimelineEntryData:
        """
        Add timeline entry to incident
        
        Args:
            incident_id: Unique incident identifier
            event_type: Type of event (state_change, assignment, note, etc.)
            description: Human-readable description
            actor: User or system that triggered event
            details: Additional structured data
            
        Returns:
            TimelineEntryData object
        """
        with self.get_session() as session:
            return self._add_timeline_entry_internal(
                session, incident_id, event_type, description, actor, details
            )
    
    def _add_timeline_entry_internal(
        self,
        session: Session,
        incident_id: str,
        event_type: str,
        description: str,
        actor: Optional[str] = None,
        details: Optional[Dict] = None
    ) -> TimelineEntryData:
        """Internal method to add timeline entry within existing session"""
        timeline_entry = IncidentTimeline(
            incident_id=incident_id,
            event_type=event_type,
            description=description,
            actor=actor,
            details=details
        )
        
        session.add(timeline_entry)
        session.flush()
        
        return TimelineEntryData(
            timeline_id=timeline_entry.timeline_id,
            incident_id=timeline_entry.incident_id,
            event_type=timeline_entry.event_type,
            description=timeline_entry.description,
            details=timeline_entry.details,
            actor=timeline_entry.actor,
            timestamp=timeline_entry.timestamp
        )
    
    def add_note(self, incident_id: str, analyst: str, note: str) -> IncidentNoteData:
        """
        Add analyst note to incident
        
        Args:
            incident_id: Unique incident identifier
            analyst: Analyst username
            note: Note content
            
        Returns:
            IncidentNoteData object
        """
        with self.get_session() as session:
            # Create note
            incident_note = IncidentNote(
                incident_id=incident_id,
                analyst=analyst,
                note=note
            )
            
            session.add(incident_note)
            session.flush()
            
            # Add timeline entry
            self._add_timeline_entry_internal(
                session,
                incident_id,
                event_type='note_added',
                description=f'Note added by {analyst}',
                actor=analyst,
                details={'note_preview': note[:100]}
            )
            
            session.commit()
            
            self.logger.info(f"Added note to incident {incident_id} by {analyst}")
            
            return IncidentNoteData(
                note_id=incident_note.note_id,
                incident_id=incident_note.incident_id,
                analyst=incident_note.analyst,
                note=incident_note.note,
                timestamp=incident_note.timestamp
            )
    
    def add_tag(self, incident_id: str, tag: str, created_by: Optional[str] = None) -> bool:
        """
        Add tag to incident
        
        Args:
            incident_id: Unique incident identifier
            tag: Tag name
            created_by: User who created the tag
            
        Returns:
            True if successful
        """
        with self.get_session() as session:
            # Check if tag already exists
            existing_tag = session.query(IncidentTag).filter(
                and_(
                    IncidentTag.incident_id == incident_id,
                    IncidentTag.tag == tag
                )
            ).first()
            
            if existing_tag:
                self.logger.info(f"Tag '{tag}' already exists on incident {incident_id}")
                return True
            
            # Create tag
            incident_tag = IncidentTag(
                incident_id=incident_id,
                tag=tag,
                created_by=created_by
            )
            
            session.add(incident_tag)
            
            # Add timeline entry
            self._add_timeline_entry_internal(
                session,
                incident_id,
                event_type='tag_added',
                description=f'Tag added: {tag}',
                actor=created_by
            )
            
            session.commit()
            
            self.logger.info(f"Added tag '{tag}' to incident {incident_id}")
            
            return True
    
    def link_alert(self, incident_id: str, alert_id: str) -> bool:
        """
        Link alert to incident
        
        Args:
            incident_id: Unique incident identifier
            alert_id: Alert identifier
            
        Returns:
            True if successful
        """
        with self.get_session() as session:
            # Check if link already exists
            existing_link = session.query(IncidentAlert).filter(
                and_(
                    IncidentAlert.incident_id == incident_id,
                    IncidentAlert.alert_id == alert_id
                )
            ).first()
            
            if existing_link:
                self.logger.info(f"Alert {alert_id} already linked to incident {incident_id}")
                return True
            
            # Create link
            incident_alert = IncidentAlert(
                incident_id=incident_id,
                alert_id=alert_id
            )
            
            session.add(incident_alert)
            
            # Update incident alert count
            incident = session.query(Incident).filter(
                Incident.incident_id == incident_id
            ).first()
            
            if incident:
                incident.alert_count += 1
                incident.last_alert_at = datetime.utcnow()
                incident.updated_at = datetime.utcnow()
            
            # Add timeline entry
            self._add_timeline_entry_internal(
                session,
                incident_id,
                event_type='alert_linked',
                description=f'Alert {alert_id} linked to incident',
                actor='system'
            )
            
            session.commit()
            
            self.logger.info(f"Linked alert {alert_id} to incident {incident_id}")
            
            return True
    # ========================================================================
    # Risk Score Calculation (Task 2.4)
    # ========================================================================

    def calculate_unified_risk_score(
        self,
        session: Session,
        incident: Incident,
        alerts: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Calculate unified risk score (0-100) with breakdown

        Formula: 40% alert_risk + 25% asset_criticality + 20% threat_intel + 15% attack_pattern

        Args:
            session: Database session
            incident: Incident object
            alerts: List of enriched alert dictionaries

        Returns:
            Dictionary with risk_score and breakdown
        """
        # Component 1: Alert Risk (40%)
        alert_risks = []
        for alert in alerts:
            risk = alert.get('risk_score', 50)
            alert_risks.append(risk)

        avg_alert_risk = sum(alert_risks) / len(alert_risks) if alert_risks else 50
        alert_component = avg_alert_risk * 0.40

        # Component 2: Asset Criticality (25%)
        target_hosts = self._extract_target_hosts(alerts)
        asset_criticality_score = self._get_asset_criticality_score(target_hosts)
        asset_component = asset_criticality_score * 0.25

        # Component 3: Threat Intelligence (20%)
        threat_intel_score = self._get_threat_intel_score(incident)
        threat_component = threat_intel_score * 0.20

        # Component 4: Attack Pattern (15%)
        pattern_score = self._get_attack_pattern_score(incident.attack_type)
        pattern_component = pattern_score * 0.15

        # Calculate final score
        risk_score = int(alert_component + asset_component + threat_component + pattern_component)

        # Auto-escalate if risk exceeds threshold
        if risk_score >= 85:
            incident.priority = 'Critical'
            self.logger.info(f"Auto-escalated incident {incident.incident_id} to Critical priority (risk_score={risk_score})")

        # Build breakdown for transparency
        breakdown = {
            'alert_risk': {
                'value': int(avg_alert_risk),
                'contribution': round(alert_component, 2),
                'weight': '40%'
            },
            'asset_criticality': {
                'value': int(asset_criticality_score),
                'contribution': round(asset_component, 2),
                'weight': '25%'
            },
            'threat_intel': {
                'value': int(threat_intel_score),
                'contribution': round(threat_component, 2),
                'weight': '20%'
            },
            'attack_pattern': {
                'value': int(pattern_score),
                'contribution': round(pattern_component, 2),
                'weight': '15%'
            }
        }

        return {
            'risk_score': risk_score,
            'breakdown': breakdown,
            'classification': self._classify_risk_score(risk_score)
        }

    def _extract_target_hosts(self, alerts: List[Dict[str, Any]]) -> List[str]:
        """Extract unique target hosts from alerts"""
        hosts = set()
        for alert in alerts:
            agent = alert.get('agent', {})
            host = agent.get('name') or agent.get('hostname')
            if host:
                hosts.add(host)
        return list(hosts)

    def _get_asset_criticality_score(self, target_hosts: List[str]) -> int:
        """
        Get asset criticality score from Asset Service

        Mapping: Critical=100, High=75, Medium=50, Low=25
        Default: Medium=50 when unavailable
        """
        if not target_hosts:
            return 50  # Default to medium

        try:
            from backend.services.asset_service import AssetService
            asset_service = AssetService()

            criticality_scores = []
            criticality_map = {
                'critical': 100,
                'high': 75,
                'medium': 50,
                'low': 25
            }

            for host in target_hosts:
                # Try to get asset details
                try:
                    # Get agent inventory to find criticality
                    inventory = asset_service.get_asset_inventory()
                    agents = inventory.get('agents', [])

                    # Find matching agent
                    matching_agent = None
                    for agent in agents:
                        if agent.get('name') == host:
                            matching_agent = agent
                            break

                    if matching_agent:
                        # Get criticality from agent data
                        criticality = matching_agent.get('criticality', 'medium')
                        score = criticality_map.get(criticality.lower(), 50)
                        criticality_scores.append(score)
                    else:
                        # Default to medium if not found
                        criticality_scores.append(50)
                except Exception as e:
                    self.logger.warning(f"Could not get criticality for host {host}: {str(e)}")
                    criticality_scores.append(50)

            # Return average criticality score
            return int(sum(criticality_scores) / len(criticality_scores)) if criticality_scores else 50

        except Exception as e:
            self.logger.warning(f"Asset Service unavailable, using default criticality: {str(e)}")
            return 50  # Default to medium when service unavailable

    def _get_threat_intel_score(self, incident: Incident) -> int:
        """
        Get threat intelligence score

        Uses ip_reputation and threat_actor fields when available
        Default: 50 when unavailable (Phase 6 integration)
        """
        # Query threat intel table
        threat_intel = self._get_incident_threat_intel(incident.incident_id)

        if not threat_intel:
            return 50  # Default to neutral

        # Use IP reputation as base score
        threat_score = threat_intel.ip_reputation or 50

        # Boost if threat actor is attributed
        if threat_intel.threat_actor:
            threat_score = min(threat_score * 1.5, 100)

        return int(threat_score)

    def _get_incident_threat_intel(self, incident_id: str) -> Optional[Any]:
        """Get threat intelligence data for incident"""
        try:
            with self.get_session() as session:
                threat_intel = session.query(IncidentThreatIntel).filter(
                    IncidentThreatIntel.incident_id == incident_id
                ).first()
                return threat_intel
        except Exception as e:
            self.logger.warning(f"Could not get threat intel for incident {incident_id}: {str(e)}")
            return None

    def _get_attack_pattern_score(self, attack_type: str) -> int:
        """
        Get attack pattern score based on attack type

        Scoring:
        - malware_detection: 100
        - privilege_escalation: 90
        - vulnerability_exploit: 85
        - ssh_brute_force: 70
        - windows_auth_failure: 65
        - web_attack: 60
        - file_integrity: 55
        - default: 50
        """
        pattern_scores = {
            'malware_detection': 100,
            'privilege_escalation': 90,
            'vulnerability_exploit': 85,
            'ssh_brute_force': 70,
            'windows_auth_failure': 65,
            'web_attack': 60,
            'file_integrity': 55
        }

        return pattern_scores.get(attack_type, 50)

    def _classify_risk_score(self, risk_score: int) -> str:
        """
        Classify risk score into categories

        Critical: 80-100
        High: 60-79
        Medium: 40-59
        Low: 0-39
        """
        if risk_score >= 80:
            return 'Critical'
        elif risk_score >= 60:
            return 'High'
        elif risk_score >= 40:
            return 'Medium'
        else:
            return 'Low'

    # ========================================================================
    # Incident Creation and Update Logic (Task 2.5)
    # ========================================================================

    def create_incident_from_correlation(
        self,
        incident_data: Dict[str, Any],
        alert_ids: List[str],
        enriched_alerts: List[Dict[str, Any]],
        enable_deduplication: bool = True
    ) -> IncidentData:
        """
        Create new incident from correlated alerts with risk scoring
        
        Implements deduplication and campaign tracking using attack fingerprints.
        If an existing incident with the same fingerprint is found within 24 hours,
        updates that incident instead of creating a new one.

        Args:
            incident_data: Dictionary containing incident fields
            alert_ids: List of alert IDs to link to this incident
            enriched_alerts: List of enriched alert dictionaries for risk calculation
            enable_deduplication: Whether to check for existing incidents (default: True)

        Returns:
            IncidentData object with created or updated incident
            
        Requirements: 8.9-8.13, 24.1-24.2
        """
        fingerprint = incident_data.get('attack_fingerprint')
        
        # Step 1: Check for existing incident (deduplication)
        if enable_deduplication and fingerprint:
            existing_incident = self.find_incident_by_fingerprint(
                fingerprint,
                time_window_hours=24,
                exclude_statuses=['Closed']
            )
            
            if existing_incident:
                self.logger.info(
                    f"Deduplication: Found existing incident {existing_incident.incident_id}, "
                    f"updating with {len(alert_ids)} new alerts"
                )
                # Update existing incident with new alerts
                return self.update_incident_with_new_alerts(
                    existing_incident.incident_id,
                    alert_ids,
                    enriched_alerts
                )
        
        # Step 2: Create new incident
        with self.get_session() as session:
            # Generate unique incident ID
            incident_id = self.generate_incident_id(session)

            # Create incident record
            incident = Incident(
                incident_id=incident_id,
                title=incident_data['title'],
                description=incident_data.get('description', ''),
                attack_type=incident_data['attack_type'],
                attack_fingerprint=incident_data['attack_fingerprint'],
                severity=incident_data['severity'],
                priority=incident_data['priority'],
                confidence_score=incident_data['confidence_score'],
                risk_score=0,  # Will be calculated below
                status='New',
                assigned_to=incident_data.get('assigned_to'),
                mitre_techniques=incident_data.get('mitre_techniques', []),
                mitre_tactics=incident_data.get('mitre_tactics', []),
                first_alert_at=incident_data['first_alert_at'],
                last_alert_at=incident_data['last_alert_at'],
                alert_count=len(alert_ids)
            )

            session.add(incident)
            session.flush()  # Get incident_id for relationships

            # Calculate unified risk score
            risk_data = self.calculate_unified_risk_score(session, incident, enriched_alerts)
            incident.risk_score = risk_data['risk_score']

            # Link alerts to incident
            for alert_id in alert_ids:
                incident_alert = IncidentAlert(
                    incident_id=incident_id,
                    alert_id=alert_id
                )
                session.add(incident_alert)

            # Create initial timeline entry
            self._add_timeline_entry_internal(
                session,
                incident_id,
                event_type='incident_created',
                description=f'Incident created: {incident.title}',
                actor='system',
                details={
                    'alert_count': len(alert_ids),
                    'attack_type': incident.attack_type,
                    'severity': incident.severity,
                    'risk_score': incident.risk_score,
                    'risk_breakdown': risk_data['breakdown']
                }
            )

            session.commit()

            self.logger.info(
                f"Created incident {incident_id} with {len(alert_ids)} alerts, "
                f"risk_score={incident.risk_score}, fingerprint={fingerprint[:16] if fingerprint else 'none'}..."
            )
        
        # Step 3: Link to campaign (30-day correlation memory)
        if fingerprint:
            links_created = self.link_campaign_incidents(fingerprint, incident_id)
            if links_created > 0:
                self.logger.info(
                    f"Campaign tracking: Linked incident {incident_id} to {links_created} related incidents"
                )
                
                # Calculate campaign metrics
                campaign_metrics = self.calculate_campaign_metrics(fingerprint, time_window_days=30)
                
                # Add detailed timeline entry with campaign metrics
                with self.get_session() as session:
                    self._add_timeline_entry_internal(
                        session,
                        incident_id,
                        event_type='campaign_metrics',
                        description=(
                            f'Campaign analysis: {campaign_metrics["total_incidents"]} incidents over '
                            f'{campaign_metrics["duration_hours"]:.1f} hours '
                            f'(Persistence: {campaign_metrics["persistence"]})'
                        ),
                        actor='system',
                        details={
                            'campaign_metrics': campaign_metrics,
                            'related_incident_count': links_created
                        }
                    )
                    session.commit()
                
                self.logger.info(
                    f"Campaign metrics: {campaign_metrics['total_incidents']} incidents, "
                    f"duration={campaign_metrics['duration_hours']:.1f}h, "
                    f"persistence={campaign_metrics['persistence']}"
                )

        return self._incident_to_dataclass(incident)

    def update_incident_with_new_alerts(
        self,
        incident_id: str,
        new_alert_ids: List[str],
        enriched_alerts: List[Dict[str, Any]]
    ) -> Optional[IncidentData]:
        """
        Update existing incident with new alerts and recalculate scores

        Args:
            incident_id: Unique incident identifier
            new_alert_ids: List of new alert IDs to add
            enriched_alerts: List of ALL enriched alerts (existing + new) for recalculation

        Returns:
            Updated IncidentData object or None if not found
        """
        with self.get_session() as session:
            incident = session.query(Incident).filter(
                Incident.incident_id == incident_id
            ).first()

            if not incident:
                return None

            # Store old values for timeline
            old_risk_score = incident.risk_score
            old_severity = incident.severity
            old_priority = incident.priority
            old_confidence = incident.confidence_score

            # Link new alerts to incident
            for alert_id in new_alert_ids:
                # Check if already linked
                existing_link = session.query(IncidentAlert).filter(
                    and_(
                        IncidentAlert.incident_id == incident_id,
                        IncidentAlert.alert_id == alert_id
                    )
                ).first()

                if not existing_link:
                    incident_alert = IncidentAlert(
                        incident_id=incident_id,
                        alert_id=alert_id
                    )
                    session.add(incident_alert)

            # Update alert count and timestamp
            incident.alert_count += len(new_alert_ids)
            incident.last_alert_at = datetime.utcnow()
            incident.updated_at = datetime.utcnow()

            # Recalculate risk score with all alerts
            risk_data = self.calculate_unified_risk_score(session, incident, enriched_alerts)
            incident.risk_score = risk_data['risk_score']

            # Recalculate severity based on new risk score
            incident.severity = self._calculate_severity_from_risk(incident.risk_score, len(enriched_alerts))

            # Recalculate priority based on severity and asset criticality
            incident.priority = self._calculate_priority(incident.severity, risk_data['breakdown']['asset_criticality']['value'])

            # Recalculate confidence score
            incident.confidence_score = self._recalculate_confidence(enriched_alerts)

            # Add timeline entry for update
            changes = []
            if incident.risk_score != old_risk_score:
                changes.append(f"risk_score: {old_risk_score} → {incident.risk_score}")
            if incident.severity != old_severity:
                changes.append(f"severity: {old_severity} → {incident.severity}")
            if incident.priority != old_priority:
                changes.append(f"priority: {old_priority} → {incident.priority}")
            if incident.confidence_score != old_confidence:
                changes.append(f"confidence: {old_confidence} → {incident.confidence_score}")

            self._add_timeline_entry_internal(
                session,
                incident_id,
                event_type='alerts_added',
                description=f'Added {len(new_alert_ids)} new alerts to incident',
                actor='system',
                details={
                    'new_alert_count': len(new_alert_ids),
                    'total_alert_count': incident.alert_count,
                    'changes': changes,
                    'risk_breakdown': risk_data['breakdown']
                }
            )

            session.commit()

            self.logger.info(
                f"Updated incident {incident_id} with {len(new_alert_ids)} new alerts, "
                f"risk_score={incident.risk_score}, severity={incident.severity}"
            )
            
            # Recalculate campaign metrics if incident has fingerprint
            fingerprint = incident.attack_fingerprint
            if fingerprint:
                campaign_metrics = self.calculate_campaign_metrics(fingerprint, time_window_days=30)
                
                # Add timeline entry with updated campaign metrics
                with self.get_session() as metrics_session:
                    self._add_timeline_entry_internal(
                        metrics_session,
                        incident_id,
                        event_type='campaign_metrics_updated',
                        description=(
                            f'Campaign updated: {campaign_metrics["total_incidents"]} incidents, '
                            f'{campaign_metrics["duration_hours"]:.1f}h duration '
                            f'(Persistence: {campaign_metrics["persistence"]})'
                        ),
                        actor='system',
                        details={'campaign_metrics': campaign_metrics}
                    )
                    metrics_session.commit()
                
                self.logger.info(
                    f"Campaign metrics updated for incident {incident_id}: "
                    f"{campaign_metrics['total_incidents']} incidents, "
                    f"persistence={campaign_metrics['persistence']}"
                )

            return self._incident_to_dataclass(incident)

    def _calculate_severity_from_risk(self, risk_score: int, alert_count: int) -> str:
        """
        Calculate severity based on risk score and alert count

        Base severity from risk score:
        - 80+: Critical
        - 60-79: High
        - 40-59: Medium
        - <40: Low

        Increase by one level if alert_count > 100
        """
        # Base severity from risk score
        if risk_score >= 80:
            severity = 'Critical'
        elif risk_score >= 60:
            severity = 'High'
        elif risk_score >= 40:
            severity = 'Medium'
        else:
            severity = 'Low'

        # Escalate if high alert volume
        if alert_count > 100:
            severity_levels = ['Low', 'Medium', 'High', 'Critical']
            current_index = severity_levels.index(severity)
            if current_index < len(severity_levels) - 1:
                severity = severity_levels[current_index + 1]

        return severity

    def _calculate_priority(self, severity: str, asset_criticality: int) -> str:
        """
        Calculate priority based on severity and asset criticality

        Matrix:
        - Critical severity + Critical asset (75+): Critical priority
        - Critical severity + Low asset (<50): High priority
        - Medium severity + Critical asset (75+): High priority
        - Low severity + Low asset (<50): Low priority
        """
        severity_scores = {'Critical': 4, 'High': 3, 'Medium': 2, 'Low': 1}
        severity_score = severity_scores.get(severity, 2)

        # Normalize asset criticality to 1-4 scale
        if asset_criticality >= 75:
            asset_score = 4  # Critical
        elif asset_criticality >= 50:
            asset_score = 3  # High
        elif asset_criticality >= 25:
            asset_score = 2  # Medium
        else:
            asset_score = 1  # Low

        # Calculate combined priority score
        combined_score = (severity_score + asset_score) / 2

        if combined_score >= 3.5:
            return 'Critical'
        elif combined_score >= 2.5:
            return 'High'
        elif combined_score >= 1.5:
            return 'Medium'
        else:
            return 'Low'

    def _recalculate_confidence(self, alerts: List[Dict[str, Any]]) -> int:
        """
        Recalculate confidence score based on alert correlation

        Base score: 50
        + 10 points: Same source IP across all alerts
        + 10 points: Same target host across all alerts
        + 15 points: Same user across all alerts
        + 10 points: Alerts within tight time window
        + 15 points: Same MITRE technique across alerts

        Cap at 100
        """
        if not alerts:
            return 50

        score = 50

        # Check source IP consistency
        source_ips = set()
        for alert in alerts:
            src_ip = alert.get('source_ip') or alert.get('data', {}).get('srcip')
            if src_ip:
                source_ips.add(src_ip)

        if len(source_ips) == 1:
            score += 10

        # Check target host consistency
        target_hosts = set()
        for alert in alerts:
            agent = alert.get('agent', {})
            host = agent.get('name') or agent.get('hostname')
            if host:
                target_hosts.add(host)

        if len(target_hosts) == 1:
            score += 10

        # Check user consistency
        users = set()
        for alert in alerts:
            user = alert.get('user') or alert.get('data', {}).get('dstuser')
            if user:
                users.add(user)

        if len(users) == 1:
            score += 15

        # Check MITRE technique consistency
        mitre_techniques = set()
        for alert in alerts:
            techniques = alert.get('mitre_techniques', [])
            if techniques:
                mitre_techniques.update(techniques)

        if len(mitre_techniques) == 1:
            score += 15

        # Check temporal clustering (alerts within 10% of time window)
        timestamps = []
        for alert in alerts:
            ts = alert.get('timestamp')
            if ts:
                if isinstance(ts, str):
                    ts = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                timestamps.append(ts)

        if len(timestamps) > 1:
            timestamps.sort()
            time_span = (timestamps[-1] - timestamps[0]).total_seconds()
            # If all alerts within 10% of expected time window, add points
            if time_span < 600:  # 10 minutes
                score += 10

        return min(score, 100)
    
    def get_incident_alerts(self, incident_id: str) -> List[str]:
        """
        Get all alert IDs linked to incident
        
        Args:
            incident_id: Unique incident identifier
            
        Returns:
            List of alert IDs
        """
        with self.get_session() as session:
            incident_alerts = session.query(IncidentAlert).filter(
                IncidentAlert.incident_id == incident_id
            ).all()
            
            return [ia.alert_id for ia in incident_alerts]
    
    # ========================================================================
    # Utility Methods
    # ========================================================================
    
    def _incident_to_dataclass(self, incident: Incident) -> IncidentData:
        """Convert SQLAlchemy Incident model to IncidentData dataclass"""
        return IncidentData(
            incident_id=incident.incident_id,
            title=incident.title,
            description=incident.description,
            attack_type=incident.attack_type,
            attack_fingerprint=incident.attack_fingerprint,
            severity=incident.severity,
            priority=incident.priority,
            confidence_score=incident.confidence_score,
            risk_score=incident.risk_score,
            status=incident.status,
            assigned_to=incident.assigned_to,
            mitre_techniques=incident.mitre_techniques or [],
            mitre_tactics=incident.mitre_tactics or [],
            created_at=incident.created_at,
            updated_at=incident.updated_at,
            first_alert_at=incident.first_alert_at,
            last_alert_at=incident.last_alert_at,
            closed_at=incident.closed_at,
            escalation_count=incident.escalation_count,
            last_escalated_at=incident.last_escalated_at,
            alert_count=incident.alert_count
        )
    
    # ========================================================================
    # Attack Fingerprint and Campaign Tracking
    # ========================================================================
    
    def find_incident_by_fingerprint(
        self,
        fingerprint: str,
        time_window_hours: int = 24,
        exclude_statuses: Optional[List[str]] = None
    ) -> Optional[IncidentData]:
        """
        Find existing incident by attack fingerprint within time window
        
        Used for deduplication - checks if an incident with the same fingerprint
        already exists within the specified time window.
        
        Args:
            fingerprint: SHA256 attack fingerprint
            time_window_hours: Time window to search (default: 24 hours)
            exclude_statuses: List of statuses to exclude (e.g., ['Closed'])
            
        Returns:
            IncidentData if found, None otherwise
            
        Requirements: 8.9-8.11
        """
        if exclude_statuses is None:
            exclude_statuses = ['Closed']
        
        with self.get_session() as session:
            cutoff_time = datetime.utcnow() - timedelta(hours=time_window_hours)
            
            query = session.query(Incident).filter(
                Incident.attack_fingerprint == fingerprint,
                Incident.created_at >= cutoff_time
            )
            
            if exclude_statuses:
                query = query.filter(~Incident.status.in_(exclude_statuses))
            
            incident = query.order_by(desc(Incident.created_at)).first()
            
            if incident:
                self.logger.info(
                    f"Found existing incident {incident.incident_id} with fingerprint "
                    f"{fingerprint[:16]}... within {time_window_hours}h window"
                )
                return self._incident_to_dataclass(incident)
            
            return None
    
    def get_campaign_incidents(
        self,
        fingerprint: str,
        time_window_days: int = 30
    ) -> List[IncidentData]:
        """
        Get all incidents in a campaign by attack fingerprint
        
        Used for campaign tracking - finds all related incidents with the same
        fingerprint across an extended time period (default: 30 days).
        
        Args:
            fingerprint: SHA256 attack fingerprint
            time_window_days: Time window to search (default: 30 days)
            
        Returns:
            List of IncidentData objects sorted chronologically
            
        Requirements: 8.13, 24.1-24.2
        """
        with self.get_session() as session:
            cutoff_time = datetime.utcnow() - timedelta(days=time_window_days)
            
            incidents = session.query(Incident).filter(
                Incident.attack_fingerprint == fingerprint,
                Incident.created_at >= cutoff_time
            ).order_by(Incident.created_at).all()
            
            self.logger.info(
                f"Found {len(incidents)} incidents in campaign with fingerprint "
                f"{fingerprint[:16]}... within {time_window_days} days"
            )
            
            return [self._incident_to_dataclass(inc) for inc in incidents]
    
    def link_campaign_incidents(
        self,
        fingerprint: str,
        incident_id: str
    ) -> int:
        """
        Link incident to campaign by creating campaign link records
        
        Creates entries in incident_campaign_links table to track relationships
        between incidents in the same attack campaign.
        
        Args:
            fingerprint: SHA256 attack fingerprint
            incident_id: Incident ID to link
            
        Returns:
            Number of campaign links created
            
        Requirements: 8.13, 24.1
        """
        with self.get_session() as session:
            # Find related incidents (excluding the current one)
            related_incidents = session.query(Incident).filter(
                Incident.attack_fingerprint == fingerprint,
                Incident.incident_id != incident_id,
                Incident.created_at >= datetime.utcnow() - timedelta(days=30)
            ).all()
            
            if not related_incidents:
                return 0
            
            # Create campaign links
            links_created = 0
            for related in related_incidents:
                # Check if link already exists
                existing_link = session.query(IncidentCampaignLink).filter(
                    IncidentCampaignLink.attack_fingerprint == fingerprint,
                    IncidentCampaignLink.incident_id == incident_id
                ).first()
                
                if not existing_link:
                    link = IncidentCampaignLink(
                        attack_fingerprint=fingerprint,
                        incident_id=incident_id,
                        linked_at=datetime.utcnow()
                    )
                    session.add(link)
                    links_created += 1
            
            session.commit()
            
            if links_created > 0:
                self.logger.info(
                    f"Created {links_created} campaign links for incident {incident_id}"
                )
                
                # Add timeline entry
                self._add_timeline_entry_internal(
                    session,
                    incident_id,
                    event_type='campaign_linked',
                    description=f'Part of campaign with {len(related_incidents)} related incidents',
                    actor='system',
                    details={
                        'fingerprint': fingerprint,
                        'related_incident_count': len(related_incidents),
                        'related_incident_ids': [inc.incident_id for inc in related_incidents]
                    }
                )
                session.commit()
            
            return links_created
    
    def _extract_source_ips(self, alerts: List[Dict[str, Any]]) -> List[str]:
        """
        Extract unique source IPs from alerts
        
        Args:
            alerts: List of enriched alert dictionaries
            
        Returns:
            List of unique source IP addresses
        """
        ips = set()
        for alert in alerts:
            # Try multiple possible locations for source IP
            src_ip = alert.get('source_ip') or alert.get('data', {}).get('srcip')
            if src_ip:
                ips.add(src_ip)
        return list(ips)
    
    def calculate_campaign_metrics(
        self,
        fingerprint: str,
        time_window_days: int = 30
    ) -> Dict[str, Any]:
        """
        Calculate metrics for an attack campaign
        
        Provides statistics about a campaign including duration, frequency,
        persistence level, and affected assets.
        
        Args:
            fingerprint: SHA256 attack fingerprint
            time_window_days: Time window to analyze (default: 30 days)
            
        Returns:
            Dictionary with campaign metrics including:
            - total_incidents: Number of incidents in campaign
            - first_seen: Timestamp of first incident
            - last_seen: Timestamp of most recent incident
            - duration_hours: Campaign duration in hours
            - frequency_per_day: Average incidents per day
            - persistence: Campaign persistence level (High/Medium/Low)
            - source_ips: Unique source IPs across campaign
            - target_hosts: Unique target hosts across campaign
            - total_alerts: Total alerts across all incidents
            - incident_ids: List of incident IDs in campaign
            
        Requirements: 13.9-13.11, 24.12-24.14, 24.20
        """
        incidents = self.get_campaign_incidents(fingerprint, time_window_days)
        
        if not incidents:
            return {
                'fingerprint': fingerprint,
                'total_incidents': 0,
                'first_seen': None,
                'last_seen': None,
                'duration_hours': 0,
                'frequency_per_day': 0,
                'persistence': 'None',
                'source_ips': [],
                'target_hosts': [],
                'total_alerts': 0,
                'incident_ids': []
            }
        
        # Sort by creation time
        incidents_sorted = sorted(incidents, key=lambda x: x.created_at)
        
        first_seen = incidents_sorted[0].created_at
        last_seen = incidents_sorted[-1].created_at
        duration = (last_seen - first_seen).total_seconds() / 3600  # hours
        
        # Calculate frequency (incidents per day)
        days = max((last_seen - first_seen).days, 1)
        frequency = len(incidents) / days
        
        # Determine persistence level based on duration
        # High: >7 days, Medium: >2 days, Low: <=2 days
        if duration > 168:  # 7 days
            persistence = 'High'
        elif duration > 48:  # 2 days
            persistence = 'Medium'
        else:
            persistence = 'Low'
        
        # Extract unique source IPs and target hosts from incident descriptions
        # Note: In a production system, we would query the alerts table to get
        # the actual alert data. For now, we extract from incident metadata.
        source_ips = set()
        target_hosts = set()
        total_alerts = 0
        
        # Parse fingerprint to extract source IP and target host
        # Fingerprint format: hash(source_ip + attack_type + target_host)
        # We can't reverse the hash, but we can extract from incident titles/descriptions
        # or store this metadata separately
        
        for incident in incidents:
            total_alerts += incident.alert_count
            
            # Extract from incident title/description if available
            # This is a simplified approach - in production, query alerts table
            # For now, we'll note that this data should be stored with the incident
            # or extracted from the alerts at incident creation time
        
        self.logger.info(
            f"Campaign metrics calculated: {len(incidents)} incidents, "
            f"duration={round(duration, 2)}h, persistence={persistence}"
        )
        
        return {
            'fingerprint': fingerprint,
            'total_incidents': len(incidents),
            'first_seen': first_seen.isoformat() if first_seen else None,
            'last_seen': last_seen.isoformat() if last_seen else None,
            'duration_hours': round(duration, 2),
            'frequency_per_day': round(frequency, 2),
            'persistence': persistence,
            'source_ips': list(source_ips),
            'target_hosts': list(target_hosts),
            'total_alerts': total_alerts,
            'incident_ids': [inc.incident_id for inc in incidents]
        }
    
    def get_incident_timeline(self, incident_id: str) -> List[TimelineEntryData]:
        """
        Get all timeline entries for an incident
        
        Args:
            incident_id: Unique incident identifier
            
        Returns:
            List of TimelineEntryData objects sorted by timestamp
        """
        with self.get_session() as session:
            timeline_entries = session.query(IncidentTimeline).filter(
                IncidentTimeline.incident_id == incident_id
            ).order_by(IncidentTimeline.timestamp).all()
            
            return [
                TimelineEntryData(
                    timeline_id=entry.timeline_id,
                    incident_id=entry.incident_id,
                    event_type=entry.event_type,
                    description=entry.description,
                    details=entry.details,
                    actor=entry.actor,
                    timestamp=entry.timestamp
                )
                for entry in timeline_entries
            ]
    
    def remove_tag(self, incident_id: str, tag: str) -> bool:
        """
        Remove tag from incident
        
        Args:
            incident_id: Unique incident identifier
            tag: Tag name to remove
            
        Returns:
            True if successful, False if tag not found
        """
        with self.get_session() as session:
            tag_entry = session.query(IncidentTag).filter(
                and_(
                    IncidentTag.incident_id == incident_id,
                    IncidentTag.tag == tag
                )
            ).first()
            
            if not tag_entry:
                return False
            
            session.delete(tag_entry)
            
            # Add timeline entry
            self._add_timeline_entry_internal(
                session,
                incident_id,
                event_type='tag_removed',
                description=f'Tag removed: {tag}',
                actor='system'
            )
            
            session.commit()
            
            self.logger.info(f"Removed tag '{tag}' from incident {incident_id}")
            
            return True
    
    def find_incident_by_alert(self, alert_id: str) -> Optional[IncidentData]:
        """
        Find incident containing a specific alert
        
        Args:
            alert_id: Alert identifier
            
        Returns:
            IncidentData if found, None otherwise
        """
        with self.get_session() as session:
            incident_alert = session.query(IncidentAlert).filter(
                IncidentAlert.alert_id == alert_id
            ).first()
            
            if not incident_alert:
                return None
            
            incident = session.query(Incident).filter(
                Incident.incident_id == incident_alert.incident_id
            ).first()
            
            if not incident:
                return None
            
            return self._incident_to_dataclass(incident)


    # ========================================================================
    # Task 8.4: Auto-closure Background Task
    # ========================================================================
    
    def check_auto_closure(self) -> Dict[str, Any]:
        """
        Check incidents for auto-closure conditions
        
        Auto-resolve: Incidents with no new alerts for 24 hours
        Auto-close: Incidents in Resolved state for 7 days
        
        Excludes:
        - Manually assigned incidents
        - Critical priority incidents
        
        Returns:
            Dictionary with auto-closure results
            
        Requirements: 17.1-17.10
        """
        self.logger.info("Starting auto-closure check...")
        
        auto_resolved = []
        auto_closed = []
        errors = []
        
        try:
            # Get current time
            now = datetime.utcnow()
            
            # ================================================================
            # Auto-resolve: No new alerts for 24 hours
            # ================================================================
            
            # Get incidents in New or Investigating state
            result = self.list_incidents(
                filters={'status': ['New', 'Investigating']},
                page=1,
                page_size=1000
            )
            
            for incident in result['incidents']:
                # Skip manually assigned incidents
                if incident.assigned_to:
                    continue
                
                # Skip Critical priority incidents
                if incident.priority == 'Critical':
                    continue
                
                # Check if last alert was more than 24 hours ago
                if incident.last_alert_at:
                    time_since_last_alert = now - incident.last_alert_at
                    
                    if time_since_last_alert > timedelta(hours=24):
                        try:
                            # Auto-resolve the incident
                            result = self.transition_state(
                                incident.incident_id,
                                'Resolved',
                                actor='auto_closure_system',
                                reason=f'Auto-resolved: No new alerts for {time_since_last_alert.days} days'
                            )
                            
                            if result['success']:
                                auto_resolved.append({
                                    'incident_id': incident.incident_id,
                                    'reason': 'No alerts for 24+ hours',
                                    'last_alert_at': incident.last_alert_at.isoformat()
                                })
                                self.logger.info(
                                    f"Auto-resolved incident {incident.incident_id} "
                                    f"(no alerts for {time_since_last_alert.days} days)"
                                )
                        except Exception as e:
                            error_msg = f"Failed to auto-resolve {incident.incident_id}: {str(e)}"
                            self.logger.error(error_msg)
                            errors.append(error_msg)
            
            # ================================================================
            # Auto-close: Resolved for 7 days
            # ================================================================
            
            # Get incidents in Resolved state
            result = self.list_incidents(
                filters={'status': 'Resolved'},
                page=1,
                page_size=1000
            )
            
            for incident in result['incidents']:
                # Check if incident has been resolved for 7 days
                if incident.updated_at:
                    time_since_resolved = now - incident.updated_at
                    
                    if time_since_resolved > timedelta(days=7):
                        try:
                            # Auto-close the incident
                            result = self.transition_state(
                                incident.incident_id,
                                'Closed',
                                actor='auto_closure_system',
                                reason=f'Auto-closed: Resolved for {time_since_resolved.days} days'
                            )
                            
                            if result['success']:
                                auto_closed.append({
                                    'incident_id': incident.incident_id,
                                    'reason': 'Resolved for 7+ days',
                                    'resolved_at': incident.updated_at.isoformat()
                                })
                                self.logger.info(
                                    f"Auto-closed incident {incident.incident_id} "
                                    f"(resolved for {time_since_resolved.days} days)"
                                )
                        except Exception as e:
                            error_msg = f"Failed to auto-close {incident.incident_id}: {str(e)}"
                            self.logger.error(error_msg)
                            errors.append(error_msg)
            
            self.logger.info(
                f"Auto-closure check complete. "
                f"Resolved: {len(auto_resolved)}, Closed: {len(auto_closed)}, "
                f"Errors: {len(errors)}"
            )
            
            return {
                'success': True,
                'auto_resolved': auto_resolved,
                'auto_closed': auto_closed,
                'total_auto_resolved': len(auto_resolved),
                'total_auto_closed': len(auto_closed),
                'errors': errors,
                'checked_at': now.isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Error during auto-closure check: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'checked_at': datetime.utcnow().isoformat()
            }
    
    # ========================================================================
    # Task 8.6: Recommended Actions Aggregation
    # ========================================================================
    
    def get_recommended_actions(self, incident_id: str) -> List[str]:
        """
        Aggregate and prioritize recommended actions for an incident
        
        Args:
            incident_id: Incident identifier
            
        Returns:
            List of top 5 recommended actions
            
        Requirements: 11.1-11.8
        """
        try:
            # Get incident
            incident = self.get_incident(incident_id)
            if not incident:
                return []
            
            # Get all alerts for this incident
            alert_ids = self.get_incident_alerts(incident_id)
            
            # Collect recommended actions from alerts
            # In a real implementation, we would query the alerts table
            # For now, we'll generate actions based on attack type and incident data
            
            actions = set()
            
            # Attack-type-specific recommendations
            attack_type_actions = {
                'ssh_brute_force': [
                    'Block source IP address at firewall',
                    'Review SSH server logs for successful logins',
                    'Implement fail2ban or similar brute force protection',
                    'Enforce key-based authentication',
                    'Review and update SSH configuration'
                ],
                'web_attack': [
                    'Block attacking IP at WAF',
                    'Review web application logs for exploitation attempts',
                    'Update WAF rules to block similar patterns',
                    'Scan application for vulnerabilities',
                    'Review and patch vulnerable code'
                ],
                'windows_auth_failure': [
                    'Block source IP if external',
                    'Review Windows Event Logs for account lockouts',
                    'Check for compromised credentials',
                    'Enforce strong password policy',
                    'Enable multi-factor authentication'
                ],
                'privilege_escalation': [
                    'Isolate affected system immediately',
                    'Review user privilege assignments',
                    'Audit recent privilege changes',
                    'Check for unauthorized admin accounts',
                    'Scan for privilege escalation exploits'
                ],
                'malware_detection': [
                    'Isolate infected system from network',
                    'Run full antivirus scan',
                    'Collect forensic evidence',
                    'Identify malware type and capabilities',
                    'Check for lateral movement'
                ],
                'file_integrity': [
                    'Identify modified files',
                    'Restore files from backup if unauthorized',
                    'Review file access logs',
                    'Check for unauthorized user accounts',
                    'Scan system for rootkits'
                ],
                'vulnerability_exploit': [
                    'Patch vulnerable software immediately',
                    'Block exploit attempts at network level',
                    'Check if exploitation was successful',
                    'Review system for indicators of compromise',
                    'Update vulnerability scanner signatures'
                ]
            }
            
            # Add attack-type-specific actions
            if incident.attack_type in attack_type_actions:
                actions.update(attack_type_actions[incident.attack_type])
            
            # Add severity-based actions
            if incident.severity in ['Critical', 'High']:
                actions.add('Escalate to security team lead')
                actions.add('Notify CISO of high-severity incident')
            
            # Add priority-based actions
            if incident.priority == 'Critical':
                actions.add('Initiate emergency response procedure')
            
            # Add risk-based actions
            if incident.risk_score >= 80:
                actions.add('Conduct immediate threat hunt')
                actions.add('Review related incidents for campaign activity')
            
            # Add campaign-related actions
            if incident.attack_fingerprint:
                campaign_incidents = self.get_campaign_incidents(
                    incident.attack_fingerprint,
                    time_window_days=30
                )
                if len(campaign_incidents) > 1:
                    actions.add('Investigate related campaign incidents')
                    actions.add('Identify attack campaign patterns')
            
            # Convert to list and prioritize
            action_list = list(actions)
            
            # Priority order (most important first)
            priority_keywords = [
                'isolate', 'block', 'patch', 'escalate',
                'notify', 'scan', 'review', 'check'
            ]
            
            def action_priority(action):
                """Calculate priority score for action"""
                score = 0
                action_lower = action.lower()
                for i, keyword in enumerate(priority_keywords):
                    if keyword in action_lower:
                        score += (len(priority_keywords) - i) * 10
                return score
            
            # Sort by priority
            action_list.sort(key=action_priority, reverse=True)
            
            # Return top 5 actions
            return action_list[:5]
            
        except Exception as e:
            self.logger.error(f"Error getting recommended actions: {str(e)}")
            return []


# ============================================================================
# Module-level instance
# ============================================================================

# Create singleton instance for easy import
incident_manager = IncidentManager()

