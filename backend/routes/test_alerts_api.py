"""
Test Alerts API
Provides endpoints for creating test alerts to verify system functionality
"""
from flask import Blueprint, jsonify, request
from datetime import datetime, timedelta
import random
import logging
from utils.api_response import ok, fail

logger = logging.getLogger(__name__)

test_alerts_bp = Blueprint('test_alerts', __name__, url_prefix='/api/test')

# Sample alert templates
ALERT_TEMPLATES = [
    {
        "rule_id": "5501",
        "rule_name": "Integrity checksum changed",
        "rule_level": 7,
        "description": "File integrity monitoring detected changes",
        "severity": "High",
        "mitre_id": "T1565.001",
        "mitre_tactics": ["Impact"]
    },
    {
        "rule_id": "5710", 
        "rule_name": "SSH authentication failure",
        "rule_level": 5,
        "description": "Failed SSH login attempt detected",
        "severity": "Medium",
        "mitre_id": "T1110.001",
        "mitre_tactics": ["Credential Access"]
    },
    {
        "rule_id": "80059",
        "rule_name": "Puppet Agent: Error",
        "rule_level": 4,
        "description": "Puppet configuration management error",
        "severity": "Low",
        "mitre_id": "",
        "mitre_tactics": []
    },
    {
        "rule_id": "5502",
        "rule_name": "File added to monitored directory",
        "rule_level": 6,
        "description": "New file detected in monitored path",
        "severity": "Medium",
        "mitre_id": "T1083",
        "mitre_tactics": ["Defense Evasion"]
    },
    {
        "rule_id": "5530",
        "rule_name": "Windows audit log changed",
        "rule_level": 8,
        "description": "Windows audit log modification detected",
        "severity": "High",
        "mitre_id": "T1562.001",
        "mitre_tactics": ["Defense Evasion"]
    }
]

# Sample source IPs, targets, and agents
SOURCE_IPS = ["192.168.1.100", "10.0.0.50", "172.16.0.10", "203.0.113.5", "198.51.100.10"]
TARGET_HOSTS = ["web-server-01", "db-server-01", "app-server-01", "mail-server-01", "file-server-01"]
AGENT_NAMES = ["socwazuh", "web-agent", "db-agent", "app-agent", "mail-agent"]

@test_alerts_bp.route('/create-alert', methods=['POST'])
def create_test_alert():
    """Create a single test alert"""
    try:
        data = request.get_json() or {}
        
        # Get template or use random
        template_id = data.get('template_id', random.randint(0, len(ALERT_TEMPLATES) - 1))
        template = ALERT_TEMPLATES[template_id]
        
        # Generate alert data
        alert = {
            "alert_id": f"WAZUH-{random.randint(1000, 9999)}-{random.randint(100, 999)}",
            "agent_id": f"{random.randint(0, 999):03d}",
            "agent_name": random.choice(AGENT_NAMES),
            "rule_id": template["rule_id"],
            "rule_name": template["rule_name"],
            "rule_level": template["rule_level"],
            "severity": template["severity"],
            "description": template["description"],
            "mitre_id": template["mitre_id"],
            "mitre_tactics": template["mitre_tactics"],
            "source_ip": data.get('source_ip', random.choice(SOURCE_IPS)),
            "target_host": data.get('target_host', random.choice(TARGET_HOSTS)),
            "target_user": data.get('target_user', random.choice(['root', 'admin', 'user', 'service'])),
            "full_log": data.get('full_log', f"Test alert log entry at {datetime.utcnow().isoformat()}"),
            "timestamp": data.get('timestamp', datetime.utcnow().isoformat()),
            "data": {},
            "groups": ["ossec", "syscheck"],
            "assigned_to": None,
            "status": "new",
            "fp_action": "none",
            "fp_confidence": 0.0,
            "fp_pattern_id": None,
            "fp_reason": "No matching patterns found",
            "linked_incident_id": None,
            "risk_band": "Low" if template["severity"] == "Low" else "Medium" if template["severity"] == "Medium" else "High",
            "risk_score": random.randint(10, 50),
            "noise_host_count": random.randint(0, 10),
            "noise_rule_count": random.randint(0, 5),
            "noise_signature_count": random.randint(0, 3)
        }
        
        return ok(
            data=alert,
            message=f"Test alert created: {alert['alert_id']}"
        )
        
    except Exception as e:
        logger.error(f"Error creating test alert: {e}")
        return fail(str(e), status_code=500)

@test_alerts_bp.route('/create-batch', methods=['POST'])
def create_test_alerts_batch():
    """Create multiple test alerts"""
    try:
        data = request.get_json() or {}
        count = data.get('count', 10)
        count = min(max(count, 1), 50)  # Limit between 1 and 50
        
        alerts = []
        for i in range(count):
            template = random.choice(ALERT_TEMPLATES)
            
            alert = {
                "alert_id": f"WAZUH-{random.randint(1000, 9999)}-{random.randint(100, 999)}",
                "agent_id": f"{random.randint(0, 999):03d}",
                "agent_name": random.choice(AGENT_NAMES),
                "rule_id": template["rule_id"],
                "rule_name": template["rule_name"],
                "rule_level": template["rule_level"],
                "severity": template["severity"],
                "description": template["description"],
                "mitre_id": template["mitre_id"],
                "mitre_tactics": template["mitre_tactics"],
                "source_ip": random.choice(SOURCE_IPS),
                "target_host": random.choice(TARGET_HOSTS),
                "target_user": random.choice(['root', 'admin', 'user', 'service']),
                "full_log": f"Test alert log entry {i+1} at {datetime.utcnow().isoformat()}",
                "timestamp": (datetime.utcnow() - timedelta(minutes=random.randint(0, 60))).isoformat(),
                "data": {},
                "groups": ["ossec", "syscheck"],
                "assigned_to": None,
                "status": "new",
                "fp_action": "none",
                "fp_confidence": 0.0,
                "fp_pattern_id": None,
                "fp_reason": "No matching patterns found",
                "linked_incident_id": None,
                "risk_band": "Low" if template["severity"] == "Low" else "Medium" if template["severity"] == "Medium" else "High",
                "risk_score": random.randint(10, 50),
                "noise_host_count": random.randint(0, 10),
                "noise_rule_count": random.randint(0, 5),
                "noise_signature_count": random.randint(0, 3)
            }
            alerts.append(alert)
        
        return ok(
            data={
                "alerts": alerts,
                "count": len(alerts),
                "created_at": datetime.utcnow().isoformat()
            },
            message=f"Created {len(alerts)} test alerts"
        )
        
    except Exception as e:
        logger.error(f"Error creating test alerts batch: {e}")
        return fail(str(e), status_code=500)

@test_alerts_bp.route('/scenarios', methods=['GET'])
def get_test_scenarios():
    """Get predefined test scenarios"""
    scenarios = {
        "brute_force": {
            "name": "SSH Brute Force Attack",
            "description": "Multiple failed SSH login attempts from same source",
            "count": 15,
            "template_id": 1,
            "source_ip": "192.168.1.100"
        },
        "file_integrity": {
            "name": "File Integrity Breach",
            "description": "Multiple file changes on critical servers",
            "count": 8,
            "template_id": 0,
            "target_host": "web-server-01"
        },
        "puppet_errors": {
            "name": "Configuration Management Issues",
            "description": "Puppet agent errors across multiple systems",
            "count": 12,
            "template_id": 2,
            "severity": "Low"
        },
        "lateral_movement": {
            "name": "Lateral Movement Detection",
            "description": "Suspicious activity across multiple hosts",
            "count": 20,
            "mixed_templates": True
        },
        "data_exfiltration": {
            "name": "Data Exfiltration Pattern",
            "description": "File additions and audit log changes",
            "count": 6,
            "template_id": 3,
            "severity": "High"
        }
    }
    
    return ok(
        data=scenarios,
        message="Available test scenarios"
    )

@test_alerts_bp.route('/create-scenario/<scenario_name>', methods=['POST'])
def create_test_scenario(scenario_name):
    """Create alerts based on a predefined scenario"""
    try:
        # Get scenarios
        scenarios_response = get_test_scenarios()
        scenarios = scenarios_response.get_json()['data']
        
        if scenario_name not in scenarios:
            return fail(f"Scenario '{scenario_name}' not found", status_code=404)
        
        scenario = scenarios[scenario_name]
        alerts = []
        
        for i in range(scenario['count']):
            if scenario.get('mixed_templates'):
                template = random.choice(ALERT_TEMPLATES)
            else:
                template = ALERT_TEMPLATES[scenario.get('template_id', 0)]
            
            alert = {
                "alert_id": f"WAZUH-{random.randint(1000, 9999)}-{random.randint(100, 999)}",
                "agent_id": f"{random.randint(0, 999):03d}",
                "agent_name": random.choice(AGENT_NAMES),
                "rule_id": template["rule_id"],
                "rule_name": template["rule_name"],
                "rule_level": template["rule_level"],
                "severity": scenario.get('severity', template["severity"]),
                "description": template["description"],
                "mitre_id": template["mitre_id"],
                "mitre_tactics": template["mitre_tactics"],
                "source_ip": scenario.get('source_ip', random.choice(SOURCE_IPS)),
                "target_host": scenario.get('target_host', random.choice(TARGET_HOSTS)),
                "target_user": random.choice(['root', 'admin', 'user', 'service']),
                "full_log": f"[{scenario_name}] Alert {i+1} at {datetime.utcnow().isoformat()}",
                "timestamp": (datetime.utcnow() - timedelta(minutes=random.randint(0, 120))).isoformat(),
                "data": {"scenario": scenario_name},
                "groups": ["ossec", "syscheck"],
                "assigned_to": None,
                "status": "new",
                "fp_action": "none",
                "fp_confidence": 0.0,
                "fp_pattern_id": None,
                "fp_reason": "No matching patterns found",
                "linked_incident_id": None,
                "risk_band": "Low" if scenario.get('severity', template["severity"]) == "Low" else "Medium" if scenario.get('severity', template["severity"]) == "Medium" else "High",
                "risk_score": random.randint(10, 50),
                "noise_host_count": random.randint(0, 10),
                "noise_rule_count": random.randint(0, 5),
                "noise_signature_count": random.randint(0, 3)
            }
            alerts.append(alert)
        
        return ok(
        data={
            "alerts": alerts,
            "scenario": scenario,
            "count": len(alerts),
            "created_at": datetime.utcnow().isoformat()
        },
        message=f"Created scenario '{scenario_name}' with {len(alerts)} alerts"
    )
        
    except Exception as e:
        logger.error(f"Error creating test scenario '{scenario_name}': {e}")
        return fail(str(e), status_code=500)

@test_alerts_bp.route('/status', methods=['GET'])
def get_test_status():
    """Get current test alert status"""
    return ok(
        data={
            "available_templates": len(ALERT_TEMPLATES),
            "available_scenarios": 5,
            "system_ready": True,
            "timestamp": datetime.utcnow().isoformat()
        },
        message="Test alert system ready"
    )
