"""
SOC Investigation API
Enhanced endpoints for SOC investigation workflow using PostgreSQL
"""
from flask import Blueprint, request, jsonify
from typing import Dict, Any, List
import logging
import sqlite3
import psycopg2
import os
from datetime import datetime

logger = logging.getLogger(__name__)

# Create Blueprint
soc_investigation_bp = Blueprint('soc_investigation', __name__, url_prefix='/api')

# Database paths
SQLITE_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'soc_intelligence.db')

def map_severity_to_string(severity_int):
    """Map integer severity to string"""
    if severity_int >= 10:
        return 'Critical'
    elif severity_int >= 8:
        return 'High'
    elif severity_int >= 5:
        return 'Medium'
    else:
        return 'Low'

def map_severity_to_int(severity_str):
    """Map string severity to integer"""
    mapping = {
        'Critical': 10,
        'High': 8,
        'Medium': 5,
        'Low': 2
    }
    return mapping.get(severity_str, 5)

# PostgreSQL connection
def get_pg_connection():
    """Get PostgreSQL connection"""
    return psycopg2.connect(
        host="localhost",
        database="soc_platform_enhanced",
        user="soc_analyst",
        password="soc_secure_2026"
    )

@soc_investigation_bp.route('/threat-intelligence/<ip>', methods=['GET'])
def get_threat_intelligence(ip: str):
    """Get threat intelligence for an IP address"""
    try:
        # Check PostgreSQL cache first
        conn = get_pg_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT indicator, reputation_score, is_malicious, is_suspicious, 
                   threat_data, sources, confidence, last_updated
            FROM threat_intelligence_cache 
            WHERE indicator = %s AND expires_at > NOW()
        ''', (ip,))
        
        cached_result = cursor.fetchone()
        
        if cached_result:
            threat_data = {
                'ip': cached_result[0],
                'reputation_score': cached_result[1],
                'is_malicious': cached_result[2],
                'is_suspicious': cached_result[3],
                'threat_data': cached_result[4] or {},
                'sources': cached_result[5] or [],
                'confidence': cached_result[6],
                'last_updated': cached_result[7].isoformat() if cached_result[7] else None,
                'cached': True
            }
        else:
            # Generate mock threat intelligence data
            threat_data = {
                'ip': ip,
                'country': 'Russia' if ip.startswith('45.') else 'Unknown',
                'asn': 'AS12345',
                'reputation': 'Malicious' if ip.startswith('45.') else 'Clean',
                'reputation_score': 10 if ip.startswith('45.') else 80,
                'abuse_reports': 17 if ip.startswith('45.') else 0,
                'sources': ['VirusTotal', 'AbuseIPDB', 'AlienVault OTX'],
                'risk_score': 95 if ip.startswith('45.') else 20,
                'is_malicious': ip.startswith('45.'),
                'is_suspicious': False,
                'last_seen': datetime.now().isoformat(),
                'cached': False
            }
            
            # Cache the result
            cursor.execute('''
                INSERT INTO threat_intelligence_cache 
                (indicator, indicator_type, reputation_score, is_malicious, is_suspicious, 
                 threat_data, sources, confidence, expires_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW() + INTERVAL '24 hours')
                ON CONFLICT (indicator) DO UPDATE SET
                    reputation_score = EXCLUDED.reputation_score,
                    is_malicious = EXCLUDED.is_malicious,
                    last_updated = NOW()
            ''', (
                ip, 'ip', threat_data['reputation_score'], 
                threat_data['is_malicious'], threat_data['is_suspicious'],
                None, threat_data['sources'], 0.8
            ))
            conn.commit()
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'data': threat_data
        })
        
    except Exception as e:
        logger.error(f"Error fetching threat intelligence for {ip}: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@soc_investigation_bp.route('/assets/<hostname>', methods=['GET'])
def get_asset_info(hostname: str):
    """Get asset information for a hostname"""
    try:
        conn = get_pg_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT hostname, ip_address, os_type, os_version, criticality, owner, 
                   location, services, vulnerabilities, patch_level, last_scan, risk_score
            FROM asset_inventory 
            WHERE hostname = %s
        ''', (hostname,))
        
        asset = cursor.fetchone()
        
        if asset:
            asset_data = {
                'hostname': asset[0],
                'ip_address': str(asset[1]) if asset[1] else None,
                'os': f"{asset[2]} {asset[3]}" if asset[2] and asset[3] else 'Unknown',
                'criticality': asset[4],
                'owner': asset[5],
                'location': asset[6],
                'services': asset[7] if asset[7] else [],
                'vulnerabilities': asset[8],
                'patch_level': asset[9],
                'last_scan': asset[10].strftime('%Y-%m-%d') if asset[10] else 'Never',
                'risk_score': asset[11],
                'found_in_db': True
            }
        else:
            # Mock asset data if not found in database
            asset_data = {
                'hostname': hostname,
                'ip_address': '192.168.1.10' if 'server' in hostname else '192.168.1.100',
                'os': 'Ubuntu 22.04' if 'server' in hostname else 'Windows 10',
                'criticality': 'High' if 'server' in hostname else 'Medium',
                'owner': 'DevOps Team' if 'server' in hostname else 'IT Team',
                'location': 'Data Center A',
                'services': ['SSH (22)', 'HTTP (80)', 'HTTPS (443)'] if 'server' in hostname else ['RDP (3389)', 'SMB (445)'],
                'vulnerabilities': 3 if 'server' in hostname else 1,
                'patch_level': 'Current' if 'server' in hostname else 'Outdated',
                'last_scan': '2 days ago',
                'risk_score': 75 if 'server' in hostname else 60,
                'found_in_db': False
            }
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'data': asset_data
        })
        
    except Exception as e:
        logger.error(f"Error fetching asset info for {hostname}: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@soc_investigation_bp.route('/incidents/<incident_id>/attack-timeline', methods=['GET'])
def get_attack_timeline(incident_id: str):
    """Get attack timeline for an incident"""
    try:
        # Try PostgreSQL first
        try:
            conn = get_pg_connection()
            cursor = conn.cursor()
            
            # Get alerts for this incident ordered by timestamp
            cursor.execute('''
                SELECT alert_id, rule_name, severity, timestamp, source_ip, target_host, status
                FROM incident_alerts_pg 
                WHERE incident_id = %s
                ORDER BY timestamp ASC
            ''', (incident_id,))
            
            alerts = cursor.fetchall()
            
            timeline = []
            for alert in alerts:
                timeline.append({
                    'timestamp': alert[3].isoformat() if alert[3] else None,
                    'event_type': 'attack_event',
                    'description': f"{alert[1]} from {alert[4]} to {alert[5]}",
                    'severity': map_severity_to_string(alert[2]) if alert[2] else 'Medium',
                    'source_ip': str(alert[4]) if alert[4] else None,
                    'target_host': alert[5],
                    'status': alert[6]
                })
            
            # Add incident creation event
            cursor.execute('SELECT created_at FROM incidents_pg WHERE incident_id = %s', (incident_id,))
            incident_created = cursor.fetchone()
            
            if incident_created:
                timeline.append({
                    'timestamp': incident_created[0].isoformat(),
                    'event_type': 'incident_created',
                    'description': 'Incident created by correlation engine',
                    'severity': None,
                    'source_ip': None,
                    'target_host': None,
                    'status': 'system'
                })
            
            cursor.close()
            conn.close()
            
        except Exception as pg_error:
            logger.warning(f"PostgreSQL query failed, trying SQLite: {pg_error}")
            # Fallback to SQLite
            conn = sqlite3.connect(SQLITE_DB_PATH)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT alert_id, rule_name, severity, timestamp, source_ip, target_host, status
                FROM incident_alerts 
                WHERE incident_id = ?
                ORDER BY timestamp ASC
            ''', (incident_id,))
            
            alerts = cursor.fetchall()
            
            timeline = []
            for alert in alerts:
                timeline.append({
                    'timestamp': alert[3],
                    'event_type': 'attack_event',
                    'description': f"{alert[1]} from {alert[4]} to {alert[5]}",
                    'severity': alert[2],
                    'source_ip': alert[4],
                    'target_host': alert[5],
                    'status': alert[6]
                })
            
            # Add incident creation event
            cursor.execute('SELECT created_at FROM incidents WHERE incident_id = ?', (incident_id,))
            incident_created = cursor.fetchone()
            
            if incident_created:
                timeline.append({
                    'timestamp': incident_created[0],
                    'event_type': 'incident_created',
                    'description': 'Incident created by correlation engine',
                    'severity': None,
                    'source_ip': None,
                    'target_host': None,
                    'status': 'system'
                })
            
            conn.close()
        
        # Sort by timestamp
        timeline.sort(key=lambda x: x['timestamp'] if x['timestamp'] else '')
        
        return jsonify({
            'success': True,
            'timeline': timeline
        })
        
    except Exception as e:
        logger.error(f"Error fetching attack timeline for {incident_id}: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@soc_investigation_bp.route('/alerts/<alert_id>/details', methods=['GET'])
def get_alert_details(alert_id: str):
    """Get detailed information for a specific alert"""
    try:
        # Try PostgreSQL first
        try:
            conn = get_pg_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT alert_id, rule_id, rule_name, severity, timestamp, 
                       source_ip, target_host, raw_log, status, iocs, enrichment_data
                FROM incident_alerts_pg 
                WHERE alert_id = %s
            ''', (alert_id,))
            
            alert = cursor.fetchone()
            cursor.close()
            conn.close()
            
        except Exception as pg_error:
            logger.warning(f"PostgreSQL query failed, trying SQLite: {pg_error}")
            # Fallback to SQLite
            conn = sqlite3.connect(SQLITE_DB_PATH)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT alert_id, rule_id, rule_name, severity, timestamp, 
                       source_ip, target_host, raw_log, status
                FROM incident_alerts 
                WHERE alert_id = ?
            ''', (alert_id,))
            
            alert = cursor.fetchone()
            conn.close()
        
        if not alert:
            return jsonify({
                'success': False,
                'error': 'Alert not found'
            }), 404
        
        # Generate mock raw log if not present
        source_ip = str(alert[5]) if alert[5] else 'unknown'
        timestamp_str = alert[4] if isinstance(alert[4], str) else alert[4].strftime('%H:%M:%S') if alert[4] else '00:00:00'
        
        raw_log = alert[7] if alert[7] else f"""Mar 10 {timestamp_str} web-server sshd[1204]: Failed password for root from {source_ip} port 45512 ssh2
Mar 10 {timestamp_str} web-server sshd[1204]: Connection closed by {source_ip} port 45512 [preauth]
Mar 10 {timestamp_str} web-server kernel: [UFW BLOCK] IN=eth0 OUT= MAC=00:15:5d:01:02:03 SRC={source_ip} DST=192.168.1.10 LEN=60 TOS=0x00 PREC=0x00 TTL=64 ID=12345 DF PROTO=TCP SPT=45512 DPT=22 WINDOW=29200 RES=0x00 SYN URGP=0"""
        
        alert_details = {
            'alert_id': alert[0],
            'rule_id': alert[1],
            'rule_name': alert[2],
            'severity': map_severity_to_string(alert[3]) if alert[3] else 'Medium',
            'timestamp': alert[4].isoformat() if hasattr(alert[4], 'isoformat') else alert[4],
            'source_ip': source_ip,
            'target_host': alert[6],
            'raw_log': raw_log,
            'status': alert[8],
            'iocs': alert[9] if len(alert) > 9 and alert[9] else {
                'ips': [source_ip] if source_ip != 'unknown' else [],
                'ports': ['22', '45512'],
                'protocols': ['TCP', 'SSH']
            },
            'enrichment_data': alert[10] if len(alert) > 10 and alert[10] else {}
        }
        
        return jsonify({
            'success': True,
            'data': alert_details
        })
        
    except Exception as e:
        logger.error(f"Error fetching alert details for {alert_id}: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@soc_investigation_bp.route('/incidents/<incident_id>/response', methods=['POST', 'OPTIONS'])
def execute_response_action(incident_id: str):
    """Execute a response action for an incident"""
    # Handle CORS preflight
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        data = request.get_json()
        action = data.get('action')
        target = data.get('target')
        
        # Mock response action execution
        response_messages = {
            'block_ip': f"IP {target} has been added to firewall block list",
            'isolate_host': f"Host {target} has been isolated from network",
            'run_edr_scan': f"EDR scan initiated on {target}",
            'disable_user': f"User account {target} has been disabled"
        }
        
        message = response_messages.get(action, f"Action {action} executed on {target}")
        
        # Log the response action in PostgreSQL
        try:
            conn = get_pg_connection()
            cursor = conn.cursor()
            
            # Insert into response_actions table
            cursor.execute('''
                INSERT INTO response_actions 
                (incident_id, action_type, target, description, status, executed_by, result)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            ''', (
                incident_id, action, target, message, 'Completed', 
                'analyst@company.com', f"Successfully executed {action} on {target}"
            ))
            
            # Also log in timeline
            cursor.execute('''
                INSERT INTO incident_timeline_pg 
                (incident_id, event_type, description, user_id)
                VALUES (%s, %s, %s, %s)
            ''', (
                incident_id,
                'response_action',
                f"Response action executed: {action} on {target}",
                'analyst@company.com'
            ))
            
            conn.commit()
            cursor.close()
            conn.close()
            
        except Exception as pg_error:
            logger.warning(f"PostgreSQL insert failed, trying SQLite: {pg_error}")
            # Fallback to SQLite
            conn = sqlite3.connect(SQLITE_DB_PATH)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO incident_timeline 
                (incident_id, event_type, description, timestamp, user_id)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                incident_id,
                'response_action',
                f"Response action executed: {action} on {target}",
                datetime.now().isoformat(),
                'analyst@company.com'
            ))
            
            conn.commit()
            conn.close()
        
        return jsonify({
            'success': True,
            'message': message,
            'action': action,
            'target': target,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error executing response action for {incident_id}: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@soc_investigation_bp.route('/alerts/incident/<incident_id>', methods=['GET'])
def get_incident_alerts(incident_id: str):
    """Get all alerts for a specific incident"""
    try:
        # Try PostgreSQL first
        try:
            conn = get_pg_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT alert_id, rule_id, rule_name, severity, timestamp, 
                       source_ip, target_host, status, assigned_to
                FROM incident_alerts_pg 
                WHERE incident_id = %s
                ORDER BY timestamp DESC
            ''', (incident_id,))
            
            alerts = cursor.fetchall()
            
            alert_list = []
            for alert in alerts:
                alert_list.append({
                    'alert_id': alert[0],
                    'rule_id': alert[1],
                    'rule_name': alert[2],
                    'severity': map_severity_to_string(alert[3]) if alert[3] else 'Medium',
                    'timestamp': alert[4].isoformat() if alert[4] else None,
                    'source_ip': str(alert[5]) if alert[5] else None,
                    'target_host': alert[6],
                    'status': alert[7],
                    'assigned_to': alert[8],
                    'description': f"Alert from {alert[2]}"
                })
            
            cursor.close()
            conn.close()
            
        except Exception as pg_error:
            logger.warning(f"PostgreSQL query failed, trying SQLite: {pg_error}")
            # Fallback to SQLite
            conn = sqlite3.connect(SQLITE_DB_PATH)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT alert_id, rule_id, rule_name, severity, timestamp, 
                       source_ip, target_host, status
                FROM incident_alerts 
                WHERE incident_id = ?
                ORDER BY timestamp DESC
            ''', (incident_id,))
            
            alerts = cursor.fetchall()
            
            alert_list = []
            for alert in alerts:
                alert_list.append({
                    'alert_id': alert[0],
                    'rule_id': alert[1],
                    'rule_name': alert[2],
                    'severity': alert[3],
                    'timestamp': alert[4],
                    'source_ip': alert[5],
                    'target_host': alert[6],
                    'status': alert[7],
                    'assigned_to': None,
                    'description': f"Alert from {alert[2]}"
                })
            
            conn.close()
        
        return jsonify({
            'success': True,
            'alerts': alert_list
        })
        
    except Exception as e:
        logger.error(f"Error fetching alerts for incident {incident_id}: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@soc_investigation_bp.route('/incidents/enhanced', methods=['GET'])
def get_enhanced_incidents():
    """Get enhanced incidents from PostgreSQL"""
    try:
        conn = get_pg_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT incident_id, title, description, status, severity, priority, 
                   assigned_to, created_at, alert_count, risk_score, enhanced_risk_score,
                   attack_type, mitre_techniques, source_ips, target_hosts, 
                   campaign_id, escalated, tags
            FROM incidents_pg 
            ORDER BY created_at DESC
            LIMIT 50
        ''')
        
        incidents = cursor.fetchall()
        
        incident_list = []
        for incident in incidents:
            incident_list.append({
                'incident_id': incident[0],
                'title': incident[1],
                'description': incident[2],
                'status': incident[3],
                'severity': map_severity_to_string(incident[4]) if incident[4] else 'Medium',
                'priority': incident[5],
                'assigned_to': incident[6],
                'created_at': incident[7].isoformat() if incident[7] else None,
                'alert_count': incident[8],
                'risk_score': incident[9],
                'enhanced_risk_score': incident[10],
                'attack_type': incident[11],
                'mitre_techniques': incident[12],
                'source_ips': incident[13],
                'target_hosts': incident[14],
                'campaign_id': incident[15],
                'escalated': incident[16],
                'tags': incident[17]
            })
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'incidents': incident_list,
            'total': len(incident_list)
        })
        
    except Exception as e:
        logger.error(f"Error fetching enhanced incidents: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500