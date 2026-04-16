"""
Module 4: Detection Engine
Rule-based threat detection
"""
from typing import List, Dict, Any
from collections import Counter
import logging

logger = logging.getLogger(__name__)


class DetectionEngine:
    """Rule-based threat detection system"""
    
    DETECTION_RULES = {
        "brute_force": {
            "rule_ids": ["5710", "5503"],
            "threshold": 10,
            "time_window": 300,  # 5 minutes
            "severity": "high"
        },
        "privilege_escalation": {
            "keywords": ["sudo", "privilege", "administrator"],
            "threshold": 3,
            "severity": "critical"
        },
        "suspicious_command": {
            "rule_ids": ["100002", "100003"],
            "keywords": ["powershell", "cmd.exe", "bash"],
            "threshold": 5,
            "severity": "medium"
        },
        "file_tampering": {
            "rule_ids": ["550", "553", "554"],
            "threshold": 50,
            "severity": "high"
        },
        "malware_detection": {
            "keywords": ["malware", "virus", "trojan", "rootkit"],
            "threshold": 1,
            "severity": "critical"
        }
    }
    
    def detect_threats(self, alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Run detection rules on alerts"""
        detections = []
        
        for detection_name, rule in self.DETECTION_RULES.items():
            result = self._apply_detection_rule(detection_name, rule, alerts)
            if result:
                detections.extend(result)
        
        return detections
    
    def _apply_detection_rule(self, name: str, rule: Dict, 
                              alerts: List[Dict]) -> List[Dict[str, Any]]:
        """Apply single detection rule"""
        matched_alerts = []
        
        for alert in alerts:
            if self._alert_matches_rule(alert, rule):
                matched_alerts.append(alert)
        
        # Check threshold
        if len(matched_alerts) >= rule.get("threshold", 1):
            return [self._create_detection(name, rule, matched_alerts)]
        
        return []
    
    def _alert_matches_rule(self, alert: Dict, rule: Dict) -> bool:
        """Check if alert matches detection rule"""
        rule_id = str(alert.get("rule_id", ""))
        description = alert.get("rule_description", "").lower()
        
        # Check rule IDs
        if "rule_ids" in rule:
            if rule_id in rule["rule_ids"]:
                return True
        
        # Check keywords
        if "keywords" in rule:
            for keyword in rule["keywords"]:
                if keyword.lower() in description:
                    return True
        
        return False
    
    def _create_detection(self, name: str, rule: Dict, 
                         alerts: List[Dict]) -> Dict[str, Any]:
        """Create detection result"""
        hosts = list(set(a.get("host", "unknown") for a in alerts))
        
        return {
            "detection_name": name,
            "detection_type": name.replace("_", " ").title(),
            "severity": rule.get("severity", "medium"),
            "alert_count": len(alerts),
            "affected_hosts": hosts,
            "first_seen": min(a.get("timestamp", "") for a in alerts),
            "last_seen": max(a.get("timestamp", "") for a in alerts),
            "rule_ids": list(set(str(a.get("rule_id")) for a in alerts)),
            "description": self._generate_detection_description(name, len(alerts), hosts)
        }
    
    def _generate_detection_description(self, name: str, count: int, hosts: List[str]) -> str:
        """Generate detection description"""
        host_str = hosts[0] if len(hosts) == 1 else f"{len(hosts)} hosts"
        return f"{name.replace('_', ' ').title()} detected: {count} events on {host_str}"
