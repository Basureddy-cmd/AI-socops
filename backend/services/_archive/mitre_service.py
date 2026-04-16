"""
Module 8: MITRE ATT&CK Mapping Service
Maps alerts to MITRE ATT&CK framework
"""
from typing import List, Dict, Any
from collections import Counter, defaultdict
import logging

logger = logging.getLogger(__name__)


class MitreService:
    """MITRE ATT&CK framework integration"""
    
    # MITRE ATT&CK Tactics (simplified mapping)
    TACTICS = {
        "TA0001": "Initial Access",
        "TA0002": "Execution",
        "TA0003": "Persistence",
        "TA0004": "Privilege Escalation",
        "TA0005": "Defense Evasion",
        "TA0006": "Credential Access",
        "TA0007": "Discovery",
        "TA0008": "Lateral Movement",
        "TA0009": "Collection",
        "TA0010": "Exfiltration",
        "TA0011": "Command and Control",
        "TA0040": "Impact"
    }
    
    def analyze_mitre_coverage(self, alerts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze MITRE ATT&CK coverage from alerts"""
        techniques = self._extract_techniques(alerts)
        tactics = self._extract_tactics(alerts)
        
        return {
            "technique_summary": self._summarize_techniques(techniques, alerts),
            "tactic_summary": self._summarize_tactics(tactics),
            "technique_timeline": self._build_technique_timeline(alerts),
            "coverage_matrix": self._build_coverage_matrix(techniques, tactics),
            "top_techniques": self._get_top_techniques(techniques, alerts)
        }
    
    def _extract_techniques(self, alerts: List[Dict]) -> List[str]:
        """Extract all MITRE techniques from alerts"""
        techniques = []
        for alert in alerts:
            techs = alert.get("mitre_techniques", [])
            if isinstance(techs, list):
                techniques.extend(techs)
        return techniques
    
    def _extract_tactics(self, alerts: List[Dict]) -> List[str]:
        """Extract all MITRE tactics from alerts"""
        tactics = []
        for alert in alerts:
            tacts = alert.get("mitre_tactics", [])
            if isinstance(tacts, list):
                tactics.extend(tacts)
        return tactics
    
    def _summarize_techniques(self, techniques: List[str], 
                              alerts: List[Dict]) -> List[Dict[str, Any]]:
        """Summarize technique occurrences"""
        technique_counts = Counter(techniques)
        
        summary = []
        for technique, count in technique_counts.most_common(20):
            # Get associated alerts
            related_alerts = [
                a for a in alerts 
                if technique in a.get("mitre_techniques", [])
            ]
            
            hosts = list(set(a.get("host") for a in related_alerts))
            
            summary.append({
                "technique_id": technique,
                "technique_name": self._get_technique_name(technique),
                "count": count,
                "affected_hosts": hosts[:5],  # Top 5 hosts
                "severity": self._calculate_technique_severity(related_alerts)
            })
        
        return summary
    
    def _summarize_tactics(self, tactics: List[str]) -> List[Dict[str, Any]]:
        """Summarize tactic occurrences"""
        tactic_counts = Counter(tactics)
        
        summary = []
        for tactic, count in tactic_counts.most_common():
            summary.append({
                "tactic_id": tactic,
                "tactic_name": self.TACTICS.get(tactic, tactic),
                "count": count,
                "percentage": 0  # Will be calculated
            })
        
        total = sum(tactic_counts.values())
        for item in summary:
            item["percentage"] = round((item["count"] / total * 100), 2) if total > 0 else 0
        
        return summary
    
    def _build_technique_timeline(self, alerts: List[Dict]) -> List[Dict[str, Any]]:
        """Build timeline of technique occurrences"""
        timeline = []
        
        for alert in alerts:
            techniques = alert.get("mitre_techniques", [])
            if techniques:
                timeline.append({
                    "timestamp": alert.get("timestamp"),
                    "techniques": techniques,
                    "host": alert.get("host"),
                    "severity": alert.get("severity")
                })
        
        return sorted(timeline, key=lambda x: x.get("timestamp", ""), reverse=True)[:50]
    
    def _build_coverage_matrix(self, techniques: List[str], 
                               tactics: List[str]) -> Dict[str, Any]:
        """Build MITRE ATT&CK coverage matrix"""
        unique_techniques = len(set(techniques))
        unique_tactics = len(set(tactics))
        
        return {
            "total_techniques_detected": unique_techniques,
            "total_tactics_detected": unique_tactics,
            "technique_list": list(set(techniques)),
            "tactic_list": list(set(tactics)),
            "coverage_percentage": self._calculate_coverage_percentage(unique_techniques)
        }
    
    def _get_top_techniques(self, techniques: List[str], 
                           alerts: List[Dict]) -> List[Dict[str, Any]]:
        """Get top 10 most frequent techniques"""
        technique_counts = Counter(techniques)
        
        top = []
        for technique, count in technique_counts.most_common(10):
            related = [a for a in alerts if technique in a.get("mitre_techniques", [])]
            
            top.append({
                "technique_id": technique,
                "technique_name": self._get_technique_name(technique),
                "occurrences": count,
                "unique_hosts": len(set(a.get("host") for a in related)),
                "first_seen": min(a.get("timestamp", "") for a in related),
                "last_seen": max(a.get("timestamp", "") for a in related)
            })
        
        return top
    
    def _get_technique_name(self, technique_id: str) -> str:
        """Get technique name from ID (simplified)"""
        # In production, this would query a MITRE ATT&CK database
        technique_map = {
            "T1059": "Command and Scripting Interpreter",
            "T1078": "Valid Accounts",
            "T1110": "Brute Force",
            "T1046": "Network Service Discovery",
            "T1486": "Data Encrypted for Impact",
            "T1003": "OS Credential Dumping",
            "T1021": "Remote Services"
        }
        return technique_map.get(technique_id, technique_id)
    
    def _calculate_technique_severity(self, alerts: List[Dict]) -> str:
        """Calculate overall severity for technique"""
        severities = [a.get("severity", "low") for a in alerts]
        severity_counts = Counter(severities)
        
        if severity_counts.get("critical", 0) > 0:
            return "critical"
        elif severity_counts.get("high", 0) > len(alerts) * 0.3:
            return "high"
        elif severity_counts.get("medium", 0) > len(alerts) * 0.5:
            return "medium"
        return "low"
    
    def _calculate_coverage_percentage(self, detected_techniques: int) -> float:
        """Calculate coverage percentage (out of ~600 total techniques)"""
        total_techniques = 600  # Approximate total in MITRE ATT&CK
        return round((detected_techniques / total_techniques * 100), 2)
