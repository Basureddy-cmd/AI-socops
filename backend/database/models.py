"""
Database Models for Incident Management System
10 tables for comprehensive incident tracking and management
"""
from sqlalchemy import (
    Column, String, Integer, Text, TIMESTAMP, Boolean, 
    ForeignKey, Index, ARRAY, JSON
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database.db_config import Base


class Incident(Base):
    """
    Primary incidents table - Core incident data
    Stores incident lifecycle, severity, priority, and risk scoring
    """
    __tablename__ = 'incidents'
    
    # Primary Key
    incident_id = Column(String(20), primary_key=True)  # Format: INC-YYYY-NNNNNN
    
    # Basic Information
    title = Column(String(255), nullable=False)
    description = Column(Text)
    attack_type = Column(String(50), nullable=False)
    attack_fingerprint = Column(String(64), nullable=False, index=True)  # SHA256 hash
    
    # Severity and Priority
    severity = Column(String(20), nullable=False)  # Critical, High, Medium, Low
    priority = Column(String(20), nullable=False)  # Critical, High, Medium, Low
    confidence_score = Column(Integer, nullable=False)  # 0-100
    risk_score = Column(Integer, nullable=False, index=True)  # 0-100 (Unified Risk Score)
    
    # Lifecycle
    status = Column(String(20), nullable=False, index=True)  # New, Investigating, Containment, Resolved, FalsePositive, Closed
    assigned_to = Column(String(100), index=True)
    
    # MITRE ATT&CK
    mitre_techniques = Column(ARRAY(String))  # Array of technique IDs
    mitre_tactics = Column(ARRAY(String))  # Array of tactic names
    
    # Timestamps
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.now(), index=True)
    updated_at = Column(TIMESTAMP, nullable=False, server_default=func.now(), onupdate=func.now())
    first_alert_at = Column(TIMESTAMP, nullable=False)
    last_alert_at = Column(TIMESTAMP, nullable=False)
    closed_at = Column(TIMESTAMP)
    
    # Escalation
    escalation_count = Column(Integer, default=0)
    last_escalated_at = Column(TIMESTAMP)
    
    # Metrics
    alert_count = Column(Integer, default=0)
    
    # Relationships
    alerts = relationship("IncidentAlert", back_populates="incident", cascade="all, delete-orphan")
    timeline = relationship("IncidentTimeline", back_populates="incident", cascade="all, delete-orphan")
    notes = relationship("IncidentNote", back_populates="incident", cascade="all, delete-orphan")
    tags = relationship("IncidentTag", back_populates="incident", cascade="all, delete-orphan")
    escalations = relationship("IncidentEscalation", back_populates="incident", cascade="all, delete-orphan")
    threat_intel = relationship("IncidentThreatIntel", back_populates="incident", uselist=False, cascade="all, delete-orphan")
    campaign_links = relationship("IncidentCampaignLink", back_populates="incident", cascade="all, delete-orphan")
    false_positive = relationship("IncidentFalsePositive", back_populates="incident", uselist=False, cascade="all, delete-orphan")
    
    # Indexes for performance (defined at class level)
    __table_args__ = (
        Index('idx_incidents_attack_fingerprint', 'attack_fingerprint'),
        Index('idx_incidents_risk_score', 'risk_score'),
        Index('idx_incidents_status', 'status'),
        Index('idx_incidents_created_at', 'created_at'),
        Index('idx_incidents_assigned_to', 'assigned_to'),
        Index('idx_incidents_priority', 'priority'),
    )


class IncidentAlert(Base):
    """
    Links incidents to alerts - Many-to-many relationship
    Enables bidirectional navigation between incidents and alerts
    """
    __tablename__ = 'incident_alerts'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    incident_id = Column(String(20), ForeignKey('incidents.incident_id', ondelete='CASCADE'), nullable=False, index=True)
    alert_id = Column(String(100), nullable=False, index=True)  # Reference to alert in main alerts table
    linked_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    
    # Relationships
    incident = relationship("Incident", back_populates="alerts")
    
    __table_args__ = (
        Index('idx_incident_alerts_incident_id', 'incident_id'),
        Index('idx_incident_alerts_alert_id', 'alert_id'),
    )


class IncidentTimeline(Base):
    """
    Audit trail for all incident activities
    Tracks state changes, assignments, escalations, and analyst actions
    """
    __tablename__ = 'incident_timeline'
    
    timeline_id = Column(Integer, primary_key=True, autoincrement=True)
    incident_id = Column(String(20), ForeignKey('incidents.incident_id', ondelete='CASCADE'), nullable=False, index=True)
    event_type = Column(String(50), nullable=False)  # state_change, assignment, note, escalation, playbook_step
    description = Column(Text, nullable=False)
    details = Column(JSON)  # Additional structured data
    actor = Column(String(100))  # User or system that triggered event
    timestamp = Column(TIMESTAMP, nullable=False, server_default=func.now(), index=True)
    
    # Relationships
    incident = relationship("Incident", back_populates="timeline")
    
    __table_args__ = (
        Index('idx_incident_timeline_incident_id', 'incident_id'),
        Index('idx_incident_timeline_timestamp', 'timestamp'),
    )


class IncidentNote(Base):
    """
    Analyst notes and comments on incidents
    Enables collaboration and knowledge sharing
    """
    __tablename__ = 'incident_notes'
    
    note_id = Column(Integer, primary_key=True, autoincrement=True)
    incident_id = Column(String(20), ForeignKey('incidents.incident_id', ondelete='CASCADE'), nullable=False, index=True)
    analyst = Column(String(100), nullable=False)
    note = Column(Text, nullable=False)
    timestamp = Column(TIMESTAMP, nullable=False, server_default=func.now(), index=True)
    
    # Relationships
    incident = relationship("Incident", back_populates="notes")
    
    __table_args__ = (
        Index('idx_incident_notes_incident_id', 'incident_id'),
        Index('idx_incident_notes_timestamp', 'timestamp'),
    )


class IncidentTag(Base):
    """
    Incident tagging for categorization and filtering
    Supports custom tags like 'APT', 'Insider Threat', 'False Positive'
    """
    __tablename__ = 'incident_tags'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    incident_id = Column(String(20), ForeignKey('incidents.incident_id', ondelete='CASCADE'), nullable=False, index=True)
    tag = Column(String(50), nullable=False, index=True)
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    created_by = Column(String(100))
    
    # Relationships
    incident = relationship("Incident", back_populates="tags")
    
    __table_args__ = (
        Index('idx_incident_tags_incident_id', 'incident_id'),
        Index('idx_incident_tags_tag', 'tag'),
    )


class IncidentPlaybook(Base):
    """
    Response playbooks for common attack types
    Stores structured response procedures with steps
    """
    __tablename__ = 'incident_playbooks'
    
    playbook_id = Column(String(20), primary_key=True)
    name = Column(String(100), nullable=False)
    attack_type = Column(String(50), nullable=False, index=True)
    description = Column(Text)
    steps = Column(JSON, nullable=False)  # Array of playbook steps
    estimated_time_minutes = Column(Integer)
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    
    __table_args__ = (
        Index('idx_incident_playbooks_attack_type', 'attack_type'),
    )


class IncidentEscalation(Base):
    """
    Escalation tracking for critical incidents
    Records when and why incidents were escalated
    """
    __tablename__ = 'incident_escalations'
    
    escalation_id = Column(Integer, primary_key=True, autoincrement=True)
    incident_id = Column(String(20), ForeignKey('incidents.incident_id', ondelete='CASCADE'), nullable=False, index=True)
    escalated_at = Column(TIMESTAMP, nullable=False, server_default=func.now(), index=True)
    escalation_reason = Column(Text, nullable=False)
    notified_users = Column(ARRAY(String))  # Array of email addresses
    notification_channels = Column(JSON)  # {email: true, slack: true, webhook: false}
    
    # Relationships
    incident = relationship("Incident", back_populates="escalations")
    
    __table_args__ = (
        Index('idx_incident_escalations_incident_id', 'incident_id'),
        Index('idx_incident_escalations_escalated_at', 'escalated_at'),
    )


class IncidentThreatIntel(Base):
    """
    Threat intelligence enrichment for incidents
    Stores IP reputation, malware scores, threat actor attribution
    """
    __tablename__ = 'incident_threat_intel'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    incident_id = Column(String(20), ForeignKey('incidents.incident_id', ondelete='CASCADE'), nullable=False, unique=True)
    
    # Threat Intelligence Fields
    ip_reputation = Column(Integer)  # 0-100 score
    malware_hash_score = Column(Integer)  # 0-100 score
    domain_reputation = Column(Integer)  # 0-100 score
    threat_actor = Column(String(100), index=True)
    campaign_name = Column(String(100))
    
    # Source and Timestamp
    intel_source = Column(String(50))  # virustotal, abuseipdb, alienvault, misp
    enriched_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    
    # Relationships
    incident = relationship("Incident", back_populates="threat_intel")
    
    __table_args__ = (
        Index('idx_incident_threat_intel_threat_actor', 'threat_actor'),
    )


class IncidentCampaignLink(Base):
    """
    Campaign tracking - Links incidents with same attack fingerprint
    Enables 30-day correlation memory for persistent threat tracking
    """
    __tablename__ = 'incident_campaign_links'
    
    link_id = Column(Integer, primary_key=True, autoincrement=True)
    attack_fingerprint = Column(String(64), nullable=False, index=True)
    incident_id = Column(String(20), ForeignKey('incidents.incident_id', ondelete='CASCADE'), nullable=False, index=True)
    linked_at = Column(TIMESTAMP, nullable=False, server_default=func.now(), index=True)
    
    # Relationships
    incident = relationship("Incident", back_populates="campaign_links")
    
    __table_args__ = (
        Index('idx_incident_campaign_links_fingerprint', 'attack_fingerprint'),
        Index('idx_incident_campaign_links_incident_id', 'incident_id'),
        Index('idx_incident_campaign_links_linked_at', 'linked_at'),
    )


class IncidentFalsePositive(Base):
    """
    False positive tracking for ML learning
    Feeds data to ML Suppression Engine for pattern recognition
    """
    __tablename__ = 'incident_false_positives'
    
    fp_id = Column(Integer, primary_key=True, autoincrement=True)
    incident_id = Column(String(20), ForeignKey('incidents.incident_id', ondelete='CASCADE'), nullable=False, unique=True)
    attack_type = Column(String(50), nullable=False, index=True)
    marked_at = Column(TIMESTAMP, nullable=False, server_default=func.now(), index=True)
    marked_by = Column(String(100), nullable=False)
    reason = Column(Text)
    
    # For ML Suppression Engine
    alert_patterns = Column(JSON)  # Patterns to learn from
    sent_to_ml = Column(Boolean, default=False)
    
    # Relationships
    incident = relationship("Incident", back_populates="false_positive")
    
    __table_args__ = (
        Index('idx_incident_false_positives_incident_id', 'incident_id'),
        Index('idx_incident_false_positives_attack_type', 'attack_type'),
        Index('idx_incident_false_positives_marked_at', 'marked_at'),
    )


class AlertReadStatus(Base):
    """
    Alert read status tracking - Optimized for fast lookups
    Tracks which alerts have been read/processed by analysts
    Used for filtering unread alerts efficiently
    """
    __tablename__ = 'alert_read_status'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    alert_id = Column(String(100), nullable=False, unique=True, index=True)
    read_by = Column(String(100), nullable=False)
    read_at = Column(TIMESTAMP, nullable=False, server_default=func.now(), index=True)
    action = Column(String(50))  # resolved, ignored, false_positive, promoted_to_incident
    
    __table_args__ = (
        Index('idx_alert_read_status_alert_id', 'alert_id'),
        Index('idx_alert_read_status_read_at', 'read_at'),
    )
