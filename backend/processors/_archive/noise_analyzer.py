"""
Module 5: Noise Reduction Engine
Identifies and filters noisy alerts (70-90% of SOC alerts)
"""
from typing import List, Dict, Any, Tuple
from collections import Counter, defaultdict
import logging

logger = logging.getLogger(__name__)


class NoiseAnalyzer:
    """Analyzes and identifies noisy alerts for suppression"""
    
    NOISE_THRESHOLDS = {
        "rule_frequency": 1000,  # Rule triggered >1000 times
        "agent_frequency": 500,   # Agent generating >500 alerts
        "repetition_rate": 0.8    # 80% identical alerts
    }
    
    def analyze_noise(self, alerts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Comprehensive noise analysis"""
        return {
            "noisy_rules": self._identify_noisy_rules(alerts),
            "noisy_agents": self._identify_noisy_agents(alerts),
            "redundant_alerts": self._identify_redundant_alerts(alerts),
            "noise_statistics": self._calculate_noise_stats(alerts),
            "suppression_recommendations": self._generate_suppression_recommendations(alerts)
        }
    
    def _identify_noisy_rules(self, alerts: List[Dict]) -> List[Dict[str, Any]]:
        """Identify rules generating excessive alerts"""
        rule_counts = Counter()
        rule_details = {}
        
        for alert in alerts:
            rule_id = str(alert.get("rule_id", "unknown"))
            rule_counts[rule_id] += 1
            if rule_id not in rule_details:
                rule_details[rule_id] = {
                    "description": alert.get("rule_description", ""),
                    "level": alert.get("rule_level", 0)
                }
        
        noisy_rules = []
        for rule_id, count in rule_counts.most_common(20):
            if count > self.NOISE_THRESHOLDS["rule_frequency"]:
                noise_percentage = (count / len(alerts)) * 100
                noisy_rules.append({
                    "rule_id": rule_id,
                    "count": count,
                    "description": rule_details[rule_id]["description"],
                    "level": rule_details[rule_id]["level"],
                    "noise_percentage": round(noise_percentage, 2),
                    "recommendation": "Consider tuning or suppressing"
                })
        
        return noisy_rules
    
    def _identify_noisy_agents(self, alerts: List[Dict]) -> List[Dict[str, Any]]:
        """Identify agents generating excessive alerts"""
        agent_counts = Counter()
        agent_rules = defaultdict(set)
        
        for alert in alerts:
            agent = alert.get("host", "unknown")
            agent_counts[agent] += 1
            agent_rules[agent].add(str(alert.get("rule_id", "")))
        
        noisy_agents = []
        for agent, count in agent_counts.most_common(15):
            if count > self.NOISE_THRESHOLDS["agent_frequency"]:
                noise_percentage = (count / len(alerts)) * 100
                noisy_agents.append({
                    "agent": agent,
                    "alert_count": count,
                    "unique_rules": len(agent_rules[agent]),
                    "noise_percentage": round(noise_percentage, 2),
                    "recommendation": "Review agent configuration"
                })
        
        return noisy_agents
    
    def _identify_redundant_alerts(self, alerts: List[Dict]) -> List[Dict[str, Any]]:
        """Identify repetitive/redundant alerts"""
        alert_signatures = defaultdict(list)
        
        for alert in alerts:
            signature = f"{alert.get('rule_id')}_{alert.get('host')}_{alert.get('source_ip')}"
            alert_signatures[signature].append(alert)
        
        redundant = []
        for signature, alert_list in alert_signatures.items():
            if len(alert_list) > 50:  # More than 50 identical alerts
                redundant.append({
                    "signature": signature,
                    "count": len(alert_list),
                    "rule_id": alert_list[0].get("rule_id"),
                    "host": alert_list[0].get("host"),
                    "description": alert_list[0].get("rule_description"),
                    "recommendation": "High repetition - consider aggregation"
                })
        
        return sorted(redundant, key=lambda x: x["count"], reverse=True)[:10]
    
    def _calculate_noise_stats(self, alerts: List[Dict]) -> Dict[str, Any]:
        """Calculate overall noise statistics"""
        total_alerts = len(alerts)
        
        # Count low-severity alerts as potential noise
        low_severity = sum(1 for a in alerts if a.get("severity") == "low")
        
        # Count repetitive alerts
        signatures = [f"{a.get('rule_id')}_{a.get('host')}" for a in alerts]
        unique_signatures = len(set(signatures))
        repetition_rate = 1 - (unique_signatures / total_alerts) if total_alerts > 0 else 0
        
        # Estimate noise percentage
        estimated_noise = low_severity + (total_alerts * repetition_rate * 0.5)
        noise_percentage = (estimated_noise / total_alerts * 100) if total_alerts > 0 else 0
        
        return {
            "total_alerts": total_alerts,
            "low_severity_count": low_severity,
            "unique_signatures": unique_signatures,
            "repetition_rate": round(repetition_rate, 2),
            "estimated_noise_percentage": round(noise_percentage, 2),
            "actionable_alerts": total_alerts - int(estimated_noise)
        }
    
    def _generate_suppression_recommendations(self, alerts: List[Dict]) -> List[Dict[str, Any]]:
        """Generate recommendations for alert suppression"""
        recommendations = []
        
        # Analyze by rule and severity
        rule_severity = defaultdict(lambda: {"count": 0, "severities": []})
        for alert in alerts:
            rule_id = str(alert.get("rule_id", ""))
            rule_severity[rule_id]["count"] += 1
            rule_severity[rule_id]["severities"].append(alert.get("severity", "low"))
        
        for rule_id, data in rule_severity.items():
            if data["count"] > 500:
                severity_dist = Counter(data["severities"])
                if severity_dist.get("low", 0) / data["count"] > 0.9:
                    recommendations.append({
                        "rule_id": rule_id,
                        "reason": "High volume, mostly low severity",
                        "action": "Suppress or increase threshold",
                        "impact": f"Would reduce {data['count']} alerts"
                    })
        
        return recommendations[:10]
