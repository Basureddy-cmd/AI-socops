"""
Module 7: Forensic Scoring Engine
Assigns risk scores to assets based on multiple factors
"""
from typing import List, Dict, Any
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


class ForensicScoreEngine:
    """Calculates risk scores for assets using forensic analysis"""
    
    WEIGHTS = {
        "vulnerabilities": 0.4,
        "alerts": 0.3,
        "mitre_techniques": 0.2,
        "fim_changes": 0.1
    }
    
    SEVERITY_SCORES = {
        "critical": 100,
        "high": 75,
        "medium": 50,
        "low": 25
    }
    
    def calculate_asset_scores(self, alerts: List[Dict], 
                               vulnerabilities: List[Dict],
                               fim_events: List[Dict]) -> List[Dict[str, Any]]:
        """Calculate forensic risk scores for all assets"""
        # Limit data for performance
        alerts_sample = alerts[:1000] if len(alerts) > 1000 else alerts
        vulns_sample = vulnerabilities[:300] if len(vulnerabilities) > 300 else vulnerabilities
        fim_sample = fim_events[:300] if len(fim_events) > 300 else fim_events
        
        asset_data = self._aggregate_asset_data(alerts_sample, vulns_sample, fim_sample)
        
        scored_assets = []
        for asset, data in asset_data.items():
            score = self._calculate_risk_score(data)
            scored_assets.append({
                "asset": asset,
                "risk_score": score,
                "severity": self._score_to_severity(score),
                "vulnerabilities": data["vuln_count"],
                "critical_vulns": data["critical_vulns"],
                "alerts": data["alert_count"],
                "high_severity_alerts": data["high_alerts"],
                "mitre_techniques": len(data["techniques"]),
                "fim_changes": data["fim_count"],
                "details": self._generate_score_breakdown(data)
            })
        
        return sorted(scored_assets, key=lambda x: x["risk_score"], reverse=True)
    
    def _aggregate_asset_data(self, alerts: List[Dict], 
                              vulnerabilities: List[Dict],
                              fim_events: List[Dict]) -> Dict[str, Dict]:
        """Aggregate all data by asset"""
        assets = defaultdict(lambda: {
            "alert_count": 0,
            "high_alerts": 0,
            "vuln_count": 0,
            "critical_vulns": 0,
            "techniques": set(),
            "fim_count": 0,
            "alert_severities": []
        })
        
        # Process alerts
        for alert in alerts:
            asset = alert.get("host", "unknown")
            assets[asset]["alert_count"] += 1
            
            severity = alert.get("severity", "low")
            assets[asset]["alert_severities"].append(severity)
            
            if severity in ["high", "critical"]:
                assets[asset]["high_alerts"] += 1
            
            techniques = alert.get("mitre_techniques", [])
            assets[asset]["techniques"].update(techniques)
        
        # Process vulnerabilities
        for vuln in vulnerabilities:
            asset = vuln.get("agent", {}).get("name", "unknown")
            assets[asset]["vuln_count"] += 1
            
            severity = vuln.get("data", {}).get("vulnerability", {}).get("severity", "")
            if severity.lower() == "critical":
                assets[asset]["critical_vulns"] += 1
        
        # Process FIM events
        for fim in fim_events:
            asset = fim.get("host", "unknown")
            assets[asset]["fim_count"] += 1
        
        return assets
    
    def _calculate_risk_score(self, data: Dict) -> int:
        """Calculate weighted risk score"""
        # Vulnerability score (0-100)
        vuln_score = min((data["vuln_count"] * 2) + (data["critical_vulns"] * 10), 100)
        
        # Alert score (0-100)
        alert_score = min((data["alert_count"] * 1) + (data["high_alerts"] * 5), 100)
        
        # MITRE technique score (0-100)
        technique_score = min(len(data["techniques"]) * 10, 100)
        
        # FIM score (0-100)
        fim_score = min(data["fim_count"] * 0.5, 100)
        
        # Weighted total
        total_score = (
            vuln_score * self.WEIGHTS["vulnerabilities"] +
            alert_score * self.WEIGHTS["alerts"] +
            technique_score * self.WEIGHTS["mitre_techniques"] +
            fim_score * self.WEIGHTS["fim_changes"]
        )
        
        return int(total_score)
    
    def _score_to_severity(self, score: int) -> str:
        """Convert score to severity level"""
        if score >= 80:
            return "critical"
        elif score >= 60:
            return "high"
        elif score >= 40:
            return "medium"
        return "low"
    
    def _generate_score_breakdown(self, data: Dict) -> Dict[str, Any]:
        """Generate detailed score breakdown"""
        vuln_score = min((data["vuln_count"] * 2) + (data["critical_vulns"] * 10), 100)
        alert_score = min((data["alert_count"] * 1) + (data["high_alerts"] * 5), 100)
        technique_score = min(len(data["techniques"]) * 10, 100)
        fim_score = min(data["fim_count"] * 0.5, 100)
        
        return {
            "vulnerability_score": int(vuln_score),
            "alert_score": int(alert_score),
            "technique_score": int(technique_score),
            "fim_score": int(fim_score),
            "weights_applied": self.WEIGHTS
        }
