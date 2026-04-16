#!/usr/bin/env python3
"""
Create demo security data for RAG testing
"""
import json
from datetime import datetime, timedelta

def create_demo_alerts():
    """Create demo security alerts"""
    alerts = [
        {
            "id": "alert_001",
            "rule": {
                "id": 5501,
                "level": 12,
                "description": "SSH brute force attack detected"
            },
            "agent": {
                "id": "001",
                "name": "web-server-01"
            },
            "timestamp": (datetime.now() - timedelta(hours=2)).isoformat(),
            "full_log": "User root failed to login via SSH from IP 192.168.1.100. Multiple failed attempts detected.",
            "data": {
                "srcip": "192.168.1.100",
                "user": "root",
                "authentication_method": "ssh"
            }
        },
        {
            "id": "alert_002",
            "rule": {
                "id": 5502,
                "level": 8,
                "description": "Suspicious web activity detected"
            },
            "agent": {
                "id": "002",
                "name": "web-server-02"
            },
            "timestamp": (datetime.now() - timedelta(hours=1)).isoformat(),
            "full_log": "Web server detected multiple requests from suspicious IP 10.0.0.50 with unusual user agent patterns.",
            "data": {
                "srcip": "10.0.0.50",
                "url": "/admin/login",
                "user_agent": "sqlmap/1.0"
            }
        },
        {
            "id": "alert_003",
            "rule": {
                "id": 5503,
                "level": 15,
                "description": "Malware detection alert"
            },
            "agent": {
                "id": "003",
                "name": "workstation-01"
            },
            "timestamp": (datetime.now() - timedelta(minutes=30)).isoformat(),
            "full_log": "Antivirus detected suspicious file activity: C:\\temp\\malware.exe with signature known to be associated with APT group.",
            "data": {
                "file": "C:\\temp\\malware.exe",
                "hash": "a1b2c3d4e5f6",
                "threat_level": "critical"
            }
        },
        {
            "id": "alert_004",
            "rule": {
                "id": 5504,
                "level": 10,
                "description": "Privilege escalation attempt"
            },
            "agent": {
                "id": "004",
                "name": "database-server-01"
            },
            "timestamp": (datetime.now() - timedelta(minutes=15)).isoformat(),
            "full_log": "User admin attempted to escalate privileges using sudo command on database server.",
            "data": {
                "user": "admin",
                "command": "sudo su -",
                "srcip": "192.168.1.25"
            }
        },
        {
            "id": "alert_005",
            "rule": {
                "id": 5505,
                "level": 7,
                "description": "File integrity monitoring alert"
            },
            "agent": {
                "id": "005",
                "name": "file-server-01"
            },
            "timestamp": (datetime.now() - timedelta(minutes=45)).isoformat(),
            "full_log": "Critical system file /etc/passwd was modified by unauthorized user.",
            "data": {
                "file": "/etc/passwd",
                "user": "unknown",
                "action": "modify"
            }
        }
    ]
    
    return alerts

def create_demo_incidents():
    """Create demo incidents from correlated alerts"""
    incidents = [
        {
            "id": "incident_001",
            "attack_type": "ssh_brute_force",
            "confidence_score": 85,
            "risk_score": 75,
            "source_ips": ["192.168.1.100"],
            "target_hosts": ["web-server-01"],
            "users": ["root"],
            "timeline": [
                {
                    "timestamp": (datetime.now() - timedelta(hours=2)).isoformat(),
                    "event_type": "attack_detected",
                    "description": "SSH brute force attack initiated",
                    "severity": "high"
                },
                {
                    "timestamp": (datetime.now() - timedelta(hours=1, minutes=45)).isoformat(),
                    "event_type": "attack_progression",
                    "description": "Multiple failed login attempts",
                    "severity": "high"
                }
            ],
            "mitre_techniques": ["T1110.001", "T1021.002"],
            "attack_pattern": "credential_access",
            "created_at": (datetime.now() - timedelta(hours=2)).isoformat()
        },
        {
            "id": "incident_002",
            "attack_type": "web_attack",
            "confidence_score": 70,
            "risk_score": 60,
            "source_ips": ["10.0.0.50"],
            "target_hosts": ["web-server-02"],
            "users": ["unknown"],
            "timeline": [
                {
                    "timestamp": (datetime.now() - timedelta(hours=1)).isoformat(),
                    "event_type": "reconnaissance",
                    "description": "Suspicious web scanning activity",
                    "severity": "medium"
                }
            ],
            "mitre_techniques": ["T1190", "T1590.003"],
            "attack_pattern": "initial_access",
            "created_at": (datetime.now() - timedelta(hours=1)).isoformat()
        }
    ]
    
    return incidents

def save_demo_data():
    """Save demo data to files"""
    alerts = create_demo_alerts()
    incidents = create_demo_incidents()
    
    # Save alerts
    with open('demo_alerts.json', 'w') as f:
        json.dump(alerts, f, indent=2)
    print(f"✅ Saved {len(alerts)} demo alerts to demo_alerts.json")
    
    # Save incidents
    with open('demo_incidents.json', 'w') as f:
        json.dump(incidents, f, indent=2)
    print(f"✅ Saved {len(incidents)} demo incidents to demo_incidents.json")
    
    # Create a simple text file for RAG ingestion
    with open('demo_security_data.txt', 'w') as f:
        f.write("SOC Security Incident Analysis\n\n")
        f.write("Recent Security Events:\n")
        for alert in alerts:
            f.write(f"- {alert['rule']['description']}: {alert['full_log']}\n")
        f.write(f"\nIncident Analysis:\n")
        for incident in incidents:
            f.write(f"- {incident['attack_type'].replace('_', ' ').title()}: Confidence {incident['confidence_score']}%, Risk Score {incident['risk_score']}\n")
            f.write(f"  MITRE Techniques: {', '.join(incident['mitre_techniques'])}\n")
            f.write(f"  Pattern: {incident['attack_pattern'].replace('_', ' ').title()}\n")
    
    print(f"✅ Created demo_security_data.txt for RAG ingestion")

if __name__ == "__main__":
    print("🚀 Creating demo security data for RAG testing...")
    save_demo_data()
    print("\n🎯 Next steps:")
    print("1. Update your RAG server to use demo data")
    print("2. Test RAG ingestion with demo data")
    print("3. Test AI queries with the demo data")
    print("4. Once working, update to use real Wazuh data")
