"""
Alert Management Service
Individual alert tracking, assignment, and investigation workflow
"""
import psycopg2
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum
import os

logger = logging.getLogger(__name__)

class AlertStatus(Enum):
    """Alert status enumeration"""
    NEW = "new"
    ASSIGNED = "assigned"
    INVESTIGATING = "investigating"
    ANALYZED = "analyzed"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"
    ESCALATED = "escalated"

class AlertPriority(Enum):
    """Alert priority enumeration"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class AlertManagementService:
    """Service for managing individual alerts"""
    
    def __init__(self):
        self.connection_params = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': int(os.getenv('DB_PORT', '5432')),
            'database': os.getenv('DB_NAME', 'soc_platform_enhanced'),
            'user': os.getenv('DB_USER', 'soc_analyst'),
            'password': os.getenv('DB_PASSWORD', '')
        }
    
    def get_connection(self):
        """Get PostgreSQL connection"""
        return psycopg2.connect(**self.connection_params)
    
    def assign_alert(self, alert_id: str, analyst: str, reason: str = None) -> Dict[str, Any]:
        """Assign alert to specific analyst"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Update alert assignment
            cursor.execute('''
                UPDATE incident_alerts_pg 
                SET assigned_to = %s, status = %s, updated_at = NOW()
                WHERE alert_id = %s
                RETURNING incident_id, rule_name, target_host
            ''', (analyst, AlertStatus.ASSIGNED.value, alert_id))
            
            result = cursor.fetchone()
            if not result:
                return {'success': False, 'error': 'Alert not found'}
            
            incident_id, rule_name, target_host = result
            
            # Log assignment in alert timeline
            cursor.execute('''
                INSERT INTO alert_timeline (
                    alert_id, event_type, description, analyst, timestamp
                ) VALUES (%s, %s, %s, %s, NOW())
            ''', (
                alert_id, 'assigned',
                f"Alert assigned to {analyst}" + (f" - {reason}" if reason else ""),
                analyst
            ))
            
            # Log in incident timeline
            cursor.execute('''
                INSERT INTO incident_timeline_pg (
                    incident_id, event_type, description, user_id, timestamp
                ) VALUES (%s, %s, %s, %s, NOW())
            ''', (
                incident_id, 'alert_assigned',
                f"Alert {alert_id} ({rule_name} on {target_host}) assigned to {analyst}",
                analyst
            ))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            return {
                'success': True,
                'alert_id': alert_id,
                'assigned_to': analyst,
                'incident_id': incident_id,
                'message': f'Alert assigned to {analyst}'
            }
            
        except Exception as e:
            logger.error(f"Error assigning alert {alert_id}: {e}")
            return {'success': False, 'error': str(e)}
    
    def update_alert_status(self, alert_id: str, status: str, analyst: str, notes: str = None) -> Dict[str, Any]:
        """Update alert investigation status"""
        try:
            # Validate status
            if status not in [s.value for s in AlertStatus]:
                return {'success': False, 'error': f'Invalid status: {status}'}
            
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Update alert status
            cursor.execute('''
                UPDATE incident_alerts_pg 
                SET status = %s, updated_at = NOW()
                WHERE alert_id = %s
                RETURNING incident_id, rule_name, target_host, assigned_to
            ''', (status, alert_id))
            
            result = cursor.fetchone()
            if not result:
                return {'success': False, 'error': 'Alert not found'}
            
            incident_id, rule_name, target_host, assigned_to = result
            
            # Log status change in alert timeline
            description = f"Status changed to {status.upper()}"
            if notes:
                description += f" - {notes}"
            
            cursor.execute('''
                INSERT INTO alert_timeline (
                    alert_id, event_type, description, analyst, timestamp
                ) VALUES (%s, %s, %s, %s, NOW())
            ''', (alert_id, 'status_change', description, analyst))
            
            # Log in incident timeline
            cursor.execute('''
                INSERT INTO incident_timeline_pg (
                    incident_id, event_type, description, user_id, timestamp
                ) VALUES (%s, %s, %s, %s, NOW())
            ''', (
                incident_id, 'alert_status_change',
                f"Alert {alert_id} ({rule_name} on {target_host}) status: {status.upper()}",
                analyst
            ))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            return {
                'success': True,
                'alert_id': alert_id,
                'status': status,
                'incident_id': incident_id,
                'message': f'Alert status updated to {status}'
            }
            
        except Exception as e:
            logger.error(f"Error updating alert status {alert_id}: {e}")
            return {'success': False, 'error': str(e)}
    
    def add_alert_investigation_note(self, alert_id: str, analyst: str, note: str, note_type: str = 'investigation') -> Dict[str, Any]:
        """Add investigation note to specific alert"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Get alert info
            cursor.execute('''
                SELECT incident_id, rule_name, target_host 
                FROM incident_alerts_pg 
                WHERE alert_id = %s
            ''', (alert_id,))
            
            result = cursor.fetchone()
            if not result:
                return {'success': False, 'error': 'Alert not found'}
            
            incident_id, rule_name, target_host = result
            
            # Add investigation note
            cursor.execute('''
                INSERT INTO alert_timeline (
                    alert_id, event_type, description, analyst, timestamp
                ) VALUES (%s, %s, %s, %s, NOW())
            ''', (alert_id, note_type, note, analyst))
            
            # Also log in incident timeline
            cursor.execute('''
                INSERT INTO incident_timeline_pg (
                    incident_id, event_type, description, user_id, timestamp
                ) VALUES (%s, %s, %s, %s, NOW())
            ''', (
                incident_id, 'alert_investigation',
                f"Investigation note on {target_host} alert ({rule_name}): {note[:100]}...",
                analyst
            ))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            return {
                'success': True,
                'alert_id': alert_id,
                'note_added': True,
                'message': 'Investigation note added'
            }
            
        except Exception as e:
            logger.error(f"Error adding note to alert {alert_id}: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_alert_timeline(self, alert_id: str) -> List[Dict[str, Any]]:
        """Get investigation timeline for specific alert"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT event_type, description, analyst, timestamp
                FROM alert_timeline 
                WHERE alert_id = %s
                ORDER BY timestamp ASC
            ''', (alert_id,))
            
            timeline = []
            for idx, row in enumerate(cursor.fetchall()):
                timeline.append({
                    'id': idx,
                    'event_type': row[0],
                    'description': row[1],
                    'analyst': row[2],
                    'note_type': row[0],
                    'timestamp': row[3].isoformat() if row[3] else None
                })
            
            cursor.close()
            conn.close()
            
            return timeline
            
        except Exception as e:
            logger.error(f"Error getting timeline for alert {alert_id}: {e}")
            return []

    def update_alert_note_by_index(self, alert_id: str, note_index: int, analyst: str, note: str) -> Dict[str, Any]:
        """Update an alert note using ordered index from timeline response."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                WITH target AS (
                    SELECT ctid
                    FROM alert_timeline
                    WHERE alert_id = %s
                    ORDER BY timestamp ASC
                    OFFSET %s LIMIT 1
                )
                UPDATE alert_timeline t
                SET description = %s, analyst = %s, timestamp = NOW()
                FROM target
                WHERE t.ctid = target.ctid
            ''', (alert_id, note_index, note, analyst))

            updated = cursor.rowcount > 0
            conn.commit()
            cursor.close()
            conn.close()

            if not updated:
                return {'success': False, 'error': 'Note not found'}
            return {'success': True}
        except Exception as e:
            logger.error(f"Error updating alert note {alert_id}#{note_index}: {e}")
            return {'success': False, 'error': str(e)}

    def delete_alert_note_by_index(self, alert_id: str, note_index: int) -> Dict[str, Any]:
        """Delete an alert note using ordered index from timeline response."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                WITH target AS (
                    SELECT ctid
                    FROM alert_timeline
                    WHERE alert_id = %s
                    ORDER BY timestamp ASC
                    OFFSET %s LIMIT 1
                )
                DELETE FROM alert_timeline t
                USING target
                WHERE t.ctid = target.ctid
            ''', (alert_id, note_index))

            deleted = cursor.rowcount > 0
            conn.commit()
            cursor.close()
            conn.close()

            if not deleted:
                return {'success': False, 'error': 'Note not found'}
            return {'success': True}
        except Exception as e:
            logger.error(f"Error deleting alert note {alert_id}#{note_index}: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_alerts_by_server(self, incident_id: str, target_host: str) -> List[Dict[str, Any]]:
        """Get all alerts for specific server in an incident"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT alert_id, rule_name, severity, timestamp, source_ip, 
                       status, assigned_to
                FROM incident_alerts_pg 
                WHERE incident_id = %s AND target_host = %s
                ORDER BY timestamp ASC
            ''', (incident_id, target_host))
            
            def map_severity_to_string(severity_int):
                if severity_int >= 10:
                    return 'Critical'
                elif severity_int >= 8:
                    return 'High'
                elif severity_int >= 5:
                    return 'Medium'
                else:
                    return 'Low'
            
            alerts = []
            for row in cursor.fetchall():
                alerts.append({
                    'alert_id': row[0],
                    'rule_name': row[1],
                    'severity': map_severity_to_string(row[2]) if row[2] else 'Medium',
                    'timestamp': row[3].isoformat() if row[3] else None,
                    'source_ip': str(row[4]) if row[4] else None,
                    'status': row[5],
                    'assigned_to': row[6],
                    'target_host': target_host
                })
            
            cursor.close()
            conn.close()
            
            return alerts
            
        except Exception as e:
            logger.error(f"Error getting alerts for server {target_host}: {e}")
            return []
    
    def get_investigation_summary(self, incident_id: str) -> Dict[str, Any]:
        """Get investigation summary showing progress per server/alert"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Get alert counts by server and status
            cursor.execute('''
                SELECT target_host, status, COUNT(*) as count
                FROM incident_alerts_pg 
                WHERE incident_id = %s
                GROUP BY target_host, status
                ORDER BY target_host, status
            ''', (incident_id,))
            
            server_status = {}
            for row in cursor.fetchall():
                target_host, status, count = row
                if target_host not in server_status:
                    server_status[target_host] = {}
                server_status[target_host][status] = count
            
            # Get analyst assignments
            cursor.execute('''
                SELECT target_host, assigned_to, COUNT(*) as count
                FROM incident_alerts_pg 
                WHERE incident_id = %s AND assigned_to IS NOT NULL
                GROUP BY target_host, assigned_to
                ORDER BY target_host, assigned_to
            ''', (incident_id,))
            
            server_analysts = {}
            for row in cursor.fetchall():
                target_host, assigned_to, count = row
                if target_host not in server_analysts:
                    server_analysts[target_host] = {}
                server_analysts[target_host][assigned_to] = count
            
            cursor.close()
            conn.close()
            
            return {
                'success': True,
                'incident_id': incident_id,
                'server_status': server_status,
                'server_analysts': server_analysts,
                'summary': self._generate_summary_text(server_status, server_analysts)
            }
            
        except Exception as e:
            logger.error(f"Error getting investigation summary for {incident_id}: {e}")
            return {'success': False, 'error': str(e)}
    
    def _generate_summary_text(self, server_status: Dict, server_analysts: Dict) -> str:
        """Generate human-readable investigation summary"""
        summary_lines = []
        
        for server in server_status:
            status_counts = server_status[server]
            total_alerts = sum(status_counts.values())
            
            # Status breakdown
            status_text = []
            for status, count in status_counts.items():
                if count > 0:
                    status_text.append(f"{count} {status}")
            
            # Analyst assignments
            analyst_text = ""
            if server in server_analysts:
                analysts = list(server_analysts[server].keys())
                if analysts:
                    analyst_text = f" (assigned to: {', '.join(analysts)})"
            
            summary_lines.append(
                f"{server}: {total_alerts} alerts - {', '.join(status_text)}{analyst_text}"
            )
        
        return "; ".join(summary_lines)

# Global instance
alert_management_service = AlertManagementService()