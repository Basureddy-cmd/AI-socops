#!/usr/bin/env python3
"""
Create Test Incidents
Sets up SQLite database and creates test incidents for demonstration
"""
import sqlite3
import json
from datetime import datetime, timedelta

def create_database_tables():
    """Create the necessary tables"""
    conn = sqlite3.connect('backend/soc_intelligence.db')
    cursor = conn.cursor()
    
    # Create incidents table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS incidents (
            incident_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'Open',
            severity INTEGER DEFAULT 5,
            priority TEXT DEFAULT 'Medium',
            assigned_to TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP,
            alert_count INTEGER DEFAULT 0,
            risk_score INTEGER DEFAULT 50,
            attack_type TEXT,
            mitre_techniques TEXT,
            source_ips TEXT,
            target_hosts TEXT,
            campaign_id TEXT,
            false_positive BOOLEAN DEFAULT FALSE,
            escalated BOOLEAN DEFAULT FALSE,
            tags TEXT
        )
    ''')
    
    # Create incident_alerts table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS incident_alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            incident_id TEXT,
            alert_id TEXT,
            rule_id TEXT,
            rule_name TEXT,
            severity INTEGER,
            timestamp TIMESTAMP,
            source_ip TEXT,
            target_host TEXT,
            raw_log TEXT,
            status TEXT DEFAULT 'New',
            assigned_to TEXT,
            FOREIGN KEY (incident_id) REFERENCES incidents (incident_id)
        )
    ''')
    
    # Create incident_timeline table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS incident_timeline (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            incident_id TEXT,
            event_type TEXT,
            description TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            user_id TEXT,
            FOREIGN KEY (incident_id) REFERENCES incidents (incident_id)
        )
    ''')
    
    # Create time_window_configs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS time_window_configs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rule_id TEXT,
            time_window_minutes INTEGER DEFAULT 60,
            max_alerts INTEGER DEFAULT 10,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create false_positive_patterns table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS false_positive_patterns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pattern_hash TEXT UNIQUE,
            rule_id TEXT,
            source_ip TEXT,
            target_host TEXT,
            pattern_data TEXT,
            confidence_score REAL DEFAULT 0.0,
            confirmation_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP,
            is_active BOOLEAN DEFAULT TRUE
        )
    ''')
    
    conn.commit()
    conn.close()
    print("✅ Database tables created successfully")

def create_test_incidents():
    """Create test incidents for demonstration"""
    conn = sqlite3.connect('backend/soc_intelligence.db')
    cursor = conn.cursor()
    
    # Test incidents data
    incidents = [
        {
            'incident_id': 'INC-2026-000001',
            'title': 'SSH Brute Force Attack Detected',
            'description': 'Multiple failed SSH authentication attempts from external IP',
            'status': 'Open',
            'severity': 11,
            'priority': 'High',
            'attack_type': 'ssh_brute_force',
            'risk_score': 85,
            'alert_count': 15,
            'source_ips': '45.142.212.61,185.220.101.32',
            'target_hosts': 'web-server-01,db-server-02',
            'mitre_techniques': 'T1110.001,T1078',
            'created_at': (datetime.now() - timedelta(hours=2)).isoformat()
        },
        {
            'incident_id': 'INC-2026-000002', 
            'title': 'Web Application Attack',
            'description': 'SQL injection attempts detected on web application',
            'status': 'In Progress',
            'severity': 12,
            'priority': 'Critical',
            'attack_type': 'web_attack',
            'risk_score': 92,
            'alert_count': 8,
            'source_ips': '192.168.1.100,10.0.0.50',
            'target_hosts': 'web-app-01',
            'mitre_techniques': 'T1190,T1059',
            'assigned_to': 'analyst@company.com',
            'created_at': (datetime.now() - timedelta(hours=1)).isoformat()
        },
        {
            'incident_id': 'INC-2026-000003',
            'title': 'Malware Detection',
            'description': 'Suspicious file execution detected on endpoint',
            'status': 'Open',
            'severity': 13,
            'priority': 'Critical',
            'attack_type': 'malware_detection',
            'risk_score': 95,
            'alert_count': 3,
            'source_ips': 'N/A',
            'target_hosts': 'workstation-05',
            'mitre_techniques': 'T1204.002,T1055',
            'created_at': (datetime.now() - timedelta(minutes=30)).isoformat()
        },
        {
            'incident_id': 'INC-2026-000004',
            'title': 'Privilege Escalation Attempt',
            'description': 'Unauthorized sudo access attempts detected',
            'status': 'Resolved',
            'severity': 10,
            'priority': 'Medium',
            'attack_type': 'privilege_escalation',
            'risk_score': 75,
            'alert_count': 5,
            'source_ips': '192.168.1.200',
            'target_hosts': 'linux-server-03',
            'mitre_techniques': 'T1068,T1548',
            'assigned_to': 'senior-analyst@company.com',
            'created_at': (datetime.now() - timedelta(days=1)).isoformat(),
            'resolved_at': (datetime.now() - timedelta(hours=6)).isoformat()
        },
        {
            'incident_id': 'INC-2026-000005',
            'title': 'Network Reconnaissance',
            'description': 'Port scanning activity detected from external source',
            'status': 'Open',
            'severity': 8,
            'priority': 'Low',
            'attack_type': 'reconnaissance',
            'risk_score': 45,
            'alert_count': 12,
            'source_ips': '203.0.113.45',
            'target_hosts': 'firewall-01,web-server-01',
            'mitre_techniques': 'T1046,T1595',
            'created_at': (datetime.now() - timedelta(hours=4)).isoformat()
        }
    ]
    
    # Insert incidents
    for incident in incidents:
        cursor.execute('''
            INSERT OR REPLACE INTO incidents 
            (incident_id, title, description, status, severity, priority, attack_type, 
             risk_score, alert_count, source_ips, target_hosts, mitre_techniques, 
             assigned_to, created_at, resolved_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            incident['incident_id'],
            incident['title'],
            incident['description'],
            incident['status'],
            incident['severity'],
            incident['priority'],
            incident['attack_type'],
            incident['risk_score'],
            incident['alert_count'],
            incident['source_ips'],
            incident['target_hosts'],
            incident['mitre_techniques'],
            incident.get('assigned_to'),
            incident['created_at'],
            incident.get('resolved_at')
        ))
    
    # Create sample alerts for the first incident
    alerts = [
        {
            'incident_id': 'INC-2026-000001',
            'alert_id': 'ALERT-001',
            'rule_id': '5710',
            'rule_name': 'SSH authentication failed',
            'severity': 11,
            'timestamp': (datetime.now() - timedelta(hours=2)).isoformat(),
            'source_ip': '45.142.212.61',
            'target_host': 'web-server-01',
            'status': 'New'
        },
        {
            'incident_id': 'INC-2026-000001',
            'alert_id': 'ALERT-002',
            'rule_id': '5710',
            'rule_name': 'SSH authentication failed',
            'severity': 11,
            'timestamp': (datetime.now() - timedelta(hours=2, minutes=5)).isoformat(),
            'source_ip': '45.142.212.61',
            'target_host': 'web-server-01',
            'status': 'New'
        },
        {
            'incident_id': 'INC-2026-000001',
            'alert_id': 'ALERT-003',
            'rule_id': '5710',
            'rule_name': 'SSH authentication failed',
            'severity': 11,
            'timestamp': (datetime.now() - timedelta(hours=1, minutes=45)).isoformat(),
            'source_ip': '185.220.101.32',
            'target_host': 'db-server-02',
            'status': 'Investigating'
        }
    ]
    
    for alert in alerts:
        cursor.execute('''
            INSERT OR REPLACE INTO incident_alerts
            (incident_id, alert_id, rule_id, rule_name, severity, timestamp, 
             source_ip, target_host, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            alert['incident_id'],
            alert['alert_id'],
            alert['rule_id'],
            alert['rule_name'],
            alert['severity'],
            alert['timestamp'],
            alert['source_ip'],
            alert['target_host'],
            alert['status']
        ))
    
    # Create timeline entries
    timeline_entries = [
        {
            'incident_id': 'INC-2026-000001',
            'event_type': 'created',
            'description': 'Incident created automatically by correlation engine',
            'timestamp': (datetime.now() - timedelta(hours=2)).isoformat(),
            'user_id': 'system'
        },
        {
            'incident_id': 'INC-2026-000001',
            'event_type': 'alert_added',
            'description': 'New SSH authentication failure alert added',
            'timestamp': (datetime.now() - timedelta(hours=1, minutes=45)).isoformat(),
            'user_id': 'system'
        }
    ]
    
    for entry in timeline_entries:
        cursor.execute('''
            INSERT INTO incident_timeline
            (incident_id, event_type, description, timestamp, user_id)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            entry['incident_id'],
            entry['event_type'],
            entry['description'],
            entry['timestamp'],
            entry['user_id']
        ))
    
    conn.commit()
    conn.close()
    print(f"✅ Created {len(incidents)} test incidents with alerts and timeline")

def main():
    """Main function"""
    print("🚀 Creating Test Incidents for SOC Platform")
    print("=" * 50)
    
    # Create database tables
    create_database_tables()
    
    # Create test incidents
    create_test_incidents()
    
    # Verify creation
    conn = sqlite3.connect('backend/soc_intelligence.db')
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) FROM incidents')
    incident_count = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM incident_alerts')
    alert_count = cursor.fetchone()[0]
    
    conn.close()
    
    print(f"\n📊 Database Summary:")
    print(f"  - Incidents: {incident_count}")
    print(f"  - Alerts: {alert_count}")
    print(f"\n✅ Test data creation complete!")
    print(f"🌐 Refresh your browser to see the new incidents")

if __name__ == '__main__':
    main()