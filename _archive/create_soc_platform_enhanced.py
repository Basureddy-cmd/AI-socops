#!/usr/bin/env python3
"""
Create PostgreSQL database for SOC Platform Enhanced
"""
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import sys
import os

def create_database():
    """Create the PostgreSQL database and user"""
    try:
        # Connect to PostgreSQL as postgres user
        conn = psycopg2.connect(
            host="localhost",
            database="postgres",
            user="postgres",
            password="postgres"  # Default password, user should change if different
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        # Create user if not exists
        try:
            cursor.execute("CREATE USER soc_analyst WITH PASSWORD 'soc_secure_2026';")
            print("✓ Created user 'soc_analyst'")
        except psycopg2.errors.DuplicateObject:
            print("✓ User 'soc_analyst' already exists")
        
        # Create database if not exists
        try:
            cursor.execute("CREATE DATABASE soc_platform_enhanced OWNER soc_analyst;")
            print("✓ Created database 'soc_platform_enhanced'")
        except psycopg2.errors.DuplicateDatabase:
            print("✓ Database 'soc_platform_enhanced' already exists")
        
        # Grant privileges
        cursor.execute("GRANT ALL PRIVILEGES ON DATABASE soc_platform_enhanced TO soc_analyst;")
        print("✓ Granted privileges to soc_analyst")
        
        cursor.close()
        conn.close()
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating database: {e}")
        return False

def create_tables():
    """Create the required tables"""
    try:
        # Connect to the new database
        conn = psycopg2.connect(
            host="localhost",
            database="soc_platform_enhanced",
            user="soc_analyst",
            password="soc_secure_2026"
        )
        cursor = conn.cursor()
        
        # Create incidents_pg table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS incidents_pg (
                incident_id VARCHAR(50) PRIMARY KEY,
                title VARCHAR(500) NOT NULL,
                description TEXT,
                status VARCHAR(50) DEFAULT 'New',
                severity VARCHAR(20) DEFAULT 'Medium',
                priority VARCHAR(20) DEFAULT 'Medium',
                assigned_to VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                alert_count INTEGER DEFAULT 0,
                risk_score INTEGER DEFAULT 0,
                enhanced_risk_score INTEGER DEFAULT 0,
                attack_type VARCHAR(100),
                mitre_techniques TEXT[],
                source_ips TEXT,
                target_hosts TEXT,
                campaign_id VARCHAR(100),
                escalated BOOLEAN DEFAULT FALSE,
                tags TEXT[]
            );
        ''')
        
        # Create incident_alerts_pg table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS incident_alerts_pg (
                alert_id VARCHAR(50) PRIMARY KEY,
                incident_id VARCHAR(50) REFERENCES incidents_pg(incident_id),
                rule_id VARCHAR(100),
                rule_name VARCHAR(200),
                severity VARCHAR(20),
                timestamp TIMESTAMP,
                source_ip INET,
                target_host VARCHAR(100),
                raw_log TEXT,
                status VARCHAR(50) DEFAULT 'new',
                iocs JSONB,
                enrichment_data JSONB
            );
        ''')
        
        # Create threat_intelligence_cache table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS threat_intelligence_cache (
                indicator VARCHAR(100) PRIMARY KEY,
                indicator_type VARCHAR(20),
                reputation_score INTEGER,
                is_malicious BOOLEAN DEFAULT FALSE,
                is_suspicious BOOLEAN DEFAULT FALSE,
                threat_data JSONB,
                sources TEXT[],
                confidence FLOAT,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP
            );
        ''')
        
        # Create asset_inventory table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS asset_inventory (
                hostname VARCHAR(100) PRIMARY KEY,
                ip_address INET,
                os_type VARCHAR(50),
                os_version VARCHAR(50),
                criticality VARCHAR(20),
                owner VARCHAR(100),
                location VARCHAR(100),
                services TEXT[],
                vulnerabilities INTEGER DEFAULT 0,
                patch_level VARCHAR(50),
                last_scan DATE,
                risk_score INTEGER DEFAULT 0
            );
        ''')
        
        # Create response_actions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS response_actions (
                action_id SERIAL PRIMARY KEY,
                incident_id VARCHAR(50) REFERENCES incidents_pg(incident_id),
                action_type VARCHAR(50),
                target VARCHAR(100),
                description TEXT,
                status VARCHAR(50) DEFAULT 'Pending',
                executed_by VARCHAR(100),
                executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                result TEXT
            );
        ''')
        
        # Create incident_timeline_pg table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS incident_timeline_pg (
                timeline_id SERIAL PRIMARY KEY,
                incident_id VARCHAR(50) REFERENCES incidents_pg(incident_id),
                event_type VARCHAR(50),
                description TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                user_id VARCHAR(100)
            );
        ''')
        
        conn.commit()
        print("✓ Created all required tables")
        
        # Insert sample data
        insert_sample_data(cursor, conn)
        
        cursor.close()
        conn.close()
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        return False

def insert_sample_data(cursor, conn):
    """Insert sample data for testing"""
    try:
        # Insert sample incident
        cursor.execute('''
            INSERT INTO incidents_pg (
                incident_id, title, description, status, priority,
                alert_count, risk_score, enhanced_risk_score, attack_type,
                source_ips, target_hosts, mitre_techniques, tags, severity
            ) VALUES (
                'INC-2026-000001',
                'SSH Brute Force Attack Detected',
                'Multiple failed SSH login attempts detected from suspicious IP addresses',
                'New', 'High',
                5, 85, 92, 'brute_force_attack',
                '45.142.214.123,192.168.1.100',
                'web-server-01,db-server-02',
                'T1110,T1078',
                'ssh,brute-force,external', 8
            )
            ON CONFLICT (incident_id) DO UPDATE SET
                title = EXCLUDED.title,
                description = EXCLUDED.description,
                alert_count = EXCLUDED.alert_count;
        ''')
        
        # Insert sample alerts (severity: 1=Low, 5=Medium, 8=High, 10=Critical)
        sample_alerts = [
            ('ALERT-001', 'INC-2026-000001', 'SSH_BRUTE_FORCE', 'SSH Failed Login Attempt', 8, '2026-03-10 14:30:00', '45.142.214.123', 'web-server-01'),
            ('ALERT-002', 'INC-2026-000001', 'SSH_BRUTE_FORCE', 'SSH Failed Login Attempt', 8, '2026-03-10 14:31:00', '45.142.214.123', 'web-server-01'),
            ('ALERT-003', 'INC-2026-000001', 'SSH_BRUTE_FORCE', 'SSH Failed Login Attempt', 8, '2026-03-10 14:32:00', '45.142.214.123', 'db-server-02'),
            ('ALERT-004', 'INC-2026-000001', 'FIREWALL_BLOCK', 'Firewall Blocked Connection', 5, '2026-03-10 14:33:00', '45.142.214.123', 'web-server-01'),
            ('ALERT-005', 'INC-2026-000001', 'SSH_BRUTE_FORCE', 'SSH Failed Login Attempt', 8, '2026-03-10 14:34:00', '45.142.214.123', 'db-server-02')
        ]
        
        for alert in sample_alerts:
            cursor.execute('''
                INSERT INTO incident_alerts_pg (
                    alert_id, incident_id, rule_id, rule_name, severity, timestamp, source_ip, target_host, status
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'new')
            ''', alert)
        
        # Insert sample asset data
        sample_assets = [
            ('web-server-01', '192.168.1.10', 'Ubuntu', '22.04', 'High', 'DevOps Team', 'Data Center A', '["SSH (22)", "HTTP (80)", "HTTPS (443)"]', 3, 'Current', '2026-03-08', 75),
            ('db-server-02', '192.168.1.20', 'Ubuntu', '20.04', 'Critical', 'Database Team', 'Data Center A', '["SSH (22)", "MySQL (3306)"]', 1, 'Outdated', '2026-03-07', 85),
            ('workstation-01', '192.168.1.100', 'Windows', '10', 'Medium', 'IT Team', 'Office Floor 2', '["RDP (3389)", "SMB (445)"]', 2, 'Current', '2026-03-09', 60)
        ]
        
        for asset in sample_assets:
            cursor.execute('''
                INSERT INTO asset_inventory (
                    hostname, ip_address, os_type, os_version, criticality, owner, location, 
                    services, vulnerabilities, patch_level, last_scan, risk_score
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''', asset)
        
        # Insert sample threat intelligence
        cursor.execute('''
            INSERT INTO threat_intelligence_cache (
                indicator, indicator_type, reputation_score, is_malicious, is_suspicious,
                sources, confidence, expires_at
            ) VALUES (
                '45.142.214.123', 'ip', 10, TRUE, FALSE,
                ARRAY['VirusTotal', 'AbuseIPDB', 'AlienVault OTX'], 0.95,
                NOW() + INTERVAL '24 hours'
            )
        ''')
        
        conn.commit()
        print("✓ Inserted sample data")
        
    except Exception as e:
        print(f"❌ Error inserting sample data: {e}")

def main():
    """Main function"""
    print("🚀 Setting up PostgreSQL database for SOC Platform Enhanced...")
    print()
    
    # Step 1: Create database and user
    print("Step 1: Creating database and user...")
    if not create_database():
        sys.exit(1)
    print()
    
    # Step 2: Create tables
    print("Step 2: Creating tables and inserting sample data...")
    if not create_tables():
        sys.exit(1)
    print()
    
    print("✅ PostgreSQL setup complete!")
    print()
    print("Database Details:")
    print("  Host: localhost")
    print("  Database: soc_platform_enhanced")
    print("  User: soc_analyst")
    print("  Password: soc_secure_2026")
    print()
    print("You can now start the backend server with the PostgreSQL database.")

if __name__ == "__main__":
    main()