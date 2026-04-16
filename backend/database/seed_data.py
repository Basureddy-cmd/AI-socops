"""
Seed Data for Incident Management System
Populates initial playbooks and configuration data
"""
import json
from database.db_config import get_db_session
from database.models import IncidentPlaybook
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Built-in Playbooks
PLAYBOOKS = [
    {
        'playbook_id': 'PB-SSH-001',
        'name': 'SSH Brute Force Response',
        'attack_type': 'ssh_brute_force',
        'description': 'Standard response procedure for SSH brute force attacks',
        'estimated_time_minutes': 15,
        'steps': [
            {
                'step_number': 1,
                'title': 'Verify Attack Pattern',
                'description': 'Review alert details to confirm brute force pattern',
                'action_type': 'manual',
                'expected_outcome': 'Confirmed brute force attack from source IP'
            },
            {
                'step_number': 2,
                'title': 'Check for Successful Login',
                'description': 'Query logs for successful authentication from source IP',
                'action_type': 'automated',
                'automation_function': 'check_successful_ssh_login',
                'expected_outcome': 'Determine if attacker gained access'
            },
            {
                'step_number': 3,
                'title': 'Block Source IP',
                'description': 'Add source IP to firewall block list',
                'action_type': 'automated',
                'automation_function': 'block_ip_firewall',
                'expected_outcome': 'Source IP blocked at network perimeter'
            },
            {
                'step_number': 4,
                'title': 'Notify System Administrator',
                'description': 'Send notification to system owner',
                'action_type': 'automated',
                'automation_function': 'send_admin_notification',
                'expected_outcome': 'Administrator notified of attack and remediation'
            },
            {
                'step_number': 5,
                'title': 'Review SSH Configuration',
                'description': 'Verify SSH hardening (disable root login, key-only auth)',
                'action_type': 'manual',
                'expected_outcome': 'SSH configuration meets security standards'
            }
        ]
    },
    {
        'playbook_id': 'PB-WEB-001',
        'name': 'Web Attack Response',
        'attack_type': 'web_attack',
        'description': 'Response procedure for web application attacks',
        'estimated_time_minutes': 20,
        'steps': [
            {
                'step_number': 1,
                'title': 'Analyze Attack Vectors',
                'description': 'Review WAF logs and identify attack techniques (SQLi, XSS, etc.)',
                'action_type': 'manual',
                'expected_outcome': 'Attack vectors identified'
            },
            {
                'step_number': 2,
                'title': 'Check for Successful Exploitation',
                'description': 'Review application logs for successful exploitation indicators',
                'action_type': 'automated',
                'automation_function': 'check_web_exploitation',
                'expected_outcome': 'Determine if vulnerability was exploited'
            },
            {
                'step_number': 3,
                'title': 'Block Source IP',
                'description': 'Add source IP to WAF block list',
                'action_type': 'automated',
                'automation_function': 'block_ip_waf',
                'expected_outcome': 'Source IP blocked at WAF'
            },
            {
                'step_number': 4,
                'title': 'Update WAF Rules',
                'description': 'Create or update WAF rules to block attack pattern',
                'action_type': 'manual',
                'expected_outcome': 'WAF rules updated to prevent similar attacks'
            },
            {
                'step_number': 5,
                'title': 'Vulnerability Assessment',
                'description': 'Schedule vulnerability scan of affected application',
                'action_type': 'automated',
                'automation_function': 'schedule_vuln_scan',
                'expected_outcome': 'Vulnerability scan scheduled'
            }
        ]
    },
    {
        'playbook_id': 'PB-MAL-001',
        'name': 'Malware Detection Response',
        'attack_type': 'malware_detection',
        'description': 'Critical response procedure for malware detection',
        'estimated_time_minutes': 30,
        'steps': [
            {
                'step_number': 1,
                'title': 'Isolate Affected Host',
                'description': 'Immediately isolate host from network to prevent spread',
                'action_type': 'automated',
                'automation_function': 'isolate_host',
                'expected_outcome': 'Host isolated from network'
            },
            {
                'step_number': 2,
                'title': 'Collect Forensic Data',
                'description': 'Capture memory dump, running processes, network connections',
                'action_type': 'automated',
                'automation_function': 'collect_forensics',
                'expected_outcome': 'Forensic data collected for analysis'
            },
            {
                'step_number': 3,
                'title': 'Run Full System Scan',
                'description': 'Execute comprehensive antivirus/EDR scan',
                'action_type': 'automated',
                'automation_function': 'run_full_scan',
                'expected_outcome': 'Malware identified and quarantined'
            },
            {
                'step_number': 4,
                'title': 'Check for Lateral Movement',
                'description': 'Review logs for signs of lateral movement to other systems',
                'action_type': 'manual',
                'expected_outcome': 'Lateral movement assessed'
            },
            {
                'step_number': 5,
                'title': 'Malware Analysis',
                'description': 'Submit malware sample to sandbox for analysis',
                'action_type': 'automated',
                'automation_function': 'submit_to_sandbox',
                'expected_outcome': 'Malware behavior analyzed'
            },
            {
                'step_number': 6,
                'title': 'Remediation',
                'description': 'Remove malware, patch vulnerabilities, restore from backup if needed',
                'action_type': 'manual',
                'expected_outcome': 'System cleaned and secured'
            }
        ]
    },
    {
        'playbook_id': 'PB-WIN-001',
        'name': 'Windows Authentication Failure Response',
        'attack_type': 'windows_auth_failure',
        'description': 'Response procedure for Windows authentication attacks',
        'estimated_time_minutes': 15,
        'steps': [
            {
                'step_number': 1,
                'title': 'Verify Attack Pattern',
                'description': 'Review Windows event logs to confirm authentication failure pattern',
                'action_type': 'manual',
                'expected_outcome': 'Confirmed authentication attack'
            },
            {
                'step_number': 2,
                'title': 'Check Account Status',
                'description': 'Verify if targeted account was compromised',
                'action_type': 'automated',
                'automation_function': 'check_account_status',
                'expected_outcome': 'Account status verified'
            },
            {
                'step_number': 3,
                'title': 'Lock Compromised Accounts',
                'description': 'Lock any accounts with successful authentication from attacker',
                'action_type': 'automated',
                'automation_function': 'lock_accounts',
                'expected_outcome': 'Compromised accounts secured'
            },
            {
                'step_number': 4,
                'title': 'Block Source IP',
                'description': 'Add source IP to firewall block list',
                'action_type': 'automated',
                'automation_function': 'block_ip_firewall',
                'expected_outcome': 'Source IP blocked'
            },
            {
                'step_number': 5,
                'title': 'Review Account Policies',
                'description': 'Verify password policies and account lockout settings',
                'action_type': 'manual',
                'expected_outcome': 'Account policies meet security standards'
            }
        ]
    },
    {
        'playbook_id': 'PB-PRIV-001',
        'name': 'Privilege Escalation Response',
        'attack_type': 'privilege_escalation',
        'description': 'Critical response for privilege escalation attempts',
        'estimated_time_minutes': 25,
        'steps': [
            {
                'step_number': 1,
                'title': 'Identify Escalation Method',
                'description': 'Analyze logs to determine privilege escalation technique',
                'action_type': 'manual',
                'expected_outcome': 'Escalation method identified'
            },
            {
                'step_number': 2,
                'title': 'Check for Success',
                'description': 'Determine if privilege escalation was successful',
                'action_type': 'automated',
                'automation_function': 'check_privilege_escalation',
                'expected_outcome': 'Success status determined'
            },
            {
                'step_number': 3,
                'title': 'Revoke Elevated Privileges',
                'description': 'Remove any unauthorized elevated privileges',
                'action_type': 'automated',
                'automation_function': 'revoke_privileges',
                'expected_outcome': 'Unauthorized privileges removed'
            },
            {
                'step_number': 4,
                'title': 'Isolate Affected System',
                'description': 'Isolate system if escalation was successful',
                'action_type': 'automated',
                'automation_function': 'isolate_host',
                'expected_outcome': 'System isolated for investigation'
            },
            {
                'step_number': 5,
                'title': 'Patch Vulnerability',
                'description': 'Apply patches to close privilege escalation vulnerability',
                'action_type': 'manual',
                'expected_outcome': 'Vulnerability patched'
            }
        ]
    },
    {
        'playbook_id': 'PB-FILE-001',
        'name': 'File Integrity Violation Response',
        'attack_type': 'file_integrity',
        'description': 'Response procedure for file integrity monitoring alerts',
        'estimated_time_minutes': 20,
        'steps': [
            {
                'step_number': 1,
                'title': 'Review File Changes',
                'description': 'Examine which files were modified, added, or deleted',
                'action_type': 'manual',
                'expected_outcome': 'File changes documented'
            },
            {
                'step_number': 2,
                'title': 'Verify Authorization',
                'description': 'Check if file changes were authorized',
                'action_type': 'automated',
                'automation_function': 'verify_change_authorization',
                'expected_outcome': 'Authorization status determined'
            },
            {
                'step_number': 3,
                'title': 'Restore Original Files',
                'description': 'Restore files from backup if unauthorized changes detected',
                'action_type': 'automated',
                'automation_function': 'restore_from_backup',
                'expected_outcome': 'Original files restored'
            },
            {
                'step_number': 4,
                'title': 'Investigate Root Cause',
                'description': 'Determine how unauthorized changes occurred',
                'action_type': 'manual',
                'expected_outcome': 'Root cause identified'
            },
            {
                'step_number': 5,
                'title': 'Strengthen File Permissions',
                'description': 'Review and update file permissions to prevent future violations',
                'action_type': 'manual',
                'expected_outcome': 'File permissions hardened'
            }
        ]
    },
    {
        'playbook_id': 'PB-VULN-001',
        'name': 'Vulnerability Exploitation Response',
        'attack_type': 'vulnerability_exploit',
        'description': 'Response procedure for vulnerability exploitation attempts',
        'estimated_time_minutes': 30,
        'steps': [
            {
                'step_number': 1,
                'title': 'Identify Vulnerability',
                'description': 'Determine which vulnerability (CVE) was exploited',
                'action_type': 'manual',
                'expected_outcome': 'CVE identified'
            },
            {
                'step_number': 2,
                'title': 'Check Exploitation Success',
                'description': 'Determine if exploitation was successful',
                'action_type': 'automated',
                'automation_function': 'check_exploitation_success',
                'expected_outcome': 'Exploitation status determined'
            },
            {
                'step_number': 3,
                'title': 'Block Attack Source',
                'description': 'Block source IP at firewall/WAF',
                'action_type': 'automated',
                'automation_function': 'block_ip_firewall',
                'expected_outcome': 'Attack source blocked'
            },
            {
                'step_number': 4,
                'title': 'Apply Emergency Patch',
                'description': 'Apply security patch or workaround for vulnerability',
                'action_type': 'manual',
                'expected_outcome': 'Vulnerability patched'
            },
            {
                'step_number': 5,
                'title': 'Scan for Compromise',
                'description': 'Scan affected systems for indicators of compromise',
                'action_type': 'automated',
                'automation_function': 'scan_for_ioc',
                'expected_outcome': 'Compromise assessment complete'
            },
            {
                'step_number': 6,
                'title': 'Update Detection Rules',
                'description': 'Update IDS/IPS rules to detect similar exploitation attempts',
                'action_type': 'manual',
                'expected_outcome': 'Detection rules updated'
            }
        ]
    }
]


def seed_playbooks():
    """Seed playbook data into database"""
    db = get_db_session()
    
    try:
        logger.info("Seeding playbook data...")
        
        for playbook_data in PLAYBOOKS:
            # Check if playbook already exists
            existing = db.query(IncidentPlaybook).filter_by(
                playbook_id=playbook_data['playbook_id']
            ).first()
            
            if existing:
                logger.info(f"Playbook {playbook_data['playbook_id']} already exists, skipping")
                continue
            
            # Create new playbook
            playbook = IncidentPlaybook(
                playbook_id=playbook_data['playbook_id'],
                name=playbook_data['name'],
                attack_type=playbook_data['attack_type'],
                description=playbook_data['description'],
                steps=playbook_data['steps'],
                estimated_time_minutes=playbook_data['estimated_time_minutes'],
                is_active=True
            )
            
            db.add(playbook)
            logger.info(f"✓ Added playbook: {playbook_data['name']}")
        
        db.commit()
        logger.info(f"✓ Successfully seeded {len(PLAYBOOKS)} playbooks")
        
    except Exception as e:
        logger.error(f"Failed to seed playbooks: {e}")
        db.rollback()
        raise
    finally:
        db.close()


def main():
    """Main entry point for seeding data"""
    logger.info("Starting database seeding...")
    seed_playbooks()
    logger.info("✓ Database seeding complete")


if __name__ == '__main__':
    main()
