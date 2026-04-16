"""
Playbook Execution Engine
Automated and guided response playbooks for incident handling

Phase 5: Escalation Engine & Playbooks (Tasks 6.4-6.6)
Requirements: 19.1-19.15
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from dataclasses import dataclass, field
import logging
import json

from services.incident_manager import IncidentManager
from database.models import IncidentPlaybook
from database.db_config import get_db_session

logger = logging.getLogger(__name__)


# ============================================================================
# Playbook Data Structures
# ============================================================================

@dataclass
class PlaybookStep:
    """Individual playbook step"""
    step_number: int
    title: str
    description: str
    action_type: str  # manual, automated, conditional
    automation_function: Optional[str] = None
    expected_outcome: Optional[str] = None
    completed: bool = False
    completed_at: Optional[datetime] = None
    completed_by: Optional[str] = None
    notes: Optional[str] = None


@dataclass
class Playbook:
    """Response playbook definition"""
    playbook_id: str
    name: str
    attack_type: str
    description: str
    estimated_time_minutes: int
    steps: List[PlaybookStep] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# ============================================================================
# Task 6.4: Built-in Playbooks
# ============================================================================

# SSH Brute Force Playbook
SSH_BRUTE_FORCE_PLAYBOOK = Playbook(
    playbook_id='pb_ssh_brute_force',
    name='SSH Brute Force Response',
    attack_type='ssh_brute_force',
    description='Standard response procedure for SSH brute force attacks',
    estimated_time_minutes=30,
    steps=[
        PlaybookStep(
            step_number=1,
            title='Verify Attack Pattern',
            description='Review alert details to confirm SSH brute force pattern (multiple failed login attempts from same source)',
            action_type='manual',
            expected_outcome='Confirmed SSH brute force attack pattern'
        ),
        PlaybookStep(
            step_number=2,
            title='Check for Successful Login',
            description='Search logs for successful SSH login from the attacking IP after failed attempts',
            action_type='manual',
            expected_outcome='Determined if attacker gained access'
        ),
        PlaybookStep(
            step_number=3,
            title='Block Source IP',
            description='Add source IP to firewall block list or fail2ban',
            action_type='automated',
            automation_function='block_ip_address',
            expected_outcome='Source IP blocked at firewall'
        ),
        PlaybookStep(
            step_number=4,
            title='Notify System Administrator',
            description='Send notification to system administrator about the attack and blocking action',
            action_type='automated',
            automation_function='send_admin_notification',
            expected_outcome='Administrator notified'
        ),
        PlaybookStep(
            step_number=5,
            title='Review SSH Configuration',
            description='Review SSH server configuration for security hardening opportunities (disable root login, key-only auth, etc.)',
            action_type='manual',
            expected_outcome='SSH configuration reviewed and hardened if needed'
        )
    ],
    tags=['ssh', 'brute_force', 'authentication']
)

# Web Attack Playbook
WEB_ATTACK_PLAYBOOK = Playbook(
    playbook_id='pb_web_attack',
    name='Web Application Attack Response',
    attack_type='web_attack',
    description='Standard response procedure for web application attacks (SQL injection, XSS, etc.)',
    estimated_time_minutes=45,
    steps=[
        PlaybookStep(
            step_number=1,
            title='Analyze Attack Vectors',
            description='Review web server logs to identify attack vectors (SQL injection, XSS, path traversal, etc.)',
            action_type='manual',
            expected_outcome='Attack vectors identified and documented'
        ),
        PlaybookStep(
            step_number=2,
            title='Check for Exploitation',
            description='Verify if any attack attempts were successful (check application logs, database logs)',
            action_type='manual',
            expected_outcome='Determined if application was compromised'
        ),
        PlaybookStep(
            step_number=3,
            title='Block Attacking IP',
            description='Add source IP to WAF block list or web server firewall',
            action_type='automated',
            automation_function='block_ip_address',
            expected_outcome='Attacking IP blocked'
        ),
        PlaybookStep(
            step_number=4,
            title='Update WAF Rules',
            description='Update Web Application Firewall rules to block similar attack patterns',
            action_type='manual',
            expected_outcome='WAF rules updated to prevent similar attacks'
        ),
        PlaybookStep(
            step_number=5,
            title='Schedule Vulnerability Scan',
            description='Schedule comprehensive vulnerability scan of the targeted application',
            action_type='automated',
            automation_function='schedule_vulnerability_scan',
            expected_outcome='Vulnerability scan scheduled'
        )
    ],
    tags=['web', 'application_security', 'waf']
)

# Malware Detection Playbook
MALWARE_DETECTION_PLAYBOOK = Playbook(
    playbook_id='pb_malware_detection',
    name='Malware Detection Response',
    attack_type='malware_detection',
    description='Standard response procedure for malware detection incidents',
    estimated_time_minutes=60,
    steps=[
        PlaybookStep(
            step_number=1,
            title='Isolate Affected Host',
            description='Immediately isolate the affected host from the network to prevent malware spread',
            action_type='automated',
            automation_function='isolate_host',
            expected_outcome='Host isolated from network'
        ),
        PlaybookStep(
            step_number=2,
            title='Collect Forensic Data',
            description='Collect memory dump, disk image, and relevant logs for forensic analysis',
            action_type='manual',
            expected_outcome='Forensic data collected and preserved'
        ),
        PlaybookStep(
            step_number=3,
            title='Run Antivirus Scan',
            description='Run comprehensive antivirus/anti-malware scan on the isolated host',
            action_type='automated',
            automation_function='run_antivirus_scan',
            expected_outcome='Malware identified and quarantined'
        ),
        PlaybookStep(
            step_number=4,
            title='Identify Malware Type',
            description='Analyze malware sample to determine type, capabilities, and potential impact',
            action_type='manual',
            expected_outcome='Malware type and capabilities documented'
        ),
        PlaybookStep(
            step_number=5,
            title='Remediate and Clean',
            description='Remove malware, restore from clean backup if necessary, patch vulnerabilities',
            action_type='manual',
            expected_outcome='System cleaned and restored to secure state'
        ),
        PlaybookStep(
            step_number=6,
            title='Restore to Network',
            description='After verification, restore host to network with monitoring',
            action_type='manual',
            expected_outcome='Host restored to production with enhanced monitoring'
        )
    ],
    tags=['malware', 'endpoint_security', 'forensics']
)

# Built-in playbooks registry
BUILT_IN_PLAYBOOKS = {
    'ssh_brute_force': SSH_BRUTE_FORCE_PLAYBOOK,
    'web_attack': WEB_ATTACK_PLAYBOOK,
    'malware_detection': MALWARE_DETECTION_PLAYBOOK
}


# ============================================================================
# Playbook Execution Engine
# ============================================================================

class PlaybookEngine:
    """
    Playbook execution and management engine
    
    Provides playbook recommendation, execution tracking, and automation
    integration for incident response.
    """
    
    def __init__(self):
        """Initialize playbook engine"""
        self.logger = logging.getLogger(__name__)
        self.incident_manager = IncidentManager()
        self.playbooks = BUILT_IN_PLAYBOOKS.copy()
        self.custom_playbooks = {}
    
    # ========================================================================
    # Task 6.5: Playbook Execution Engine
    # ========================================================================
    
    def get_recommended_playbooks(self, incident_id: str) -> List[Playbook]:
        """
        Get recommended playbooks for an incident
        
        Args:
            incident_id: Incident identifier
            
        Returns:
            List of recommended Playbook objects
            
        Requirements: 19.13-19.15
        """
        incident = self.incident_manager.get_incident(incident_id)
        
        if not incident:
            return []
        
        # Find playbooks matching the attack type
        recommended = []
        
        # Check built-in playbooks
        if incident.attack_type in self.playbooks:
            recommended.append(self.playbooks[incident.attack_type])
        
        # Check custom playbooks
        for playbook in self.custom_playbooks.values():
            if playbook.attack_type == incident.attack_type:
                recommended.append(playbook)
        
        self.logger.info(
            f"Found {len(recommended)} recommended playbooks for incident {incident_id} "
            f"(attack_type: {incident.attack_type})"
        )
        
        return recommended
    
    def execute_playbook(
        self,
        incident_id: str,
        playbook_id: str,
        actor: str = 'system'
    ) -> Dict[str, Any]:
        """
        Start playbook execution for an incident
        
        Args:
            incident_id: Incident identifier
            playbook_id: Playbook identifier
            actor: User starting the playbook
            
        Returns:
            Dictionary with execution details
            
        Requirements: 19.10-19.15
        """
        # Get incident
        incident = self.incident_manager.get_incident(incident_id)
        if not incident:
            return {
                'success': False,
                'error': 'Incident not found'
            }
        
        # Get playbook
        playbook = self._get_playbook(playbook_id)
        if not playbook:
            return {
                'success': False,
                'error': 'Playbook not found'
            }
        
        # Create execution record
        execution_id = f"exec_{incident_id}_{playbook_id}_{int(datetime.utcnow().timestamp())}"
        
        # Add timeline entry
        self.incident_manager.add_timeline_entry(
            incident_id,
            event_type='playbook_started',
            description=f'Started playbook: {playbook.name}',
            actor=actor,
            details={
                'execution_id': execution_id,
                'playbook_id': playbook.playbook_id,
                'playbook_name': playbook.name,
                'estimated_time_minutes': playbook.estimated_time_minutes,
                'total_steps': len(playbook.steps)
            }
        )
        
        self.logger.info(
            f"Started playbook execution {execution_id} for incident {incident_id}"
        )
        
        return {
            'success': True,
            'execution_id': execution_id,
            'playbook': self._playbook_to_dict(playbook),
            'message': f'Playbook "{playbook.name}" started'
        }
    
    def update_step_status(
        self,
        incident_id: str,
        execution_id: str,
        step_number: int,
        completed: bool,
        actor: str,
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Update playbook step completion status
        
        Args:
            incident_id: Incident identifier
            execution_id: Playbook execution identifier
            step_number: Step number to update
            completed: Whether step is completed
            actor: User completing the step
            notes: Optional notes about step completion
            
        Returns:
            Dictionary with update result
        """
        # Add timeline entry
        self.incident_manager.add_timeline_entry(
            incident_id,
            event_type='playbook_step_completed' if completed else 'playbook_step_updated',
            description=f'Playbook step {step_number} {"completed" if completed else "updated"}',
            actor=actor,
            details={
                'execution_id': execution_id,
                'step_number': step_number,
                'completed': completed,
                'notes': notes
            }
        )
        
        return {
            'success': True,
            'step_number': step_number,
            'completed': completed
        }
    
    def complete_playbook(
        self,
        incident_id: str,
        execution_id: str,
        actor: str,
        outcome: str
    ) -> Dict[str, Any]:
        """
        Mark playbook execution as complete
        
        Args:
            incident_id: Incident identifier
            execution_id: Playbook execution identifier
            actor: User completing the playbook
            outcome: Outcome description
            
        Returns:
            Dictionary with completion result
        """
        # Add timeline entry
        self.incident_manager.add_timeline_entry(
            incident_id,
            event_type='playbook_completed',
            description=f'Playbook execution completed',
            actor=actor,
            details={
                'execution_id': execution_id,
                'outcome': outcome
            }
        )
        
        self.logger.info(f"Completed playbook execution {execution_id} for incident {incident_id}")
        
        return {
            'success': True,
            'execution_id': execution_id,
            'message': 'Playbook execution completed'
        }
    
    # ========================================================================
    # Task 6.6: Custom Playbook Support
    # ========================================================================
    
    def create_custom_playbook(self, playbook_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a custom playbook
        
        Args:
            playbook_data: Dictionary with playbook definition
            
        Returns:
            Dictionary with creation result
            
        Requirements: 19.10-19.11
        """
        try:
            # Validate required fields
            required_fields = ['name', 'attack_type', 'description', 'steps']
            for field in required_fields:
                if field not in playbook_data:
                    return {
                        'success': False,
                        'error': f'Missing required field: {field}'
                    }
            
            # Generate playbook ID
            playbook_id = f"pb_custom_{playbook_data['name'].lower().replace(' ', '_')}"
            
            # Create playbook steps
            steps = []
            for i, step_data in enumerate(playbook_data['steps'], 1):
                step = PlaybookStep(
                    step_number=i,
                    title=step_data.get('title', f'Step {i}'),
                    description=step_data.get('description', ''),
                    action_type=step_data.get('action_type', 'manual'),
                    automation_function=step_data.get('automation_function'),
                    expected_outcome=step_data.get('expected_outcome')
                )
                steps.append(step)
            
            # Create playbook
            playbook = Playbook(
                playbook_id=playbook_id,
                name=playbook_data['name'],
                attack_type=playbook_data['attack_type'],
                description=playbook_data['description'],
                estimated_time_minutes=playbook_data.get('estimated_time_minutes', 30),
                steps=steps,
                tags=playbook_data.get('tags', []),
                created_at=datetime.utcnow()
            )
            
            # Store custom playbook
            self.custom_playbooks[playbook_id] = playbook
            
            self.logger.info(f"Created custom playbook: {playbook.name} ({playbook_id})")
            
            return {
                'success': True,
                'playbook_id': playbook_id,
                'playbook': self._playbook_to_dict(playbook),
                'message': f'Custom playbook "{playbook.name}" created'
            }
            
        except Exception as e:
            self.logger.error(f"Error creating custom playbook: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_all_playbooks(self) -> List[Playbook]:
        """Get all playbooks (built-in and custom)"""
        all_playbooks = list(self.playbooks.values()) + list(self.custom_playbooks.values())
        return all_playbooks
    
    def get_playbook(self, playbook_id: str) -> Optional[Playbook]:
        """Get playbook by ID"""
        return self._get_playbook(playbook_id)
    
    def _get_playbook(self, playbook_id: str) -> Optional[Playbook]:
        """Internal method to get playbook"""
        if playbook_id in self.playbooks:
            return self.playbooks[playbook_id]
        if playbook_id in self.custom_playbooks:
            return self.custom_playbooks[playbook_id]
        return None
    
    def _playbook_to_dict(self, playbook: Playbook) -> Dict[str, Any]:
        """Convert Playbook to dictionary"""
        return {
            'playbook_id': playbook.playbook_id,
            'name': playbook.name,
            'attack_type': playbook.attack_type,
            'description': playbook.description,
            'estimated_time_minutes': playbook.estimated_time_minutes,
            'steps': [
                {
                    'step_number': step.step_number,
                    'title': step.title,
                    'description': step.description,
                    'action_type': step.action_type,
                    'automation_function': step.automation_function,
                    'expected_outcome': step.expected_outcome,
                    'completed': step.completed
                }
                for step in playbook.steps
            ],
            'tags': playbook.tags,
            'created_at': playbook.created_at.isoformat() if playbook.created_at else None
        }


# ============================================================================
# Module-level instance
# ============================================================================

# Create singleton instance for easy import
playbook_engine = PlaybookEngine()
