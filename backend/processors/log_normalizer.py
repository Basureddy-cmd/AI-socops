"""
Module 2: Normalization Engine
Converts all logs into a common format
"""
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class LogNormalizer:
    """Normalizes logs from different sources into unified format"""
    
    SEVERITY_MAP = {
        range(0, 4): "low",
        range(4, 7): "medium",
        range(7, 11): "high",
        range(11, 16): "critical"
    }
    
    def normalize_alert(self, raw_alert: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize Wazuh alert to common format"""
        try:
            normalized = {
                "event_id": raw_alert.get("id", ""),
                "event_type": self._determine_event_type(raw_alert),
                "timestamp": raw_alert.get("timestamp", ""),
                "source_ip": self._extract_source_ip(raw_alert),
                "destination_ip": self._extract_dest_ip(raw_alert),
                "host": raw_alert.get("agent", {}).get("name", "unknown"),
                "agent_id": raw_alert.get("agent", {}).get("id", ""),
                "rule_id": raw_alert.get("rule", {}).get("id", ""),
                "rule_description": raw_alert.get("rule", {}).get("description", ""),
                "rule_level": raw_alert.get("rule", {}).get("level", 0),
                "severity": self._map_severity(raw_alert.get("rule", {}).get("level", 0)),
                "mitre_tactics": raw_alert.get("rule", {}).get("mitre", {}).get("tactic", []),
                "mitre_techniques": raw_alert.get("rule", {}).get("mitre", {}).get("id", []),
                "user": self._extract_user(raw_alert),
                "process": self._extract_process(raw_alert),
                "file_path": self._extract_file_path(raw_alert),
                "raw_data": raw_alert
            }
            return normalized
        except Exception as e:
            logger.error(f"Normalization failed: {e}")
            return {}
    
    def _determine_event_type(self, alert: Dict) -> str:
        """Determine event type from alert"""
        groups = alert.get("rule", {}).get("groups", [])
        
        if "authentication" in groups:
            return "authentication"
        elif "syscheck" in groups:
            return "file_integrity"
        elif "vulnerability-detector" in groups:
            return "vulnerability"
        elif "web" in groups or "attack" in groups:
            return "attack"
        elif "firewall" in groups:
            return "network"
        else:
            return "security_event"
    
    def _extract_source_ip(self, alert: Dict) -> Optional[str]:
        """Extract source IP from various fields"""
        data = alert.get("data", {})
        return (data.get("srcip") or 
                data.get("src_ip") or 
                alert.get("srcip"))
    
    def _extract_dest_ip(self, alert: Dict) -> Optional[str]:
        """Extract destination IP"""
        data = alert.get("data", {})
        return data.get("dstip") or data.get("dst_ip")
    
    def _map_severity(self, level: int) -> str:
        """Map rule level to severity"""
        for level_range, severity in self.SEVERITY_MAP.items():
            if level in level_range:
                return severity
        return "low"
    
    def _extract_user(self, alert: Dict) -> Optional[str]:
        """Extract username from alert"""
        data = alert.get("data", {})
        return data.get("dstuser") or data.get("win", {}).get("eventdata", {}).get("targetUserName")
    
    def _extract_process(self, alert: Dict) -> Optional[str]:
        """Extract process information"""
        data = alert.get("data", {})
        return data.get("win", {}).get("eventdata", {}).get("image")
    
    def _extract_file_path(self, alert: Dict) -> Optional[str]:
        """Extract file path from FIM events"""
        syscheck = alert.get("syscheck", {})
        return syscheck.get("path")
