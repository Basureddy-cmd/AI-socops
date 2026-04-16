"""
Module 11: Asset Visibility Engine
Provides comprehensive asset inventory and visibility
"""
from typing import List, Dict, Any
from collections import defaultdict
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class AssetService:
    """Asset visibility and inventory management"""
    
    def __init__(self):
        from core.wazuh_client import WazuhClient
        self.client = WazuhClient()
    
    def get_asset_inventory(self) -> Dict[str, Any]:
        """Get complete asset inventory"""
        agents = self._fetch_agents()
        
        return {
            "total_agents": len(agents),
            "agents": self._enrich_agent_data(agents),
            "os_distribution": self._analyze_os_distribution(agents),
            "agent_status": self._analyze_agent_status(agents),
            "version_distribution": self._analyze_version_distribution(agents)
        }
    
    def get_asset_details(self, agent_id: str) -> Dict[str, Any]:
        """Get detailed information for specific asset"""
        agent_info = self.client.api_request(f"/agents/{agent_id}")
        
        if not agent_info:
            return {}
        
        agent_data = agent_info.get("data", {}).get("affected_items", [{}])[0]
        
        # Get vulnerabilities for this agent
        vulns = self._get_agent_vulnerabilities(agent_id)
        
        # Get recent alerts
        alerts = self._get_agent_alerts(agent_id)
        
        return {
            "agent_id": agent_id,
            "name": agent_data.get("name"),
            "ip": agent_data.get("ip"),
            "os": self._format_os_info(agent_data.get("os", {})),
            "version": agent_data.get("version"),
            "status": agent_data.get("status"),
            "last_keep_alive": agent_data.get("lastKeepAlive"),
            "vulnerabilities": {
                "total": len(vulns),
                "critical": sum(1 for v in vulns if v.get("severity") == "Critical"),
                "high": sum(1 for v in vulns if v.get("severity") == "High"),
                "details": vulns[:10]
            },
            "recent_alerts": {
                "total": len(alerts),
                "high_severity": sum(1 for a in alerts if a.get("severity") in ["high", "critical"]),
                "details": alerts[:10]
            }
        }
    
    def _fetch_agents(self) -> List[Dict[str, Any]]:
        """Fetch all agents from Wazuh"""
        result = self.client.api_request("/agents", params={"limit": 500})
        
        if result and "data" in result:
            return result["data"].get("affected_items", [])
        return []
    
    def _enrich_agent_data(self, agents: List[Dict]) -> List[Dict[str, Any]]:
        """Enrich agent data with additional information"""
        enriched = []
        
        for agent in agents:
            enriched.append({
                "id": agent.get("id"),
                "name": agent.get("name"),
                "ip": agent.get("ip"),
                "os": self._format_os_info(agent.get("os", {})),
                "version": agent.get("version"),
                "status": agent.get("status"),
                "last_keep_alive": agent.get("lastKeepAlive"),
                "group": agent.get("group", []),
                "node_name": agent.get("node_name")
            })
        
        return enriched
    
    def _format_os_info(self, os_data: Dict) -> str:
        """Format OS information"""
        if not os_data:
            return "Unknown"
        
        platform = os_data.get("platform", "")
        name = os_data.get("name", "")
        version = os_data.get("version", "")
        
        return f"{platform} {name} {version}".strip()
    
    def _analyze_os_distribution(self, agents: List[Dict]) -> List[Dict[str, Any]]:
        """Analyze OS distribution across agents"""
        os_counts = defaultdict(int)
        
        for agent in agents:
            os_info = agent.get("os", {})
            platform = os_info.get("platform", "Unknown")
            os_counts[platform] += 1
        
        distribution = []
        total = len(agents)
        
        for os_name, count in os_counts.items():
            distribution.append({
                "os": os_name,
                "count": count,
                "percentage": round((count / total * 100), 2) if total > 0 else 0
            })
        
        return sorted(distribution, key=lambda x: x["count"], reverse=True)
    
    def _analyze_agent_status(self, agents: List[Dict]) -> Dict[str, Any]:
        """Analyze agent status distribution"""
        status_counts = defaultdict(int)
        
        for agent in agents:
            status = agent.get("status", "unknown")
            status_counts[status] += 1
        
        return {
            "active": status_counts.get("active", 0),
            "disconnected": status_counts.get("disconnected", 0),
            "never_connected": status_counts.get("never_connected", 0),
            "pending": status_counts.get("pending", 0)
        }
    
    def _analyze_version_distribution(self, agents: List[Dict]) -> List[Dict[str, Any]]:
        """Analyze Wazuh agent version distribution"""
        version_counts = defaultdict(int)
        
        for agent in agents:
            version = agent.get("version", "Unknown")
            version_counts[version] += 1
        
        distribution = []
        for version, count in version_counts.items():
            distribution.append({
                "version": version,
                "count": count
            })
        
        return sorted(distribution, key=lambda x: x["count"], reverse=True)
    
    def _get_agent_vulnerabilities(self, agent_id: str) -> List[Dict[str, Any]]:
        """Get vulnerabilities for specific agent"""
        result = self.client.api_request(f"/vulnerability/{agent_id}")
        
        if result and "data" in result:
            vulns = result["data"].get("affected_items", [])
            return [{
                "cve": v.get("cve"),
                "severity": v.get("severity"),
                "title": v.get("title"),
                "published": v.get("published")
            } for v in vulns]
        
        return []
    
    def _get_agent_alerts(self, agent_id: str, hours: int = 24) -> List[Dict[str, Any]]:
        """Get recent alerts for agent"""
        from services.ingestion_service import IngestionService
        ingestion = IngestionService()
        
        return ingestion.get_agent_logs(agent_id, hours)

    
    def get_asset_inventory_with_risk(self, hours: int = 24) -> Dict[str, Any]:
        """Get asset inventory enriched with risk assessment"""
        agents = self._fetch_agents()
        
        # Import here to avoid circular dependency
        from services.ingestion_service import IngestionService
        from processors.log_normalizer import LogNormalizer
        from processors.alert_enrichment import AlertEnrichment
        
        ingestion = IngestionService()
        normalizer = LogNormalizer()
        enrichment = AlertEnrichment()
        
        # Get recent alerts for risk calculation
        raw_alerts = ingestion.fetch_alerts_optimized(hours, limit=5000)
        
        # Normalize and enrich
        alerts = []
        for alert in raw_alerts:
            if not alert:
                continue
            normalized = normalizer.normalize_alert(alert)
            if normalized:
                alerts.append(normalized)
        
        enriched_alerts = enrichment.enrich_alerts_batch(alerts)
        
        # Calculate risk per asset
        asset_risks = self._calculate_asset_risks(enriched_alerts)
        
        # Enrich agents with risk data
        enriched_agents = []
        for agent in agents:
            agent_name = agent.get("name")
            risk_data = asset_risks.get(agent_name, {
                'risk_score': 0,
                'alert_count': 0,
                'attack_types': [],
                'criticality': 'low'
            })
            
            enriched_agents.append({
                "id": agent.get("id"),
                "name": agent_name,
                "ip": agent.get("ip"),
                "os": self._format_os_info(agent.get("os", {})),
                "version": agent.get("version"),
                "status": agent.get("status"),
                "last_keep_alive": agent.get("lastKeepAlive"),
                "group": agent.get("group", []),
                "risk_score": risk_data['risk_score'],
                "alert_count": risk_data['alert_count'],
                "attack_types": risk_data['attack_types'],
                "criticality": risk_data['criticality'],
                "threat_level": self._risk_to_threat_level(risk_data['risk_score'])
            })
        
        # Sort by risk score
        enriched_agents.sort(key=lambda x: x['risk_score'], reverse=True)
        
        return {
            "total_agents": len(agents),
            "agents": enriched_agents,
            "os_distribution": self._analyze_os_distribution(agents),
            "agent_status": self._analyze_agent_status(agents),
            "version_distribution": self._analyze_version_distribution(agents),
            "risk_summary": {
                "critical_assets": sum(1 for a in enriched_agents if a['risk_score'] >= 80),
                "high_risk_assets": sum(1 for a in enriched_agents if 60 <= a['risk_score'] < 80),
                "medium_risk_assets": sum(1 for a in enriched_agents if 40 <= a['risk_score'] < 60),
                "low_risk_assets": sum(1 for a in enriched_agents if a['risk_score'] < 40),
                "most_attacked": enriched_agents[:5] if enriched_agents else []
            }
        }
    
    def _calculate_asset_risks(self, enriched_alerts: List[Dict[str, Any]]) -> Dict[str, Dict]:
        """Calculate risk scores per asset from enriched alerts"""
        asset_risks = {}
        
        for alert in enriched_alerts:
            agent_name = alert.get('agent', {}).get('name')
            if not agent_name:
                continue
            
            if agent_name not in asset_risks:
                asset_risks[agent_name] = {
                    'risk_scores': [],
                    'alert_count': 0,
                    'attack_types': set(),
                    'criticality': alert.get('asset_criticality', 'medium')
                }
            
            risk_data = asset_risks[agent_name]
            risk_data['alert_count'] += 1
            risk_data['risk_scores'].append(alert.get('risk_score', 0))
            
            attack_type = alert.get('attack_type')
            if attack_type:
                risk_data['attack_types'].add(attack_type)
        
        # Calculate average risk scores
        for agent_name, data in asset_risks.items():
            if data['risk_scores']:
                avg_risk = sum(data['risk_scores']) / len(data['risk_scores'])
                # Boost risk for high alert volume
                if data['alert_count'] > 50:
                    avg_risk = min(avg_risk * 1.3, 100)
                elif data['alert_count'] > 20:
                    avg_risk = min(avg_risk * 1.15, 100)
                
                data['risk_score'] = int(avg_risk)
            else:
                data['risk_score'] = 0
            
            data['attack_types'] = list(data['attack_types'])
        
        return asset_risks
    
    def _risk_to_threat_level(self, risk_score: int) -> str:
        """Convert risk score to threat level"""
        if risk_score >= 80:
            return 'critical'
        elif risk_score >= 60:
            return 'high'
        elif risk_score >= 40:
            return 'medium'
        else:
            return 'low'
    
    def get_asset_criticality(self, target_hosts: List[str]) -> Dict[str, int]:
        """
        Get asset criticality scores for target hosts
        
        Args:
            target_hosts: List of hostnames or IPs
            
        Returns:
            Dictionary mapping hostname to criticality score (0-100)
            
        Requirements: 23.1-23.2, 25.4
        """
        try:
            # Fetch all agents
            agents = self._fetch_agents()
            
            # Build mapping of hostname/IP to agent
            agent_map = {}
            for agent in agents:
                name = agent.get('name', '').lower()
                ip = agent.get('ip', '').lower()
                
                if name:
                    agent_map[name] = agent
                if ip:
                    agent_map[ip] = agent
            
            # Get criticality for each target host
            criticality_scores = {}
            
            for host in target_hosts:
                host_lower = host.lower()
                agent = agent_map.get(host_lower)
                
                if agent:
                    # Calculate criticality based on agent characteristics
                    # Default to Medium (50) and adjust based on factors
                    score = 50
                    
                    # Check agent groups for criticality indicators
                    groups = agent.get('group', [])
                    if any(g in ['production', 'critical', 'servers'] for g in groups):
                        score = 100  # Critical
                    elif any(g in ['database', 'web', 'application'] for g in groups):
                        score = 75   # High
                    elif any(g in ['development', 'test'] for g in groups):
                        score = 25   # Low
                    
                    # Check OS platform
                    os_info = agent.get('os', {})
                    platform = os_info.get('platform', '').lower()
                    if 'windows' in platform and 'server' in platform:
                        score = max(score, 75)  # Windows servers are typically high criticality
                    
                    criticality_scores[host] = score
                else:
                    # Host not found in asset inventory, use default Medium
                    criticality_scores[host] = 50
                    logger.warning(f"Host '{host}' not found in asset inventory, using default criticality")
            
            return criticality_scores
            
        except Exception as e:
            logger.error(f"Error getting asset criticality: {str(e)}")
            # Return default Medium criticality for all hosts on error
            return {host: 50 for host in target_hosts}
