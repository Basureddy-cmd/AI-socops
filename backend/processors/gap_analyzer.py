"""
Module 9: Gap Analysis Engine
Identifies detection gaps in MITRE ATT&CK coverage
"""
from typing import List, Dict, Any, Set
from datetime import datetime, timedelta
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


class GapAnalyzer:
    """Analyzes detection gaps in security coverage"""
    
    # Critical MITRE techniques that should be monitored
    CRITICAL_TECHNIQUES = {
        "T1059": "Command and Scripting Interpreter",
        "T1078": "Valid Accounts",
        "T1110": "Brute Force",
        "T1003": "OS Credential Dumping",
        "T1021": "Remote Services",
        "T1046": "Network Service Discovery",
        "T1082": "System Information Discovery",
        "T1083": "File and Directory Discovery",
        "T1486": "Data Encrypted for Impact",
        "T1490": "Inhibit System Recovery"
    }
    
    def analyze_gaps(self, alerts: List[Dict[str, Any]], 
                     days_lookback: int = 60) -> Dict[str, Any]:
        """Comprehensive gap analysis"""
        detected_techniques = self._get_detected_techniques(alerts)
        missing_critical = self._find_missing_critical(detected_techniques)
        coverage_by_tactic = self._analyze_tactic_coverage(alerts)
        
        # Calculate coverage percentage per tactic
        tactic_coverage_pct = {}
        for tactic_data in coverage_by_tactic:
            tactic = tactic_data["tactic"]
            # Assume 10 techniques per tactic on average (simplified)
            coverage_pct = min((tactic_data["techniques_detected"] / 10) * 100, 100)
            tactic_coverage_pct[tactic] = coverage_pct
        
        # Create critical gaps with priority
        critical_gaps = []
        for gap in missing_critical:
            critical_gaps.append({
                **gap,
                "tactic": self._get_tactic_for_technique(gap["technique_id"]),
                "priority": "CRITICAL" if gap["technique_id"] in ["T1059", "T1078", "T1003"] else "HIGH"
            })
        
        return {
            "critical_gaps": critical_gaps,
            "total_gaps": len(missing_critical),
            "coverage_by_tactic": tactic_coverage_pct,
            "detected_techniques_count": len(detected_techniques),
            "missing_critical_count": len(missing_critical),
            "tactic_details": coverage_by_tactic,
            "recommendations": self._generate_recommendations(detected_techniques, alerts)
        }
    
    def _get_tactic_for_technique(self, technique_id: str) -> str:
        """Map technique to tactic (simplified)"""
        tactic_map = {
            "T1059": "Execution",
            "T1078": "Defense Evasion",
            "T1110": "Credential Access",
            "T1003": "Credential Access",
            "T1021": "Lateral Movement",
            "T1046": "Discovery",
            "T1082": "Discovery",
            "T1083": "Discovery",
            "T1486": "Impact",
            "T1490": "Impact"
        }
        return tactic_map.get(technique_id, "Unknown")
    
    def _get_detected_techniques(self, alerts: List[Dict]) -> Set[str]:
        """Extract all detected techniques"""
        techniques = set()
        for alert in alerts:
            techs = alert.get("mitre_techniques", [])
            if isinstance(techs, list):
                techniques.update(techs)
        return techniques
    
    def _find_missing_critical(self, detected: Set[str]) -> List[Dict[str, Any]]:
        """Find critical techniques not detected"""
        missing = []
        
        recommendations_map = {
            "T1059": "Implement command-line logging and PowerShell script block logging",
            "T1078": "Enable account logon auditing and monitor for unusual access patterns",
            "T1110": "Configure account lockout policies and monitor failed login attempts",
            "T1003": "Enable credential dumping detection and monitor LSASS access",
            "T1021": "Monitor RDP, SSH, and other remote service connections",
            "T1046": "Deploy network scanning detection and monitor port scan activities",
            "T1082": "Monitor system information discovery commands",
            "T1083": "Track file and directory enumeration activities",
            "T1486": "Implement ransomware detection and monitor file encryption patterns",
            "T1490": "Monitor backup deletion and system recovery inhibition"
        }
        
        for tech_id, tech_name in self.CRITICAL_TECHNIQUES.items():
            if tech_id not in detected:
                missing.append({
                    "technique_id": tech_id,
                    "technique_name": tech_name,
                    "severity": "high",
                    "recommendation": recommendations_map.get(tech_id, f"Add detection rules for {tech_name}")
                })
        
        return missing
    
    def _identify_detection_gaps(self, alerts: List[Dict], 
                                 days: int) -> List[Dict[str, Any]]:
        """Identify techniques not seen in specified timeframe"""
        cutoff_date = datetime.now() - timedelta(days=days)
        
        # Group techniques by last seen date
        technique_dates = defaultdict(list)
        
        for alert in alerts:
            try:
                timestamp = datetime.fromisoformat(alert.get("timestamp", "").replace('Z', '+00:00'))
                techniques = alert.get("mitre_techniques", [])
                
                for tech in techniques:
                    technique_dates[tech].append(timestamp)
            except:
                continue
        
        gaps = []
        for tech, dates in technique_dates.items():
            last_seen = max(dates)
            days_since = (datetime.now() - last_seen.replace(tzinfo=None)).days
            
            if days_since > 30:  # Not seen in 30+ days
                gaps.append({
                    "technique_id": tech,
                    "technique_name": self.CRITICAL_TECHNIQUES.get(tech, tech),
                    "last_seen": last_seen.isoformat(),
                    "days_since_detection": days_since,
                    "status": "stale_detection",
                    "recommendation": "Verify detection rule is still active"
                })
        
        return sorted(gaps, key=lambda x: x["days_since_detection"], reverse=True)[:20]
    
    def _analyze_tactic_coverage(self, alerts: List[Dict]) -> List[Dict[str, Any]]:
        """Analyze coverage by MITRE tactic"""
        tactic_techniques = defaultdict(set)
        
        for alert in alerts:
            tactics = alert.get("mitre_tactics", [])
            techniques = alert.get("mitre_techniques", [])
            
            for tactic in tactics:
                tactic_techniques[tactic].update(techniques)
        
        coverage = []
        for tactic, techniques in tactic_techniques.items():
            coverage.append({
                "tactic": tactic,
                "techniques_detected": len(techniques),
                "technique_list": list(techniques)
            })
        
        return sorted(coverage, key=lambda x: x["techniques_detected"], reverse=True)
    
    def _analyze_agent_coverage(self, alerts: List[Dict]) -> List[Dict[str, Any]]:
        """Analyze detection coverage by agent"""
        agent_data = defaultdict(lambda: {
            "alert_count": 0,
            "techniques": set(),
            "last_alert": None
        })
        
        for alert in alerts:
            agent = alert.get("host", "unknown")
            agent_data[agent]["alert_count"] += 1
            agent_data[agent]["techniques"].update(alert.get("mitre_techniques", []))
            
            timestamp = alert.get("timestamp")
            if not agent_data[agent]["last_alert"] or timestamp > agent_data[agent]["last_alert"]:
                agent_data[agent]["last_alert"] = timestamp
        
        gaps = []
        for agent, data in agent_data.items():
            if data["alert_count"] < 5:  # Very few alerts
                gaps.append({
                    "agent": agent,
                    "alert_count": data["alert_count"],
                    "techniques_detected": len(data["techniques"]),
                    "last_alert": data["last_alert"],
                    "status": "low_coverage",
                    "recommendation": "Review agent configuration and log sources"
                })
        
        return gaps[:15]
    
    def _generate_recommendations(self, detected: Set[str], 
                                 alerts: List[Dict]) -> List[Dict[str, Any]]:
        """Generate actionable recommendations"""
        recommendations = []
        
        # Check for missing critical techniques
        missing_count = len([t for t in self.CRITICAL_TECHNIQUES if t not in detected])
        if missing_count > 0:
            recommendations.append({
                "priority": "high",
                "category": "detection_coverage",
                "issue": f"{missing_count} critical techniques not detected",
                "action": "Review and implement detection rules for missing techniques",
                "impact": "Improved threat detection coverage"
            })
        
        # Check alert volume
        if len(alerts) < 100:
            recommendations.append({
                "priority": "medium",
                "category": "data_collection",
                "issue": "Low alert volume detected",
                "action": "Verify log sources and agent connectivity",
                "impact": "Better visibility into security events"
            })
        
        # Check technique diversity
        if len(detected) < 10:
            recommendations.append({
                "priority": "medium",
                "category": "detection_diversity",
                "issue": "Limited technique diversity detected",
                "action": "Expand detection rules to cover more attack techniques",
                "impact": "Broader threat detection capabilities"
            })
        
        return recommendations
