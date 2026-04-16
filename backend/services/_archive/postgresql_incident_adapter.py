"""
PostgreSQL Incident Adapter
Simple adapter to work with PostgreSQL tables directly
"""
import psycopg2
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class PostgreSQLIncidentAdapter:
    """Adapter for PostgreSQL incident operations"""
    
    def __init__(self):
        self.connection_params = {
            'host': 'localhost',
            'database': 'soc_platform_enhanced',
            'user': 'soc_analyst',
            'password': 'soc_secure_2026'
        }
    
    def get_connection(self):
        """Get PostgreSQL connection"""
        return psycopg2.connect(**self.connection_params)
    
    def map_severity_to_string(self, severity_int):
        """Map integer severity to string"""
        if severity_int >= 10:
            return 'Critical'
        elif severity_int >= 8:
            return 'High'
        elif severity_int >= 5:
            return 'Medium'
        else:
            return 'Low'
    
    def get_incident(self, incident_id: str) -> Optional[Dict[str, Any]]:
        """Get incident by ID"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT incident_id, title, description, status, severity, priority,
                       assigned_to, created_at, updated_at, alert_count, risk_score,
                       enhanced_risk_score, attack_type, mitre_techniques, source_ips,
                       target_hosts, campaign_id, escalated, tags
                FROM incidents_pg 
                WHERE incident_id = %s
            ''', (incident_id,))
            
            row = cursor.fetchone()
            cursor.close()
            conn.close()
            
            if not row:
                return None
            
            return {
                'incident_id': row[0],
                'title': row[1],
                'description': row[2],
                'status': row[3],
                'severity': self.map_severity_to_string(row[4]) if row[4] else 'Medium',
                'priority': row[5],
                'assigned_to': row[6],
                'created_at': row[7].isoformat() if row[7] else None,
                'updated_at': row[8].isoformat() if row[8] else None,
                'alert_count': row[9],
                'risk_score': row[10],
                'enhanced_risk_score': row[11],
                'attack_type': row[12],
                'mitre_techniques': row[13].split(',') if row[13] else [],
                'source_ips': row[14],
                'target_hosts': row[15],
                'campaign_id': row[16],
                'escalated': row[17],
                'tags': row[18].split(',') if row[18] else []
            }
            
        except Exception as e:
            logger.error(f"Error getting incident {incident_id}: {e}")
            return None
    
    def get_active_incidents(self, page: int = 1, page_size: int = 50) -> Dict[str, Any]:
        """Get active incidents with pagination"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Get total count (all active incidents)
            cursor.execute('''
                SELECT COUNT(*) FROM incidents_pg 
                WHERE status IN ('New', 'Open', 'In Progress', 'Investigating')
            ''')
            total_count = cursor.fetchone()[0]
            
            # Get incidents with pagination (all active incidents)
            offset = (page - 1) * page_size
            cursor.execute('''
                SELECT incident_id, title, description, status, severity, priority,
                       assigned_to, created_at, alert_count, risk_score, attack_type,
                       source_ips, target_hosts, escalated
                FROM incidents_pg 
                WHERE status IN ('New', 'Open', 'In Progress', 'Investigating')
                ORDER BY created_at DESC
                LIMIT %s OFFSET %s
            ''', (page_size, offset))
            
            rows = cursor.fetchall()
            cursor.close()
            conn.close()
            
            incidents = []
            for row in rows:
                incidents.append({
                    'incident_id': row[0],
                    'title': row[1],
                    'description': row[2],
                    'status': row[3],
                    'severity': self.map_severity_to_string(row[4]) if row[4] else 'Medium',
                    'priority': row[5],
                    'assigned_to': row[6],
                    'created_at': row[7].isoformat() if row[7] else None,
                    'alert_count': row[8],
                    'risk_score': row[9],
                    'attack_type': row[10],
                    'source_ips': row[11],
                    'target_hosts': row[12],
                    'escalated': row[13]
                })
            
            return {
                'success': True,
                'incidents': incidents,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total_count': total_count,
                    'total_pages': (total_count + page_size - 1) // page_size
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting active incidents: {e}")
            return {
                'success': False,
                'error': str(e),
                'incidents': [],
                'pagination': {'page': page, 'page_size': page_size, 'total_count': 0, 'total_pages': 0}
            }
    
    def get_incident_alerts(self, incident_id: str) -> List[Dict[str, Any]]:
        """Get alerts for an incident"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT alert_id, rule_id, rule_name, severity, timestamp,
                       source_ip, target_host, status, assigned_to
                FROM incident_alerts_pg 
                WHERE incident_id = %s
                ORDER BY timestamp DESC
            ''', (incident_id,))
            
            rows = cursor.fetchall()
            cursor.close()
            conn.close()
            
            alerts = []
            for row in rows:
                alerts.append({
                    'alert_id': row[0],
                    'rule_id': row[1],
                    'rule_name': row[2],
                    'severity': self.map_severity_to_string(row[3]) if row[3] else 'Medium',
                    'timestamp': row[4].isoformat() if row[4] else None,
                    'source_ip': str(row[5]) if row[5] else None,
                    'target_host': row[6],
                    'status': row[7],
                    'assigned_to': row[8],
                    'description': f"Alert from {row[2]}"
                })
            
            return alerts
            
        except Exception as e:
            logger.error(f"Error getting alerts for incident {incident_id}: {e}")
            return []

# Global instance
postgresql_adapter = PostgreSQLIncidentAdapter()