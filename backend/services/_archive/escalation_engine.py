"""
Escalation Engine
Automatic incident escalation based on configurable rules

Phase 5: Escalation Engine & Playbooks (Tasks 6.1-6.3)
Requirements: 18.1-18.13
"""
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import logging
import json
import requests
from dataclasses import dataclass

from services.incident_manager import IncidentManager
from database.models import Incident, IncidentEscalation
from database.db_config import get_db_session

logger = logging.getLogger(__name__)


# ============================================================================
# Escalation Rules Configuration
# ============================================================================

@dataclass
class EscalationRule:
    """Escalation rule definition"""
    rule_id: str
    name: str
    description: str
    conditions: Dict[str, Any]
    notification_channels: List[str]
    enabled: bool = True


# Default escalation rules
DEFAULT_ESCALATION_RULES = [
    EscalationRule(
        rule_id='critical_unassigned',
        name='Critical Priority Unassigned',
        description='Escalate Critical priority incidents unassigned for 15 minutes',
        conditions={
            'priority': 'Critical',
            'assigned_to': None,
            'unassigned_duration_minutes': 15
        },
        notification_channels=['email', 'slack']
    ),
    EscalationRule(
        rule_id='critical_severity_new',
        name='Critical Severity in New State',
        description='Escalate Critical severity incidents in New state for 30 minutes',
        conditions={
            'severity': 'Critical',
            'status': 'New',
            'status_duration_minutes': 30
        },
        notification_channels=['email', 'slack', 'webhook']
    ),
    EscalationRule(
        rule_id='high_priority_unassigned',
        name='High Priority Unassigned',
        description='Escalate High priority incidents unassigned for 60 minutes',
        conditions={
            'priority': 'High',
            'assigned_to': None,
            'unassigned_duration_minutes': 60
        },
        notification_channels=['email']
    )
]


# ============================================================================
# Escalation Engine
# ============================================================================

class EscalationEngine:
    """
    Automatic incident escalation engine
    
    Monitors incidents and triggers escalations based on configurable rules.
    Supports multiple notification channels (email, Slack, webhook).
    """
    
    def __init__(self):
        """Initialize escalation engine"""
        self.logger = logging.getLogger(__name__)
        self.incident_manager = IncidentManager()
        self.escalation_rules = DEFAULT_ESCALATION_RULES
        
        # Notification configuration (from environment or config)
        self.email_config = {
            'smtp_server': 'smtp.example.com',
            'smtp_port': 587,
            'from_address': 'soc-alerts@example.com',
            'to_addresses': ['soc-team@example.com']
        }
        
        self.slack_config = {
            'webhook_url': 'https://hooks.slack.com/services/YOUR/WEBHOOK/URL'
        }
        
        self.webhook_config = {
            'url': 'https://your-webhook-endpoint.com/escalations'
        }
    
    # ========================================================================
    # Task 6.1: Escalation Engine
    # ========================================================================
    
    def check_escalations(self) -> Dict[str, Any]:
        """
        Check all active incidents for escalation conditions
        
        This method should be called periodically (every 5 minutes) by a
        background task scheduler.
        
        Returns:
            Dictionary with escalation results
            
        Requirements: 18.1-18.13
        """
        self.logger.info("Starting escalation check...")
        
        escalations_triggered = []
        errors = []
        
        try:
            # Get all active incidents (New and Investigating)
            result = self.incident_manager.list_incidents(
                filters={'status': ['New', 'Investigating']},
                page=1,
                page_size=1000
            )
            
            incidents = result['incidents']
            self.logger.info(f"Checking {len(incidents)} active incidents for escalation")
            
            for incident in incidents:
                # Check each escalation rule
                for rule in self.escalation_rules:
                    if not rule.enabled:
                        continue
                    
                    if self._should_escalate(incident, rule):
                        # Check for duplicate escalations (prevent escalating within 30 minutes)
                        if self._is_duplicate_escalation(incident.incident_id, rule.rule_id):
                            self.logger.debug(
                                f"Skipping duplicate escalation for incident {incident.incident_id}, "
                                f"rule {rule.rule_id}"
                            )
                            continue
                        
                        # Trigger escalation
                        try:
                            self._trigger_escalation(incident, rule)
                            escalations_triggered.append({
                                'incident_id': incident.incident_id,
                                'rule_id': rule.rule_id,
                                'rule_name': rule.name
                            })
                        except Exception as e:
                            error_msg = f"Failed to escalate incident {incident.incident_id}: {str(e)}"
                            self.logger.error(error_msg)
                            errors.append(error_msg)
            
            self.logger.info(
                f"Escalation check complete. Triggered: {len(escalations_triggered)}, "
                f"Errors: {len(errors)}"
            )
            
            return {
                'success': True,
                'escalations_triggered': len(escalations_triggered),
                'escalations': escalations_triggered,
                'errors': errors,
                'checked_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Error during escalation check: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'checked_at': datetime.utcnow().isoformat()
            }
    
    def _should_escalate(self, incident, rule: EscalationRule) -> bool:
        """
        Check if incident meets escalation rule conditions
        
        Args:
            incident: IncidentData object
            rule: EscalationRule to check
            
        Returns:
            True if incident should be escalated
        """
        conditions = rule.conditions
        
        # Check priority condition
        if 'priority' in conditions:
            if incident.priority != conditions['priority']:
                return False
        
        # Check severity condition
        if 'severity' in conditions:
            if incident.severity != conditions['severity']:
                return False
        
        # Check status condition
        if 'status' in conditions:
            if incident.status != conditions['status']:
                return False
        
        # Check assigned_to condition
        if 'assigned_to' in conditions:
            if conditions['assigned_to'] is None:
                # Rule requires unassigned
                if incident.assigned_to is not None:
                    return False
            else:
                # Rule requires specific assignment
                if incident.assigned_to != conditions['assigned_to']:
                    return False
        
        # Check unassigned duration
        if 'unassigned_duration_minutes' in conditions:
            if incident.assigned_to is not None:
                return False  # Already assigned
            
            required_duration = timedelta(minutes=conditions['unassigned_duration_minutes'])
            actual_duration = datetime.utcnow() - incident.created_at
            
            if actual_duration < required_duration:
                return False
        
        # Check status duration
        if 'status_duration_minutes' in conditions:
            required_duration = timedelta(minutes=conditions['status_duration_minutes'])
            # Use updated_at as proxy for status change time
            actual_duration = datetime.utcnow() - (incident.updated_at or incident.created_at)
            
            if actual_duration < required_duration:
                return False
        
        # All conditions met
        return True
    
    def _is_duplicate_escalation(self, incident_id: str, rule_id: str) -> bool:
        """
        Check if incident was recently escalated (within 30 minutes)
        
        Args:
            incident_id: Incident identifier
            rule_id: Escalation rule identifier
            
        Returns:
            True if duplicate escalation
            
        Requirements: 18.11
        """
        with get_db_session() as session:
            cutoff_time = datetime.utcnow() - timedelta(minutes=30)
            
            recent_escalation = session.query(IncidentEscalation).filter(
                IncidentEscalation.incident_id == incident_id,
                IncidentEscalation.escalated_at >= cutoff_time
            ).first()
            
            return recent_escalation is not None
    
    def _trigger_escalation(self, incident, rule: EscalationRule):
        """
        Trigger escalation for incident
        
        Args:
            incident: IncidentData object
            rule: EscalationRule that triggered
            
        Requirements: 18.6-18.10, 18.13
        """
        self.logger.info(
            f"Triggering escalation for incident {incident.incident_id}, "
            f"rule: {rule.name}"
        )
        
        # Record escalation in database
        with get_db_session() as session:
            escalation = IncidentEscalation(
                incident_id=incident.incident_id,
                escalation_reason=rule.description,
                notified_users=','.join(self.email_config.get('to_addresses', []))
            )
            session.add(escalation)
            
            # Update incident escalation count
            db_incident = session.query(Incident).filter(
                Incident.incident_id == incident.incident_id
            ).first()
            
            if db_incident:
                db_incident.escalation_count += 1
                db_incident.last_escalated_at = datetime.utcnow()
            
            session.commit()
        
        # Add timeline entry
        self.incident_manager.add_timeline_entry(
            incident.incident_id,
            event_type='incident_escalated',
            description=f'Incident escalated: {rule.name}',
            actor='escalation_engine',
            details={
                'rule_id': rule.rule_id,
                'rule_name': rule.name,
                'reason': rule.description,
                'channels': rule.notification_channels
            }
        )
        
        # Send notifications
        notification_results = []
        for channel in rule.notification_channels:
            try:
                if channel == 'email':
                    self.send_email_notification(incident, rule)
                    notification_results.append(f'email: sent')
                elif channel == 'slack':
                    self.send_slack_notification(incident, rule)
                    notification_results.append(f'slack: sent')
                elif channel == 'webhook':
                    self.send_webhook_notification(incident, rule)
                    notification_results.append(f'webhook: sent')
                else:
                    self.logger.warning(f"Unknown notification channel: {channel}")
                    notification_results.append(f'{channel}: unknown')
            except Exception as e:
                self.logger.error(f"Failed to send {channel} notification: {str(e)}")
                notification_results.append(f'{channel}: failed - {str(e)}')
        
        self.logger.info(
            f"Escalation complete for incident {incident.incident_id}. "
            f"Notifications: {', '.join(notification_results)}"
        )
    
    # ========================================================================
    # Task 6.2: Multi-channel Notifications
    # ========================================================================
    
    def send_email_notification(self, incident, rule: EscalationRule):
        """
        Send email notification for escalation
        
        Args:
            incident: IncidentData object
            rule: EscalationRule that triggered
            
        Requirements: 18.6-18.10
        """
        # Email implementation would use smtplib
        # For now, log the notification
        self.logger.info(
            f"EMAIL NOTIFICATION: Incident {incident.incident_id} escalated\n"
            f"To: {self.email_config.get('to_addresses')}\n"
            f"Subject: [ESCALATION] {incident.title}\n"
            f"Rule: {rule.name}\n"
            f"Severity: {incident.severity}\n"
            f"Priority: {incident.priority}\n"
            f"Risk Score: {incident.risk_score}\n"
            f"Status: {incident.status}\n"
            f"Created: {incident.created_at}\n"
            f"Reason: {rule.description}"
        )
        
        # TODO: Implement actual email sending with smtplib
        # import smtplib
        # from email.mime.text import MIMEText
        # ...
    
    def send_slack_notification(self, incident, rule: EscalationRule):
        """
        Send Slack notification for escalation
        
        Args:
            incident: IncidentData object
            rule: EscalationRule that triggered
            
        Requirements: 18.6-18.10
        """
        webhook_url = self.slack_config.get('webhook_url')
        
        if not webhook_url or 'YOUR/WEBHOOK/URL' in webhook_url:
            self.logger.warning("Slack webhook URL not configured")
            return
        
        # Build Slack message
        message = {
            "text": f"🚨 Incident Escalation: {incident.title}",
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": f"🚨 Incident Escalation"
                    }
                },
                {
                    "type": "section",
                    "fields": [
                        {"type": "mrkdwn", "text": f"*Incident ID:*\n{incident.incident_id}"},
                        {"type": "mrkdwn", "text": f"*Severity:*\n{incident.severity}"},
                        {"type": "mrkdwn", "text": f"*Priority:*\n{incident.priority}"},
                        {"type": "mrkdwn", "text": f"*Risk Score:*\n{incident.risk_score}"},
                        {"type": "mrkdwn", "text": f"*Status:*\n{incident.status}"},
                        {"type": "mrkdwn", "text": f"*Assigned:*\n{incident.assigned_to or 'Unassigned'}"}
                    ]
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Escalation Rule:* {rule.name}\n*Reason:* {rule.description}"
                    }
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Description:*\n{incident.description}"
                    }
                }
            ]
        }
        
        try:
            response = requests.post(
                webhook_url,
                json=message,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            response.raise_for_status()
            self.logger.info(f"Slack notification sent for incident {incident.incident_id}")
        except Exception as e:
            self.logger.error(f"Failed to send Slack notification: {str(e)}")
            raise
    
    def send_webhook_notification(self, incident, rule: EscalationRule):
        """
        Send generic webhook notification for escalation
        
        Args:
            incident: IncidentData object
            rule: EscalationRule that triggered
            
        Requirements: 18.6-18.10
        """
        webhook_url = self.webhook_config.get('url')
        
        if not webhook_url or 'your-webhook-endpoint' in webhook_url:
            self.logger.warning("Webhook URL not configured")
            return
        
        # Build webhook payload
        payload = {
            'event_type': 'incident_escalation',
            'timestamp': datetime.utcnow().isoformat(),
            'incident': {
                'incident_id': incident.incident_id,
                'title': incident.title,
                'description': incident.description,
                'severity': incident.severity,
                'priority': incident.priority,
                'risk_score': incident.risk_score,
                'status': incident.status,
                'assigned_to': incident.assigned_to,
                'created_at': incident.created_at.isoformat() if incident.created_at else None,
                'alert_count': incident.alert_count
            },
            'escalation': {
                'rule_id': rule.rule_id,
                'rule_name': rule.name,
                'reason': rule.description
            }
        }
        
        try:
            response = requests.post(
                webhook_url,
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            response.raise_for_status()
            self.logger.info(f"Webhook notification sent for incident {incident.incident_id}")
        except Exception as e:
            self.logger.error(f"Failed to send webhook notification: {str(e)}")
            raise
    
    # ========================================================================
    # Configuration Management
    # ========================================================================
    
    def add_escalation_rule(self, rule: EscalationRule):
        """Add custom escalation rule"""
        self.escalation_rules.append(rule)
        self.logger.info(f"Added escalation rule: {rule.name}")
    
    def remove_escalation_rule(self, rule_id: str):
        """Remove escalation rule by ID"""
        self.escalation_rules = [r for r in self.escalation_rules if r.rule_id != rule_id]
        self.logger.info(f"Removed escalation rule: {rule_id}")
    
    def get_escalation_rules(self) -> List[EscalationRule]:
        """Get all escalation rules"""
        return self.escalation_rules
    
    def configure_email(self, config: Dict[str, Any]):
        """Configure email notification settings"""
        self.email_config.update(config)
        self.logger.info("Email configuration updated")
    
    def configure_slack(self, webhook_url: str):
        """Configure Slack webhook URL"""
        self.slack_config['webhook_url'] = webhook_url
        self.logger.info("Slack configuration updated")
    
    def configure_webhook(self, webhook_url: str):
        """Configure generic webhook URL"""
        self.webhook_config['url'] = webhook_url
        self.logger.info("Webhook configuration updated")


# ============================================================================
# Module-level instance
# ============================================================================

# Create singleton instance for easy import
escalation_engine = EscalationEngine()
