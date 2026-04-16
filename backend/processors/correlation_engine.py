"""
Module 3: Correlation Engine
Combines multiple alerts into incidents using multi-dimensional correlation
"""
from typing import List, Dict, Any, Optional, Set
from datetime import datetime, timedelta
from collections import defaultdict
import logging
import hashlib
import psycopg2
from psycopg2.extras import RealDictCursor
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from services.incident_manager import IncidentManager

logger = logging.getLogger(__name__)


class CorrelationEngine:
    """Correlates multiple alerts into security incidents using multi-dimensional correlation"""
    
    # Attack pattern recognition
    ATTACK_PATTERNS = {
        'ssh_brute_force': {
            'rule_ids': ['5710', '5503', '5760', '5703', '5712', '5716'],
            'time_window': 600,
            'min_threshold': 3,
            'risk_multiplier': 1.5
        },
        'web_attack': {
            'rule_ids': ['31101', '31151', '30306'],
            'time_window': 300,
            'min_threshold': 3,
            'risk_multiplier': 1.8
        },
        'windows_auth_failure': {
            'rule_ids': ['60104', '60106', '60122'],
            'time_window': 600,
            'min_threshold': 3,
            'risk_multiplier': 1.4
        },
        'privilege_escalation': {
            'rule_ids': ['510', '511'],
            'time_window': 900,
            'min_threshold': 2,
            'risk_multiplier': 2.0
        },
        'malware_detection': {
            'keywords': ['malware', 'virus', 'trojan', 'ransomware', 'rootkit'],
            'time_window': 3600,
            'min_threshold': 1,
            'risk_multiplier': 2.5
        },
        'file_integrity': {
            'rule_ids': ['550', '553', '554'],
            'time_window': 1800,
            'min_threshold': 3,
            'risk_multiplier': 1.3
        },
        'vulnerability_exploit': {
            'rule_ids': ['23505', '23504'],
            'time_window': 1200,
            'min_threshold': 2,
            'risk_multiplier': 2.2
        },
        'firewall_block': {
            'keywords': ['firewall', 'blocked', 'active response', 'firewall-drop', 'host blocked'],
            'time_window': 300,
            'min_threshold': 5,
            'risk_multiplier': 1.2
        },
        'network_scan': {
            'keywords': ['scan', 'port scan', 'nmap', 'reconnaissance', 'probe'],
            'time_window': 600,
            'min_threshold': 3,
            'risk_multiplier': 1.3
        }
    }
    
    # In-memory storage for custom correlation rules
    _custom_rules = {}
    
    # In-memory cache for time window configurations from database
    _time_window_cache = {}
    _cache_timestamp = None
    _cache_ttl = 300  # 5 minutes cache TTL
    
    def __init__(self):
        """Initialize correlation engine and load time window configurations"""
        self._load_time_windows_from_db()
        self.incident_manager = IncidentManager()
    
    def _get_db_connection(self):
        """Get database connection"""
        try:
            return psycopg2.connect(
                host=os.getenv('DB_HOST', 'localhost'),
                port=os.getenv('DB_PORT', '5432'),
                database=os.getenv('DB_NAME', 'soc_platform_enhanced'),
                user=os.getenv('DB_USER', 'soc_analyst'),
                password=os.getenv('DB_PASSWORD', '')
            )
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            return None
    
    def _load_time_windows_from_db(self):
        """Load time window configurations from database"""
        # Check if cache is still valid
        if self._cache_timestamp and (datetime.utcnow() - self._cache_timestamp).total_seconds() < self._cache_ttl:
            return
        
        conn = self._get_db_connection()
        if not conn:
            logger.warning("Could not load time windows from database, using defaults")
            return
        
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute("""
                    SELECT attack_type, time_window_seconds 
                    FROM correlation_time_windows
                """)
                rows = cursor.fetchall()
                
                # Update cache
                self._time_window_cache = {row['attack_type']: row['time_window_seconds'] for row in rows}
                self._cache_timestamp = datetime.utcnow()
                
                logger.info(f"Loaded {len(self._time_window_cache)} time window configurations from database")
        except Exception as e:
            logger.error(f"Failed to load time windows from database: {e}")
        finally:
            conn.close()
    
    def _save_time_window_to_db(self, attack_type: str, seconds: int):
        """Save time window configuration to database"""
        conn = self._get_db_connection()
        if not conn:
            logger.error("Could not save time window to database")
            return False
        
        try:
            with conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO correlation_time_windows (attack_type, time_window_seconds, is_default)
                    VALUES (%s, %s, FALSE)
                    ON CONFLICT (attack_type) 
                    DO UPDATE SET 
                        time_window_seconds = EXCLUDED.time_window_seconds,
                        updated_at = NOW()
                """, (attack_type, seconds))
                conn.commit()
                
                # Invalidate cache
                self._cache_timestamp = None
                
                logger.info(f"Saved time window configuration for {attack_type}: {seconds} seconds")
                return True
        except Exception as e:
            logger.error(f"Failed to save time window to database: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()
    
    def correlate_alerts(self, enriched_alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Multi-dimensional correlation algorithm with deduplication
        
        Correlates alerts using:
        1. Attack Pattern Type (7 types)
        2. Entity Correlation (Source IP, Target Host, User)
        3. Temporal Correlation (Time windows per attack type)
        4. MITRE Technique Correlation
        5. Deduplication using attack fingerprints (24-hour window)
        
        Args:
            enriched_alerts: List of enriched alerts from Alert Enrichment
            
        Returns:
            List of incident dictionaries (new or updated)
            
        Requirements: 8.1-8.13
        """
        incidents = []
        
        # Step 1: Group by attack type
        attack_groups = self._group_by_attack_type(enriched_alerts)
        
        for attack_type, alerts in attack_groups.items():
            # Step 2: Get time window for this attack type
            time_window = self._get_time_window(attack_type)
            
            # Step 3: Cluster by time window
            time_clusters = self._cluster_by_time(alerts, time_window)
            
            for cluster in time_clusters:
                # Step 4: Entity correlation within time cluster
                entity_groups = self._correlate_by_entities(cluster)
                
                for entity_group in entity_groups:
                    # Step 5: Check minimum threshold
                    min_threshold = self._get_min_threshold(attack_type)
                    if len(entity_group) >= min_threshold:
                        # Step 6: Calculate confidence score
                        confidence = self._calculate_confidence(entity_group)
                        
                        # Step 7: Generate attack fingerprint
                        fingerprint = self._generate_fingerprint(entity_group, attack_type)
                        
                        # Step 8: Check for existing incident (deduplication)
                        existing_incident = self.incident_manager.find_incident_by_fingerprint(
                            fingerprint=fingerprint,
                            time_window_hours=24,
                            exclude_statuses=['Closed']
                        )
                        
                        if existing_incident:
                            # Step 9a: Update existing incident
                            logger.info(
                                f"Deduplication: Found existing incident {existing_incident.incident_id} "
                                f"with fingerprint {fingerprint[:16]}... Updating with {len(entity_group)} new alerts"
                            )
                            
                            # Extract alert IDs
                            alert_ids = [self._get_alert_id(a) for a in entity_group]
                            
                            # Update incident with new alerts
                            updated_incident = self.incident_manager.update_incident_with_new_alerts(
                                incident_id=existing_incident.incident_id,
                                new_alerts=entity_group,
                                alert_ids=alert_ids
                            )
                            
                            if updated_incident:
                                # Convert to dict format for consistency
                                incident_dict = self._incident_dataclass_to_dict(updated_incident)
                                incidents.append(incident_dict)
                                logger.info(
                                    f"Updated incident {existing_incident.incident_id}: "
                                    f"confidence={updated_incident.confidence_score}, "
                                    f"risk_score={updated_incident.risk_score}, "
                                    f"severity={updated_incident.severity}"
                                )
                        else:
                            # Step 9b: Create new incident
                            logger.info(
                                f"No existing incident found for fingerprint {fingerprint[:16]}... "
                                f"Creating new incident with {len(entity_group)} alerts"
                            )
                            incident_dict = self._create_incident(
                                entity_group, 
                                attack_type, 
                                confidence, 
                                fingerprint
                            )
                            
                            # CRITICAL FIX: Persist incident to database
                            alert_ids = [self._get_alert_id(a) for a in entity_group]
                            incident_data = {
                                'title': incident_dict['title'],
                                'description': incident_dict['description'],
                                'attack_type': incident_dict['attack_type'],
                                'attack_fingerprint': incident_dict['attack_fingerprint'],
                                'severity': incident_dict['severity'],
                                'priority': incident_dict['severity'],  # Use severity as priority
                                'confidence_score': incident_dict['confidence_score'],
                                'risk_score': incident_dict['risk_score'],
                                'first_alert_at': self._parse_timestamp(incident_dict['first_seen']),
                                'last_alert_at': self._parse_timestamp(incident_dict['last_seen']),
                                'mitre_techniques': incident_dict['mitre_techniques'],
                                'mitre_tactics': incident_dict['mitre_tactics']
                            }
                            
                            # Create incident in database
                            persisted_incident = self.incident_manager.create_incident(
                                incident_data,
                                alert_ids
                            )
                            
                            if persisted_incident:
                                # Convert to dict format for consistency
                                incident_dict['incident_id'] = persisted_incident.incident_id
                                incidents.append(incident_dict)
                                logger.info(
                                    f"Created and persisted incident {persisted_incident.incident_id}: "
                                    f"confidence={persisted_incident.confidence_score}, "
                                    f"risk_score={persisted_incident.risk_score}, "
                                    f"severity={persisted_incident.severity}"
                                )
                            else:
                                logger.error(f"Failed to persist incident for fingerprint {fingerprint[:16]}...")
                                incidents.append(incident_dict)
        
        return incidents
    
    def _group_by_attack_type(self, alerts: List[Dict]) -> Dict[str, List[Dict]]:
        """Group alerts by attack type"""
        groups = defaultdict(list)
        for alert in alerts:
            attack_type = alert.get('attack_type')
            if attack_type:
                groups[attack_type].append(alert)
        return dict(groups)
    
    def _cluster_by_time(self, alerts: List[Dict], time_window_seconds: int) -> List[List[Dict]]:
        """
        Cluster alerts by time window
        
        Groups alerts that occur within the specified time window
        """
        if not alerts:
            return []
        
        # Sort alerts by timestamp
        sorted_alerts = sorted(alerts, key=lambda a: self._parse_timestamp(a.get('timestamp', '')))
        
        clusters = []
        current_cluster = [sorted_alerts[0]]
        
        for alert in sorted_alerts[1:]:
            # Check if alert is within time window of cluster start
            cluster_start = self._parse_timestamp(current_cluster[0].get('timestamp', ''))
            alert_time = self._parse_timestamp(alert.get('timestamp', ''))
            
            if cluster_start and alert_time:
                time_diff = (alert_time - cluster_start).total_seconds()
                
                if time_diff <= time_window_seconds:
                    current_cluster.append(alert)
                else:
                    # Start new cluster
                    clusters.append(current_cluster)
                    current_cluster = [alert]
            else:
                current_cluster.append(alert)
        
        # Add last cluster
        if current_cluster:
            clusters.append(current_cluster)
        
        return clusters
    
    def _correlate_by_entities(self, alerts: List[Dict]) -> List[List[Dict]]:
        """
        Correlate alerts by entities (Source IP, Target Host, User)
        
        Groups alerts that share common entities
        """
        if not alerts:
            return []
        
        # Group by combination of source IP, target host, and user
        entity_groups = defaultdict(list)
        
        for alert in alerts:
            # Extract entities
            source_ip = self._extract_source_ip(alert)
            target_host = self._extract_target_host(alert)
            user = self._extract_user(alert)
            
            # Create entity key (use tuple for grouping)
            entity_key = (source_ip, target_host, user)
            entity_groups[entity_key].append(alert)
        
        return list(entity_groups.values())
    
    def _calculate_confidence(self, alerts: List[Dict]) -> int:
        """
        Calculate confidence score (0-100) for incident correlation
        
        Base score: 50
        + 10 points: Same source IP across all alerts
        + 10 points: Same target host across all alerts
        + 15 points: Same user across all alerts
        + 10 points: Alerts within 10% of time window
        + 15 points: Same MITRE technique across alerts
        
        Cap at 100
        """
        if not alerts:
            return 0
        
        score = 50
        
        # Entity correlation bonuses
        source_ips = set(self._extract_source_ip(a) for a in alerts)
        if len(source_ips) == 1 and list(source_ips)[0] != 'unknown':
            score += 10
        
        target_hosts = set(self._extract_target_host(a) for a in alerts)
        if len(target_hosts) == 1 and list(target_hosts)[0] != 'unknown':
            score += 10
        
        users = set(self._extract_user(a) for a in alerts)
        if len(users) == 1 and list(users)[0] != 'unknown':
            score += 15
        
        # Temporal proximity bonus
        if self._within_10_percent_of_window(alerts):
            score += 10
        
        # MITRE technique correlation bonus
        if self._shared_mitre_technique(alerts):
            score += 15
        
        return min(score, 100)
    
    def _generate_fingerprint(self, alerts: List[Dict], attack_type: str) -> str:
        """
        Generate unique fingerprint for attack campaign tracking
        
        Format: SHA256(source_ip + attack_type + target_host)
        """
        source_ip = self._extract_source_ip(alerts[0]) if alerts else 'unknown'
        target_host = self._extract_target_host(alerts[0]) if alerts else 'unknown'
        
        fingerprint_string = f"{source_ip}:{attack_type}:{target_host}"
        return hashlib.sha256(fingerprint_string.encode()).hexdigest()
    
    def _extract_source_ip(self, alert: Dict) -> str:
        """Extract source IP from alert"""
        data = alert.get('data', {})
        return data.get('srcip', data.get('src_ip', 'unknown'))
    
    def _extract_target_host(self, alert: Dict) -> str:
        """Extract target host from alert"""
        agent = alert.get('agent', {})
        return agent.get('name', alert.get('host', 'unknown'))
    
    def _extract_user(self, alert: Dict) -> str:
        """Extract user from alert"""
        data = alert.get('data', {})
        return data.get('dstuser', data.get('user', 'unknown'))
    
    def _within_10_percent_of_window(self, alerts: List[Dict]) -> bool:
        """Check if alerts occur within 10% of time window"""
        if len(alerts) < 2:
            return True
        
        timestamps = []
        for alert in alerts:
            ts = self._parse_timestamp(alert.get('timestamp', ''))
            if ts:
                timestamps.append(ts)
        
        if len(timestamps) < 2:
            return False
        
        timestamps.sort()
        time_span = (timestamps[-1] - timestamps[0]).total_seconds()
        
        # Get attack type to determine time window
        attack_type = alerts[0].get('attack_type')
        time_window = self._get_time_window(attack_type)
        
        # Check if within 10% of time window
        return time_span <= (time_window * 0.1)
    
    def _shared_mitre_technique(self, alerts: List[Dict]) -> bool:
        """Check if alerts share MITRE techniques"""
        if not alerts:
            return False
        
        # Extract MITRE techniques from all alerts
        all_techniques = []
        for alert in alerts:
            rule = alert.get('rule', {})
            mitre = rule.get('mitre', {})
            techniques = mitre.get('technique', [])
            if techniques:
                all_techniques.extend(techniques)
        
        # Check if there's at least one common technique
        if not all_techniques:
            return False
        
        technique_counts = defaultdict(int)
        for technique in all_techniques:
            technique_counts[technique] += 1
        
        # If any technique appears more than once, there's a shared technique
        return any(count > 1 for count in technique_counts.values())
    
    def _parse_timestamp(self, timestamp_str: str) -> Optional[datetime]:
        """Parse timestamp string to datetime"""
        if not timestamp_str:
            return None
        
        try:
            # Handle ISO format with Z
            if timestamp_str.endswith('Z'):
                timestamp_str = timestamp_str.replace('Z', '+00:00')
            return datetime.fromisoformat(timestamp_str)
        except Exception as e:
            logger.warning(f"Failed to parse timestamp {timestamp_str}: {e}")
            return None
    
    def _get_time_window(self, attack_type: str) -> int:
        """Get time window for attack type (in seconds)"""
        # Check cache first (don't reload if recently loaded)
        if self._cache_timestamp and (datetime.utcnow() - self._cache_timestamp).total_seconds() < self._cache_ttl:
            if attack_type in self._time_window_cache:
                return self._time_window_cache[attack_type]
        else:
            # Reload from database if cache expired
            self._load_time_windows_from_db()
            if attack_type in self._time_window_cache:
                return self._time_window_cache[attack_type]
        
        # Use default from attack patterns
        if attack_type in self.ATTACK_PATTERNS:
            return self.ATTACK_PATTERNS[attack_type]['time_window']
        
        # Default fallback
        return 600  # 10 minutes
    
    def _get_min_threshold(self, attack_type: str) -> int:
        """Get minimum alert threshold for attack type"""
        if attack_type in self.ATTACK_PATTERNS:
            return self.ATTACK_PATTERNS[attack_type]['min_threshold']
        return 2  # Default threshold
    
    def _create_incident(self, alerts: List[Dict], attack_type: str, 
                        confidence: int, fingerprint: str) -> Dict[str, Any]:
        """Create incident from correlated alerts"""
        if not alerts:
            return None
        
        # Extract MITRE techniques and tactics
        techniques = set()
        tactics = set()
        for alert in alerts:
            rule = alert.get('rule', {})
            mitre = rule.get('mitre', {})
            
            alert_techniques = mitre.get('technique', [])
            if isinstance(alert_techniques, list):
                techniques.update(alert_techniques)
            elif alert_techniques:
                techniques.add(alert_techniques)
            
            alert_tactics = mitre.get('tactic', [])
            if isinstance(alert_tactics, list):
                tactics.update(alert_tactics)
            elif alert_tactics:
                tactics.add(alert_tactics)
        
        # Calculate risk score
        risk_score = self._calculate_incident_risk(alerts, attack_type)
        
        # Extract entities
        source_ips = list(set(self._extract_source_ip(a) for a in alerts if self._extract_source_ip(a) != 'unknown'))
        target_hosts = list(set(self._extract_target_host(a) for a in alerts if self._extract_target_host(a) != 'unknown'))
        users = list(set(self._extract_user(a) for a in alerts if self._extract_user(a) != 'unknown'))
        
        # Get timestamps
        timestamps = [self._parse_timestamp(a.get('timestamp', '')) for a in alerts]
        valid_timestamps = [ts for ts in timestamps if ts]
        
        first_seen = min(valid_timestamps).isoformat() if valid_timestamps else datetime.utcnow().isoformat()
        last_seen = max(valid_timestamps).isoformat() if valid_timestamps else datetime.utcnow().isoformat()
        
        # Generate incident ID (simplified for now)
        incident_id = f"INC-{datetime.utcnow().strftime('%Y-%m%d%H%M%S')}-{fingerprint[:8]}"
        
        return {
            'incident_id': incident_id,
            'attack_type': attack_type,
            'attack_fingerprint': fingerprint,
            'title': self._generate_incident_title(attack_type, len(alerts)),
            'description': self._generate_incident_description(attack_type, alerts),
            'severity': self._map_risk_to_severity(risk_score),
            'confidence_score': confidence,
            'risk_score': risk_score,
            'status': 'New',
            'alert_count': len(alerts),
            'first_seen': first_seen,
            'last_seen': last_seen,
            'mitre_techniques': list(techniques),
            'mitre_tactics': list(tactics),
            'source_ips': source_ips,
            'target_hosts': target_hosts,
            'users': users,
            'related_alerts': [self._get_alert_id(a) for a in alerts],
            'created_at': datetime.utcnow().isoformat()
        }
    
    def _get_alert_id(self, alert: Dict) -> str:
        """Extract alert ID from alert"""
        return alert.get('id', alert.get('event_id', 'unknown'))
    
    def _generate_incident_title(self, attack_type: str, alert_count: int) -> str:
        """Generate human-readable incident title"""
        titles = {
            'ssh_brute_force': f'SSH Brute Force Attack ({alert_count} attempts)',
            'web_attack': f'Web Application Attack ({alert_count} requests)',
            'windows_auth_failure': f'Windows Authentication Failure ({alert_count} attempts)',
            'privilege_escalation': f'Privilege Escalation Attempt ({alert_count} events)',
            'malware_detection': f'Malware Detection ({alert_count} indicators)',
            'file_integrity': f'File Integrity Violation ({alert_count} changes)',
            'vulnerability_exploit': f'Vulnerability Exploitation Attempt ({alert_count} events)',
            'firewall_block': f'Firewall Block Activity ({alert_count} events)',
            'network_scan': f'Network Reconnaissance Detected ({alert_count} events)',
        }
        return titles.get(attack_type, f'Security Incident: {attack_type[:40]} ({alert_count} alerts)')
    
    def _generate_incident_description(self, attack_type: str, alerts: List[Dict]) -> str:
        """Generate human-readable incident description"""
        source_ips = set(self._extract_source_ip(a) for a in alerts if self._extract_source_ip(a) != 'unknown')
        target_hosts = set(self._extract_target_host(a) for a in alerts if self._extract_target_host(a) != 'unknown')
        
        source_str = f"from {', '.join(list(source_ips)[:3])}" if source_ips else ""
        target_str = f"targeting {', '.join(list(target_hosts)[:3])}" if target_hosts else ""
        
        descriptions = {
            'ssh_brute_force': f'SSH brute force attack detected {source_str} {target_str}',
            'web_attack': f'Web application attack detected {source_str} {target_str}',
            'windows_auth_failure': f'Windows authentication failures detected {source_str} {target_str}',
            'privilege_escalation': f'Privilege escalation attempts detected {target_str}',
            'malware_detection': f'Malware activity detected {target_str}',
            'file_integrity': f'File integrity violations detected {target_str}',
            'vulnerability_exploit': f'Vulnerability exploitation attempts detected {source_str} {target_str}',
            'firewall_block': f'Firewall blocking activity detected {source_str} {target_str}',
            'network_scan': f'Network reconnaissance/scanning detected {source_str} {target_str}',
        }
        
        return descriptions.get(attack_type, f'Security incident: {attack_type}').strip()
    
    def _calculate_incident_risk(self, alerts: List[Dict], attack_type: str) -> int:
        """Calculate risk score for incident"""
        # Base score from alert risk scores
        alert_risks = [alert.get('risk_score', 50) for alert in alerts]
        avg_alert_risk = sum(alert_risks) / len(alert_risks) if alert_risks else 50
        
        # Apply attack type multiplier
        multiplier = 1.0
        if attack_type in self.ATTACK_PATTERNS:
            multiplier = self.ATTACK_PATTERNS[attack_type].get('risk_multiplier', 1.0)
        
        # Calculate base risk
        base_risk = avg_alert_risk * multiplier
        
        # Bonus for high alert count
        if len(alerts) > 10:
            base_risk = min(base_risk * 1.2, 100)
        elif len(alerts) > 5:
            base_risk = min(base_risk * 1.1, 100)
        
        return min(int(base_risk), 100)
    
    def _map_risk_to_severity(self, risk_score: int) -> str:
        """Map risk score to severity"""
        if risk_score >= 80:
            return 'Critical'
        elif risk_score >= 60:
            return 'High'
        elif risk_score >= 40:
            return 'Medium'
        return 'Low'
    
    # Configuration methods
    
    def configure_time_window(self, attack_type: str, seconds: int) -> None:
        """
        Configure time window for attack type
        
        Args:
            attack_type: Attack type identifier
            seconds: Time window in seconds
        """
        if seconds <= 0:
            raise ValueError("Time window must be positive")
        
        # Save to database
        success = self._save_time_window_to_db(attack_type, seconds)
        
        if success:
            # Update cache immediately and refresh timestamp
            self._time_window_cache[attack_type] = seconds
            self._cache_timestamp = datetime.utcnow()
            logger.info(f"Configured time window for {attack_type}: {seconds} seconds")
        else:
            raise RuntimeError(f"Failed to save time window configuration for {attack_type}")
    
    def get_time_window_config(self) -> Dict[str, int]:
        """Get all time window configurations"""
        # Reload from database
        self._load_time_windows_from_db()
        
        config = {}
        for attack_type in self.ATTACK_PATTERNS:
            config[attack_type] = self._get_time_window(attack_type)
        
        # Include any custom attack types from database
        for attack_type in self._time_window_cache:
            if attack_type not in config:
                config[attack_type] = self._time_window_cache[attack_type]
        
        return config
    
    def configure_threshold(self, attack_type: str, min_alerts: int) -> None:
        """
        Configure minimum alert threshold for attack type
        
        Args:
            attack_type: Attack type identifier
            min_alerts: Minimum number of alerts required
        """
        if min_alerts <= 0:
            raise ValueError("Minimum threshold must be positive")
        
        if attack_type in self.ATTACK_PATTERNS:
            self.ATTACK_PATTERNS[attack_type]['min_threshold'] = min_alerts
            logger.info(f"Configured threshold for {attack_type}: {min_alerts} alerts")
        else:
            logger.warning(f"Unknown attack type: {attack_type}")
    
    def add_custom_rule(self, rule_name: str, rule_config: Dict[str, Any]) -> None:
        """
        Add custom correlation rule
        
        Args:
            rule_name: Name of the custom rule
            rule_config: Rule configuration with time_window, min_threshold, etc.
        """
        required_fields = ['time_window', 'min_threshold']
        for field in required_fields:
            if field not in rule_config:
                raise ValueError(f"Missing required field: {field}")
        
        self._custom_rules[rule_name] = rule_config
        logger.info(f"Added custom correlation rule: {rule_name}")
    
    def get_correlation_stats(self) -> Dict[str, Any]:
        """Get correlation engine statistics"""
        return {
            'attack_patterns': len(self.ATTACK_PATTERNS),
            'custom_rules': len(self._custom_rules),
            'time_window_overrides': len(self._time_window_cache),
            'supported_attack_types': list(self.ATTACK_PATTERNS.keys())
        }
    
    def _incident_dataclass_to_dict(self, incident_data) -> Dict[str, Any]:
        """
        Convert IncidentData dataclass to dictionary format
        
        Args:
            incident_data: IncidentData dataclass from IncidentManager
            
        Returns:
            Dictionary representation of incident
            
        Requirements: 8.3-8.6
        """
        return {
            'incident_id': incident_data.incident_id,
            'attack_type': incident_data.attack_type,
            'attack_fingerprint': incident_data.attack_fingerprint,
            'title': incident_data.title,
            'description': incident_data.description,
            'severity': incident_data.severity,
            'priority': incident_data.priority,
            'confidence_score': incident_data.confidence_score,
            'risk_score': incident_data.risk_score,
            'status': incident_data.status,
            'alert_count': incident_data.alert_count,
            'first_seen': incident_data.first_alert_at.isoformat() if incident_data.first_alert_at and hasattr(incident_data.first_alert_at, 'isoformat') else str(incident_data.first_alert_at) if incident_data.first_alert_at else None,
            'last_seen': incident_data.last_alert_at.isoformat() if incident_data.last_alert_at and hasattr(incident_data.last_alert_at, 'isoformat') else str(incident_data.last_alert_at) if incident_data.last_alert_at else None,
            'mitre_techniques': incident_data.mitre_techniques or [],
            'mitre_tactics': incident_data.mitre_tactics or [],
            'source_ips': [],  # Would need to query from incident_alerts table
            'target_hosts': [],  # Would need to query from incident_alerts table
            'users': [],  # Would need to query from incident_alerts table
            'related_alerts': [],  # Would need to query from incident_alerts table
            'created_at': incident_data.created_at.isoformat() if incident_data.created_at and hasattr(incident_data.created_at, 'isoformat') else str(incident_data.created_at) if incident_data.created_at else None,
            'updated_at': incident_data.updated_at.isoformat() if incident_data.updated_at and hasattr(incident_data.updated_at, 'isoformat') else str(incident_data.updated_at) if incident_data.updated_at else None,
            'assigned_to': incident_data.assigned_to,
            'closed_at': incident_data.closed_at.isoformat() if incident_data.closed_at and hasattr(incident_data.closed_at, 'isoformat') else str(incident_data.closed_at) if incident_data.closed_at else None,
            'escalation_count': incident_data.escalation_count,
            'last_escalated_at': incident_data.last_escalated_at.isoformat() if incident_data.last_escalated_at and hasattr(incident_data.last_escalated_at, 'isoformat') else str(incident_data.last_escalated_at) if incident_data.last_escalated_at else None
        }
