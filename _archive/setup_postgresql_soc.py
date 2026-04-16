#!/usr/bin/env python3
"""
PostgreSQL SOC Database Setup
Creates a new PostgreSQL database for the enhanced SOC platform
"""
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import sys
import os

def create_database():
    """Create the SOC database and user"""
    try:
        # Connect to PostgreSQL as postgres user
        conn = psycopg2.connect(
            host="localhost",
            database="postgres",
            user="postgres",
            password=""  # Assuming no password for local development
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        # Create database
        database_name = "soc_platform_enhanced"
        print(f"🔧 Creating database: {database_name}")
        
        try:
            cursor.execute(f"CREATE DATABASE {database_name}")
            print(f"✅ Database '{database_name}' created successfully")
        except psycopg2.errors.DuplicateDatabase:
            print(f"ℹ️  Database '{database_name}' already exists")
        
        # Create user
        username = "soc_analyst"
        password = "soc_secure_2026"
        
        try:
            cursor.execute(f"CREATE USER {username} WITH PASSWORD '{password}'")
            print(f"✅ User '{username}' created successfully")
        except psycopg2.errors.DuplicateObject:
            print(f"ℹ️  User '{username}' already exists")
        
        # Grant privileges
        cursor.execute(f"GRANT ALL PRIVILEGES ON DATABASE {database_name} TO {username}")
        cursor.execute(f"ALTER USER {username} CREATEDB")
        cursor.execute(f"GRANT ALL ON SCHEMA public TO {username}")
        cursor.execute(f"GRANT CREATE ON SCHEMA public TO {username}")
        print(f"✅ Privileges granted to '{username}'")
        
        cursor.close()
        conn.close()
        
        return database_name, username, password
        
    except Exception as e:
        print(f"❌ Error creating database: {e}")
        return None, None, None

def create_tables(database_name, username, password):
    """Create SOC platform tables"""
    try:
        # Connect to the new database
        conn = psycopg2.connect(
            host="localhost",
            database=database_name,
            user=username,
            password=password
        )
        cursor = conn.cursor()
        
        print(f"🔧 Creating tables in {database_name}...")
        
        # Enhanced incidents table (PostgreSQL version)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS incidents_pg (
                incident_id VARCHAR(50) PRIMARY KEY,
                title VARCHAR(500) NOT NULL,
                description TEXT,
                status VARCHAR(50) DEFAULT 'Open',
                severity INTEGER DEFAULT 5,
                priority VARCHAR(20) DEFAULT 'Medium',
                assigned_to VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                resolved_at TIMESTAMP,
                alert_count INTEGER DEFAULT 0,
                risk_score INTEGER DEFAULT 50,
                enhanced_risk_score INTEGER DEFAULT 50,
                attack_type VARCHAR(100),
                mitre_techniques TEXT,
                source_ips TEXT,
                target_hosts TEXT,
                campaign_id VARCHAR(100),
                false_positive BOOLEAN DEFAULT FALSE,
                escalated BOOLEAN DEFAULT FALSE,
                tags TEXT,
                threat_intel_data JSONB,
                asset_context JSONB,
                correlation_confidence FLOAT DEFAULT 0.0
            )
        ''')
        
        # Enhanced alerts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS incident_alerts_pg (
                id SERIAL PRIMARY KEY,
                incident_id VARCHAR(50),
                alert_id VARCHAR(100),
                rule_id VARCHAR(50),
                rule_name VARCHAR(200),
                severity INTEGER,
                timestamp TIMESTAMP,
                source_ip INET,
                target_host VARCHAR(100),
                raw_log TEXT,
                status VARCHAR(50) DEFAULT 'New',
                assigned_to VARCHAR(100),
                iocs JSONB,
                threat_intel JSONB,
                enrichment_data JSONB,
                FOREIGN KEY (incident_id) REFERENCES incidents_pg (incident_id)
            )
        ''')
        
        # Threat intelligence cache
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS threat_intelligence_cache (
                id SERIAL PRIMARY KEY,
                indicator VARCHAR(255) UNIQUE,
                indicator_type VARCHAR(20),
                reputation_score INTEGER,
                is_malicious BOOLEAN DEFAULT FALSE,
                is_suspicious BOOLEAN DEFAULT FALSE,
                threat_data JSONB,
                sources TEXT[],
                confidence FLOAT DEFAULT 0.0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Asset inventory
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS asset_inventory (
                id SERIAL PRIMARY KEY,
                hostname VARCHAR(100) UNIQUE,
                ip_address INET,
                os_type VARCHAR(50),
                os_version VARCHAR(100),
                criticality VARCHAR(20) DEFAULT 'Medium',
                owner VARCHAR(100),
                location VARCHAR(100),
                services JSONB,
                vulnerabilities INTEGER DEFAULT 0,
                patch_level VARCHAR(50),
                last_scan TIMESTAMP,
                risk_score INTEGER DEFAULT 50,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Attack campaigns
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS attack_campaigns (
                id SERIAL PRIMARY KEY,
                campaign_id VARCHAR(100) UNIQUE,
                name VARCHAR(200),
                description TEXT,
                attack_type VARCHAR(100),
                source_ips TEXT[],
                target_hosts TEXT[],
                mitre_techniques TEXT[],
                start_time TIMESTAMP,
                end_time TIMESTAMP,
                incident_count INTEGER DEFAULT 0,
                alert_count INTEGER DEFAULT 0,
                confidence FLOAT DEFAULT 0.0,
                status VARCHAR(50) DEFAULT 'Active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Response actions log
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS response_actions (
                id SERIAL PRIMARY KEY,
                incident_id VARCHAR(50),
                action_type VARCHAR(100),
                target VARCHAR(200),
                description TEXT,
                status VARCHAR(50) DEFAULT 'Pending',
                executed_by VARCHAR(100),
                executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                result TEXT,
                FOREIGN KEY (incident_id) REFERENCES incidents_pg (incident_id)
            )
        ''')
        
        # Enhanced timeline
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS incident_timeline_pg (
                id SERIAL PRIMARY KEY,
                incident_id VARCHAR(50),
                event_type VARCHAR(100),
                description TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                user_id VARCHAR(100),
                metadata JSONB,
                FOREIGN KEY (incident_id) REFERENCES incidents_pg (incident_id)
            )
        ''')
        
        # Create indexes for performance
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_incidents_status ON incidents_pg (status)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_incidents_severity ON incidents_pg (severity)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_incidents_created ON incidents_pg (created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_alerts_incident ON incident_alerts_pg (incident_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_alerts_timestamp ON incident_alerts_pg (timestamp)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_alerts_source_ip ON incident_alerts_pg (source_ip)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_threat_intel_indicator ON threat_intelligence_cache (indicator)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_assets_hostname ON asset_inventory (hostname)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_campaigns_status ON attack_campaigns (status)')
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print(f"✅ All tables created successfully in {database_name}")
        return True
        
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        return False

def insert_sample_data(database_name, username, password):
    """Insert sample SOC data"""
    try:
        conn = psycopg2.connect(
            host="localhost",
            database=database_name,
            user=username,
            password=password
        )
        cursor = conn.cursor()
        
        print("🔧 Inserting sample SOC data...")
        
        # Sample incidents
        incidents = [
            ('INC-2026-PG-001', 'Advanced Persistent Threat Detected', 'Multi-stage attack campaign targeting critical infrastructure', 'Open', 14, 'Critical', None, '2026-03-10 10:00:00', 25, 95, 88, 'apt_campaign', 'T1566.001,T1059.001,T1055', '45.142.212.61,185.220.101.32', 'dc-server-01,web-app-prod', None, False, True, 'apt,targeted,critical'),
            ('INC-2026-PG-002', 'Ransomware Deployment Attempt', 'Ransomware payload detected on multiple endpoints', 'In Progress', 15, 'Critical', 'senior-analyst@company.com', '2026-03-10 11:30:00', 12, 98, 92, 'ransomware', 'T1486,T1490,T1083', '192.168.100.50', 'workstation-05,workstation-12', 'CAMP-2026-001', False, True, 'ransomware,malware,critical'),
            ('INC-2026-PG-003', 'Data Exfiltration Detected', 'Unusual data transfer patterns to external servers', 'Open', 12, 'High', 'analyst@company.com', '2026-03-10 12:15:00', 8, 85, 78, 'data_exfiltration', 'T1041,T1020', '203.0.113.45', 'file-server-01', None, False, False, 'exfiltration,data-loss'),
            ('INC-2026-PG-004', 'Privilege Escalation Campaign', 'Coordinated privilege escalation across multiple systems', 'Resolved', 11, 'High', 'senior-analyst@company.com', '2026-03-09 14:20:00', 15, 82, 75, 'privilege_escalation', 'T1068,T1548.002', '10.0.0.100', 'linux-server-03,linux-server-07', 'CAMP-2026-002', False, False, 'privilege-escalation,resolved'),
            ('INC-2026-PG-005', 'Lateral Movement Detection', 'Attacker moving laterally through network infrastructure', 'Open', 10, 'Medium', None, '2026-03-10 13:45:00', 6, 70, 65, 'lateral_movement', 'T1021.001,T1570', '172.16.0.50', 'workstation-08,server-backup', None, False, False, 'lateral-movement,network')
        ]
        
        for incident in incidents:
            cursor.execute('''
                INSERT INTO incidents_pg 
                (incident_id, title, description, status, severity, priority, assigned_to, created_at, 
                 alert_count, risk_score, enhanced_risk_score, attack_type, mitre_techniques, 
                 source_ips, target_hosts, campaign_id, false_positive, escalated, tags)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (incident_id) DO NOTHING
            ''', incident)
        
        # Sample alerts
        alerts = [
            ('INC-2026-PG-001', 'ALERT-PG-001', '31151', 'Web application attack detected', 14, '2026-03-10 10:00:00', '45.142.212.61', 'web-app-prod', 'New'),
            ('INC-2026-PG-001', 'ALERT-PG-002', '31151', 'SQL injection attempt', 14, '2026-03-10 10:02:00', '45.142.212.61', 'web-app-prod', 'Investigating'),
            ('INC-2026-PG-002', 'ALERT-PG-003', '92000', 'Ransomware signature detected', 15, '2026-03-10 11:30:00', '192.168.100.50', 'workstation-05', 'New'),
            ('INC-2026-PG-003', 'ALERT-PG-004', '40301', 'Large data transfer detected', 12, '2026-03-10 12:15:00', '203.0.113.45', 'file-server-01', 'New'),
            ('INC-2026-PG-005', 'ALERT-PG-005', '5715', 'Lateral movement via RDP', 10, '2026-03-10 13:45:00', '172.16.0.50', 'workstation-08', 'New')
        ]
        
        for alert in alerts:
            cursor.execute('''
                INSERT INTO incident_alerts_pg 
                (incident_id, alert_id, rule_id, rule_name, severity, timestamp, source_ip, target_host, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT DO NOTHING
            ''', alert)
        
        # Sample asset inventory
        assets = [
            ('web-app-prod', '192.168.1.10', 'Linux', 'Ubuntu 22.04 LTS', 'Critical', 'DevOps Team', 'Data Center A', '["HTTP (80)", "HTTPS (443)", "SSH (22)"]', 2, 'Current', '2026-03-08 10:00:00', 85),
            ('dc-server-01', '192.168.1.5', 'Windows', 'Windows Server 2022', 'Critical', 'IT Infrastructure', 'Data Center A', '["AD (389)", "LDAP (636)", "RDP (3389)"]', 0, 'Current', '2026-03-08 10:00:00', 90),
            ('file-server-01', '192.168.1.20', 'Linux', 'CentOS 8', 'High', 'Data Management', 'Data Center B', '["SMB (445)", "NFS (2049)", "SSH (22)"]', 1, 'Current', '2026-03-08 10:00:00', 75),
            ('workstation-05', '192.168.100.50', 'Windows', 'Windows 11 Pro', 'Medium', 'Finance Team', 'Office Floor 2', '["RDP (3389)"]', 3, 'Outdated', '2026-03-05 10:00:00', 60),
            ('linux-server-03', '10.0.0.100', 'Linux', 'RHEL 9', 'High', 'Development Team', 'Data Center A', '["SSH (22)", "HTTP (8080)"]', 1, 'Current', '2026-03-08 10:00:00', 70)
        ]
        
        for asset in assets:
            cursor.execute('''
                INSERT INTO asset_inventory 
                (hostname, ip_address, os_type, os_version, criticality, owner, location, services, vulnerabilities, patch_level, last_scan, risk_score)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (hostname) DO NOTHING
            ''', asset)
        
        # Sample attack campaigns
        campaigns = [
            ('CAMP-2026-001', 'Operation Shadow Strike', 'Coordinated ransomware campaign targeting financial sector', 'ransomware', ['192.168.100.50', '192.168.100.51'], ['workstation-05', 'workstation-12'], ['T1486', 'T1490'], '2026-03-10 11:00:00', None, 2, 12, 0.85, 'Active'),
            ('CAMP-2026-002', 'Linux Privilege Escalation', 'Systematic privilege escalation across Linux infrastructure', 'privilege_escalation', ['10.0.0.100'], ['linux-server-03', 'linux-server-07'], ['T1068', 'T1548.002'], '2026-03-09 14:00:00', '2026-03-09 18:00:00', 1, 15, 0.92, 'Resolved')
        ]
        
        for campaign in campaigns:
            cursor.execute('''
                INSERT INTO attack_campaigns 
                (campaign_id, name, description, attack_type, source_ips, target_hosts, mitre_techniques, start_time, end_time, incident_count, alert_count, confidence, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (campaign_id) DO NOTHING
            ''', campaign)
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print("✅ Sample data inserted successfully")
        return True
        
    except Exception as e:
        print(f"❌ Error inserting sample data: {e}")
        return False

def update_env_file(database_name, username, password):
    """Update .env file with PostgreSQL connection details"""
    try:
        env_content = f"""# Threat Intelligence API Keys
ABUSEIPDB_API_KEY=db3dd73bc2ab7e1fcee8f721272c60064215122ca85b071026869ed6c62d231ae911a2e0e8654bb5
VIRUSTOTAL_API_KEY=3e2571330432de722176561c5e4a15ec505bd524f3de5063bfc7879a8a1fc28b
OTX_API_KEY=8edd1af07d5539e577b42bae5c30205c5d44a88126c098f62597e6a857e9a6d9

# Redis Configuration (optional)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# PostgreSQL Configuration
DATABASE_URL=postgresql://{username}:{password}@localhost:5432/{database_name}
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB={database_name}
POSTGRES_USER={username}
POSTGRES_PASSWORD={password}
"""
        
        with open('.env', 'w') as f:
            f.write(env_content)
        
        print("✅ .env file updated with PostgreSQL configuration")
        return True
        
    except Exception as e:
        print(f"❌ Error updating .env file: {e}")
        return False

def main():
    """Main setup function"""
    print("🚀 PostgreSQL SOC Platform Setup")
    print("=" * 50)
    
    # Create database and user
    database_name, username, password = create_database()
    if not database_name:
        print("❌ Failed to create database. Exiting.")
        sys.exit(1)
    
    # Create tables
    if not create_tables(database_name, username, password):
        print("❌ Failed to create tables. Exiting.")
        sys.exit(1)
    
    # Insert sample data
    if not insert_sample_data(database_name, username, password):
        print("❌ Failed to insert sample data. Exiting.")
        sys.exit(1)
    
    # Update .env file
    if not update_env_file(database_name, username, password):
        print("❌ Failed to update .env file. Exiting.")
        sys.exit(1)
    
    print("\n🎉 PostgreSQL SOC Platform Setup Complete!")
    print("=" * 50)
    print(f"📊 Database: {database_name}")
    print(f"👤 User: {username}")
    print(f"🔑 Password: {password}")
    print(f"🌐 Connection: postgresql://{username}:{password}@localhost:5432/{database_name}")
    print("\n✅ Your SOC platform now uses enterprise PostgreSQL!")
    print("🔄 Restart your backend to use the new database configuration")

if __name__ == '__main__':
    main()