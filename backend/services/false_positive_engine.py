"""
False Positive Learning Engine
Enterprise SOC-grade Alert Suppression System

Implements safe false positive learning with:
- Pattern-based suppression rules
- Confidence scoring
- Human confirmation thresholds
- Expiration controls
- Audit trails

Based on enterprise SIEM platforms like Splunk ES, QRadar, Elastic Security
"""
import logging
import hashlib
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import sqlite3
import os

logger = logging.getLogger(__name__)

class SuppressionAction(Enum):
    NONE = "none"
    FLAG = "flag"  # Mark as likely false positive
    SUPPRESS = "suppress"  # Auto-suppress

@dataclass
class FalsePositivePattern:
    """False positive pattern definition"""
    pattern_id: str
    rule_id: str
    source_ip: Optional[str] = None
    destination_ip: Optional[str] = None
    username: Optional[str] = None
    process_name: Optional[str] = None
    source_subnet: Optional[str] = None
    created_by: str = "system"
    created_time: datetime = None
    confidence: float = 0.0
    confirmation_count: int = 1
    last_seen: datetime = None
    expires_at: datetime = None
    is_active: bool = True

@dataclass
class SuppressionResult:
    """Result of false positive check"""
    action: SuppressionAction
    confidence: float
    pattern_id: Optional[str] = None
    reason: str = ""
    requires_confirmation: bool = False

class FalsePositiveLearningEngine:
    """
    Enterprise-grade False Positive Learning Engine
    
    Features:
    - Safe pattern learning with confirmation thresholds
    - Confidence-based suppression
    - Automatic pattern expiration
    - Audit trail maintenance
    - Similarity detection
    """
    
    def __init__(self, db_path: str = "false_positive_patterns.db"):
        self.db_path = db_path
        self._init_database()
        
        # Safety thresholds (configurable)
        self.CONFIRMATION_THRESHOLD = 3  # Require 3 confirmations before auto-suppress
        self.FLAG_CONFIDENCE = 0.7      # 70% confidence to flag as likely FP
        self.SUPPRESS_CONFIDENCE = 0.9   # 90% confidence to auto-suppress
        self.PATTERN_EXPIRY_DAYS = 30    # Patterns expire after 30 days
        
    def _init_database(self):
        """Initialize SQLite database for pattern storage"""
        try:
            # Use WAL mode + busy_timeout for better concurrency under multi-threaded access.
            conn = sqlite3.connect(self.db_path, timeout=10, isolation_level=None)
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA busy_timeout=10000;")
            cursor = conn.cursor()
            
            # Create false positive patterns table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS false_positive_patterns (
                    pattern_id TEXT PRIMARY KEY,
                    rule_id TEXT NOT NULL,
                    source_ip TEXT,
                    destination_ip TEXT,
                    username TEXT,
                    process_name TEXT,
                    source_subnet TEXT,
                    created_by TEXT NOT NULL,
                    created_time TIMESTAMP NOT NULL,
                    confidence REAL NOT NULL,
                    confirmation_count INTEGER DEFAULT 1,
                    last_seen TIMESTAMP,
                    expires_at TIMESTAMP,
                    is_active BOOLEAN DEFAULT 1,
                    pattern_hash TEXT NOT NULL
                )
            ''')
            
            # Create suppression audit log
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS suppression_audit (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alert_id TEXT NOT NULL,
                    pattern_id TEXT,
                    action TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    analyst TEXT,
                    timestamp TIMESTAMP NOT NULL,
                    alert_data TEXT
                )
            ''')
            
            # Create confirmation tracking
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS pattern_confirmations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pattern_id TEXT NOT NULL,
                    alert_id TEXT NOT NULL,
                    analyst TEXT NOT NULL,
                    confirmed_at TIMESTAMP NOT NULL,
                    FOREIGN KEY (pattern_id) REFERENCES false_positive_patterns (pattern_id)
                )
            ''')
            
            conn.commit()
            conn.close()
            
            logger.info("False positive learning database initialized")
            
        except Exception as e:
            logger.error(f"Error initializing FP database: {str(e)}")
            raise
    
    def learn_false_positive(self, alert_data: Dict, analyst: str) -> str:
        """
        Learn from a false positive alert
        
        Args:
            alert_data: Alert information
            analyst: Analyst who marked it as FP
            
        Returns:
            pattern_id: ID of created/updated pattern
        """
        try:
            # Extract pattern features
            pattern = self._extract_pattern(alert_data, analyst)
            
            # Check if similar pattern exists
            existing_pattern = self._find_similar_pattern(pattern)
            
            if existing_pattern:
                # Update existing pattern
                pattern_id = self._update_pattern(existing_pattern, pattern, analyst)
                logger.info(f"Updated existing FP pattern {pattern_id}")
            else:
                # Create new pattern
                pattern_id = self._create_pattern(pattern)
                logger.info(f"Created new FP pattern {pattern_id}")
            
            # Log the learning event
            self._log_suppression_event(
                alert_data.get('alert_id', 'unknown'),
                pattern_id,
                'learned',
                1.0,
                analyst,
                alert_data
            )
            
            return pattern_id
            
        except Exception as e:
            logger.error(f"Error learning false positive: {str(e)}")
            raise
    
    def check_false_positive(
        self,
        alert_data: Dict,
        log_event: bool = True,
        update_last_seen: bool = True,
        active_patterns: Optional[List['FalsePositivePattern']] = None,
    ) -> SuppressionResult:
        """
        Check if alert matches false positive patterns
        
        Args:
            alert_data: Alert to check
            
        Returns:
            SuppressionResult with action and confidence
        """
        try:
            # Find matching patterns (optionally from preloaded set for bulk triage speed)
            if active_patterns is None:
                matches = self._find_matching_patterns(alert_data)
            else:
                matches = []
                for pattern in active_patterns:
                    confidence = self._calculate_match_confidence(pattern, alert_data)
                    if confidence > 0:
                        matches.append({
                            'pattern_id': pattern.pattern_id,
                            'pattern': pattern,
                            'confidence': confidence
                        })
            
            if not matches:
                return SuppressionResult(
                    action=SuppressionAction.NONE,
                    confidence=0.0,
                    reason="No matching patterns found"
                )
            
            # Calculate best match
            best_match = max(matches, key=lambda x: x['confidence'])
            confidence = best_match['confidence']
            pattern_id = best_match['pattern_id']
            pattern = best_match['pattern']
            
            # Determine action based on confidence and confirmation count
            if confidence >= self.SUPPRESS_CONFIDENCE and pattern.confirmation_count >= self.CONFIRMATION_THRESHOLD:
                action = SuppressionAction.SUPPRESS
                reason = f"Auto-suppressed (confidence: {confidence:.2f}, confirmations: {pattern.confirmation_count})"
                requires_confirmation = False
            elif confidence >= self.FLAG_CONFIDENCE:
                action = SuppressionAction.FLAG
                reason = f"Flagged as likely false positive (confidence: {confidence:.2f})"
                requires_confirmation = pattern.confirmation_count < self.CONFIRMATION_THRESHOLD
            else:
                action = SuppressionAction.NONE
                reason = f"Low confidence match (confidence: {confidence:.2f})"
                requires_confirmation = False
            
            # NOTE: During high-volume triage reads, callers should disable writes
            # (update_last_seen/log_event) to avoid SQLite writer contention.
            if update_last_seen:
                self._update_pattern_last_seen(pattern_id)
            if log_event:
                self._log_suppression_event(
                    alert_data.get('alert_id', 'unknown'),
                    pattern_id,
                    action.value,
                    confidence,
                    'system',
                    alert_data
                )
            
            return SuppressionResult(
                action=action,
                confidence=confidence,
                pattern_id=pattern_id,
                reason=reason,
                requires_confirmation=requires_confirmation
            )
            
        except Exception as e:
            logger.error(f"Error checking false positive: {str(e)}")
            return SuppressionResult(
                action=SuppressionAction.NONE,
                confidence=0.0,
                reason=f"Error during check: {str(e)}"
            )
    
    def confirm_false_positive(self, pattern_id: str, alert_id: str, analyst: str) -> bool:
        """
        Confirm a false positive pattern
        
        Args:
            pattern_id: Pattern to confirm
            alert_id: Alert that triggered the confirmation
            analyst: Analyst confirming
            
        Returns:
            bool: Success status
        """
        try:
            conn = sqlite3.connect(self.db_path, timeout=10)
            cursor = conn.cursor()
            
            # Add confirmation record
            cursor.execute('''
                INSERT INTO pattern_confirmations (pattern_id, alert_id, analyst, confirmed_at)
                VALUES (?, ?, ?, ?)
            ''', (pattern_id, alert_id, analyst, datetime.utcnow()))
            
            # Update pattern confirmation count
            cursor.execute('''
                UPDATE false_positive_patterns 
                SET confirmation_count = confirmation_count + 1,
                    last_seen = ?
                WHERE pattern_id = ?
            ''', (datetime.utcnow(), pattern_id))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Confirmed FP pattern {pattern_id} by {analyst}")
            return True
            
        except Exception as e:
            logger.error(f"Error confirming false positive: {str(e)}")
            return False
    
    def get_active_patterns(self) -> List[FalsePositivePattern]:
        """Get all active false positive patterns"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=10)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM false_positive_patterns 
                WHERE is_active = 1 AND (expires_at IS NULL OR expires_at > ?)
                ORDER BY confidence DESC
            ''', (datetime.utcnow(),))
            
            patterns = []
            for row in cursor.fetchall():
                pattern = FalsePositivePattern(
                    pattern_id=row[0],
                    rule_id=row[1],
                    source_ip=row[2],
                    destination_ip=row[3],
                    username=row[4],
                    process_name=row[5],
                    source_subnet=row[6],
                    created_by=row[7],
                    created_time=datetime.fromisoformat(row[8]) if row[8] else None,
                    confidence=row[9],
                    confirmation_count=row[10],
                    last_seen=datetime.fromisoformat(row[11]) if row[11] else None,
                    expires_at=datetime.fromisoformat(row[12]) if row[12] else None,
                    is_active=bool(row[13])
                )
                patterns.append(pattern)
            
            conn.close()
            return patterns
            
        except Exception as e:
            logger.error(f"Error getting active patterns: {str(e)}")
            return []
    
    def expire_old_patterns(self) -> int:
        """Expire old patterns and return count of expired patterns"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=10)
            cursor = conn.cursor()
            
            # Expire patterns older than threshold
            cursor.execute('''
                UPDATE false_positive_patterns 
                SET is_active = 0 
                WHERE expires_at < ? AND is_active = 1
            ''', (datetime.utcnow(),))
            
            expired_count = cursor.rowcount
            conn.commit()
            conn.close()
            
            if expired_count > 0:
                logger.info(f"Expired {expired_count} old FP patterns")
            
            return expired_count
            
        except Exception as e:
            logger.error(f"Error expiring patterns: {str(e)}")
            return 0
    
    def get_suppression_stats(self) -> Dict:
        """Get suppression statistics"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=10)
            cursor = conn.cursor()
            
            # Get pattern counts
            cursor.execute('SELECT COUNT(*) FROM false_positive_patterns WHERE is_active = 1')
            active_patterns = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM false_positive_patterns WHERE is_active = 0')
            expired_patterns = cursor.fetchone()[0]
            
            # Get suppression counts (last 30 days)
            thirty_days_ago = datetime.utcnow() - timedelta(days=30)
            cursor.execute('''
                SELECT action, COUNT(*) FROM suppression_audit 
                WHERE timestamp > ? 
                GROUP BY action
            ''', (thirty_days_ago,))
            
            action_counts = dict(cursor.fetchall())
            
            # Get top patterns by usage
            cursor.execute('''
                SELECT p.pattern_id, p.rule_id, p.confidence, p.confirmation_count,
                       COUNT(a.id) as usage_count
                FROM false_positive_patterns p
                LEFT JOIN suppression_audit a ON p.pattern_id = a.pattern_id
                WHERE p.is_active = 1 AND a.timestamp > ?
                GROUP BY p.pattern_id
                ORDER BY usage_count DESC
                LIMIT 10
            ''', (thirty_days_ago,))
            
            top_patterns = []
            for row in cursor.fetchall():
                top_patterns.append({
                    'pattern_id': row[0],
                    'rule_id': row[1],
                    'confidence': row[2],
                    'confirmation_count': row[3],
                    'usage_count': row[4]
                })
            
            conn.close()
            
            return {
                'active_patterns': active_patterns,
                'expired_patterns': expired_patterns,
                'action_counts': action_counts,
                'top_patterns': top_patterns,
                'thresholds': {
                    'confirmation_threshold': self.CONFIRMATION_THRESHOLD,
                    'flag_confidence': self.FLAG_CONFIDENCE,
                    'suppress_confidence': self.SUPPRESS_CONFIDENCE,
                    'expiry_days': self.PATTERN_EXPIRY_DAYS
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting suppression stats: {str(e)}")
            return {}
    
    def _extract_pattern(self, alert_data: Dict, analyst: str) -> FalsePositivePattern:
        """Extract pattern features from alert data"""
        
        # Calculate expiration time
        expires_at = datetime.utcnow() + timedelta(days=self.PATTERN_EXPIRY_DAYS)
        
        pattern = FalsePositivePattern(
            pattern_id="",  # Will be generated
            rule_id=alert_data.get('rule_id', ''),
            source_ip=alert_data.get('source_ip'),
            destination_ip=alert_data.get('destination_ip'),
            username=alert_data.get('username'),
            process_name=alert_data.get('process_name'),
            source_subnet=self._get_subnet(alert_data.get('source_ip')),
            created_by=analyst,
            created_time=datetime.utcnow(),
            confidence=0.8,  # Initial confidence
            expires_at=expires_at
        )
        
        # Generate pattern ID based on features
        pattern.pattern_id = self._generate_pattern_id(pattern)
        
        return pattern
    
    def _generate_pattern_id(self, pattern: FalsePositivePattern) -> str:
        """Generate unique pattern ID based on features"""
        features = [
            pattern.rule_id,
            pattern.source_ip or '',
            pattern.destination_ip or '',
            pattern.username or '',
            pattern.process_name or '',
            pattern.source_subnet or ''
        ]
        
        feature_string = '|'.join(features)
        return hashlib.sha256(feature_string.encode()).hexdigest()[:16]
    
    def _get_subnet(self, ip: str) -> Optional[str]:
        """Get /24 subnet from IP address"""
        if not ip:
            return None
        
        try:
            parts = ip.split('.')
            if len(parts) == 4:
                return f"{parts[0]}.{parts[1]}.{parts[2]}.0/24"
        except:
            pass
        
        return None
    
    def _find_similar_pattern(self, pattern: FalsePositivePattern) -> Optional[FalsePositivePattern]:
        """Find existing similar pattern"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=10)
            cursor = conn.cursor()
            
            # Look for exact match first
            cursor.execute('''
                SELECT * FROM false_positive_patterns 
                WHERE pattern_id = ? AND is_active = 1
            ''', (pattern.pattern_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return FalsePositivePattern(
                    pattern_id=row[0],
                    rule_id=row[1],
                    source_ip=row[2],
                    destination_ip=row[3],
                    username=row[4],
                    process_name=row[5],
                    source_subnet=row[6],
                    created_by=row[7],
                    created_time=datetime.fromisoformat(row[8]) if row[8] else None,
                    confidence=row[9],
                    confirmation_count=row[10],
                    last_seen=datetime.fromisoformat(row[11]) if row[11] else None,
                    expires_at=datetime.fromisoformat(row[12]) if row[12] else None,
                    is_active=bool(row[13])
                )
            
            return None
            
        except Exception as e:
            logger.error(f"Error finding similar pattern: {str(e)}")
            return None
    
    def _create_pattern(self, pattern: FalsePositivePattern) -> str:
        """Create new false positive pattern"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=10)
            cursor = conn.cursor()
            
            pattern_hash = self._generate_pattern_id(pattern)
            
            cursor.execute('''
                INSERT INTO false_positive_patterns 
                (pattern_id, rule_id, source_ip, destination_ip, username, process_name, 
                 source_subnet, created_by, created_time, confidence, confirmation_count,
                 expires_at, is_active, pattern_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                pattern.pattern_id, pattern.rule_id, pattern.source_ip, pattern.destination_ip,
                pattern.username, pattern.process_name, pattern.source_subnet, pattern.created_by,
                pattern.created_time, pattern.confidence, pattern.confirmation_count,
                pattern.expires_at, pattern.is_active, pattern_hash
            ))
            
            conn.commit()
            conn.close()
            
            return pattern.pattern_id
            
        except Exception as e:
            logger.error(f"Error creating pattern: {str(e)}")
            raise
    
    def _update_pattern(self, existing: FalsePositivePattern, new: FalsePositivePattern, analyst: str) -> str:
        """Update existing pattern with new confirmation"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Increase confidence and confirmation count
            new_confidence = min(existing.confidence + 0.1, 1.0)
            new_count = existing.confirmation_count + 1
            
            cursor.execute('''
                UPDATE false_positive_patterns 
                SET confidence = ?, confirmation_count = ?, last_seen = ?
                WHERE pattern_id = ?
            ''', (new_confidence, new_count, datetime.utcnow(), existing.pattern_id))
            
            conn.commit()
            conn.close()
            
            return existing.pattern_id
            
        except Exception as e:
            logger.error(f"Error updating pattern: {str(e)}")
            raise
    
    def _find_matching_patterns(self, alert_data: Dict) -> List[Dict]:
        """Find patterns that match the alert"""
        try:
            patterns = self.get_active_patterns()
            matches = []
            
            for pattern in patterns:
                confidence = self._calculate_match_confidence(pattern, alert_data)
                if confidence > 0:
                    matches.append({
                        'pattern_id': pattern.pattern_id,
                        'pattern': pattern,
                        'confidence': confidence
                    })
            
            return matches
            
        except Exception as e:
            logger.error(f"Error finding matching patterns: {str(e)}")
            return []
    
    def _calculate_match_confidence(self, pattern: FalsePositivePattern, alert_data: Dict) -> float:
        """Calculate confidence score for pattern match"""
        score = 0.0
        total_weight = 0.0
        
        # Rule ID match (highest weight)
        if pattern.rule_id and alert_data.get('rule_id') == pattern.rule_id:
            score += 0.4
        total_weight += 0.4
        
        # Source IP exact match
        if pattern.source_ip and alert_data.get('source_ip') == pattern.source_ip:
            score += 0.3
        elif pattern.source_subnet and self._ip_in_subnet(alert_data.get('source_ip'), pattern.source_subnet):
            score += 0.2  # Subnet match gets lower score
        total_weight += 0.3
        
        # Username match
        if pattern.username and alert_data.get('username') == pattern.username:
            score += 0.2
        total_weight += 0.2
        
        # Process name match
        if pattern.process_name and alert_data.get('process_name') == pattern.process_name:
            score += 0.1
        total_weight += 0.1
        
        # Normalize score
        if total_weight > 0:
            confidence = score / total_weight
            # Apply pattern's base confidence
            return confidence * pattern.confidence
        
        return 0.0
    
    def _ip_in_subnet(self, ip: str, subnet: str) -> bool:
        """Check if IP is in subnet (simple /24 check)"""
        if not ip or not subnet:
            return False
        
        try:
            if '/24' in subnet:
                subnet_base = subnet.split('/')[0]
                ip_parts = ip.split('.')
                subnet_parts = subnet_base.split('.')
                
                return (ip_parts[0] == subnet_parts[0] and 
                       ip_parts[1] == subnet_parts[1] and 
                       ip_parts[2] == subnet_parts[2])
        except:
            pass
        
        return False
    
    def _update_pattern_last_seen(self, pattern_id: str):
        """Update pattern last seen timestamp"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE false_positive_patterns 
                SET last_seen = ? 
                WHERE pattern_id = ?
            ''', (datetime.utcnow(), pattern_id))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error updating pattern last seen: {str(e)}")
    
    def _log_suppression_event(self, alert_id: str, pattern_id: Optional[str], 
                              action: str, confidence: float, analyst: str, alert_data: Dict):
        """Log suppression event for audit trail"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO suppression_audit 
                (alert_id, pattern_id, action, confidence, analyst, timestamp, alert_data)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                alert_id, pattern_id, action, confidence, analyst, 
                datetime.utcnow(), json.dumps(alert_data)
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error logging suppression event: {str(e)}")


# Global instance
false_positive_engine = FalsePositiveLearningEngine()