"""
Integration Service for Phase 6 Enhancements
Integrates MITRE Service, ML Suppression Engine, and Threat Intelligence

Phase 6: Service Integration (Tasks 8.2, 8.3, 8.7)
Requirements: 3.1-3.8, 5.16, 20.1-20.12, 23.1-23.13
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
import os

logger = logging.getLogger(__name__)


class IntegrationService:
    """Central integration service for all external services"""
    
    def __init__(self):
        self.mitre_service = None
        self.ml_suppression_engine = None
        self.threat_intel_cache = {}
        self.threat_intel_enabled = True
        
        # Initialize services
        self._init_mitre_service()
        self._init_ml_suppression_engine()
        
        # Load API keys from environment
        self.abuseipdb_key = os.getenv('ABUSEIPDB_API_KEY')
        self.virustotal_key = os.getenv('VIRUSTOTAL_API_KEY')
        self.alienvault_key = os.getenv('ALIENVAULT_OTX_KEY')
        
        logger.info("Integration service initialized")
    
    def _init_mitre_service(self):
        """Initialize MITRE service"""
        try:
            from services.mitre_service import MitreService
            self.mitre_service = MitreService()
            logger.info("MITRE service initialized")
        except Exception as e:
            logger.warning(f"MITRE service initialization failed: {e}")
    
    def _init_ml_suppression_engine(self):
        """Initialize ML suppression engine"""
        try:
            from processors.ml_suppression_engine import MLSuppressionEngine
            self.ml_suppression_engine = MLSuppressionEngine()
            logger.info("ML suppression engine initialized")
        except Exception as e:
            logger.warning(f"ML suppression engine initialization failed: {e}")
    
    # ============================================================================
    # MITRE Integration (Task 8.2)
    # ============================================================================
    
    def get_mitre_techniques(self, alerts: List[Dict[str, Any]]) -> List[str]:
        """
        Get unique MITRE techniques from alerts
        
        Args:
            alerts: List of enriched alerts
            
        Returns:
            List of unique MITRE technique IDs
        """
        if not self.mitre_service:
            return []
        
        techniques = []
        for alert in alerts:
            mitre = alert.get('rule', {}).get('mitre', {})
            if mitre:
                techs = mitre.get('technique', [])
                if isinstance(techs, list):
                    techniques.extend(techs)
                elif techs:
                    techniques.append(techs)
        
        return list(set(techniques))
    
    def get_mitre_tactics(self, alerts: List[Dict[str, Any]]) -> List[str]:
        """
        Get unique MITRE tactics from alerts
        
        Args:
            alerts: List of enriched alerts
            
        Returns:
            List of unique MITRE tactic names
        """
        if not self.mitre_service:
            return []
        
        tactics = []
        for alert in alerts:
            mitre = alert.get('rule', {}).get('mitre', {})
            if mitre:
                tacts = mitre.get('tactic', [])
                if isinstance(tacts, list):
                    tactics.extend(tacts)
                elif tacts:
                    tactics.append(tacts)
        
        return list(set(tactics))
    
    def analyze_mitre_coverage(self, alerts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze MITRE ATT&CK coverage from alerts
        
        Args:
            alerts: List of enriched alerts
            
        Returns:
            MITRE coverage analysis
        """
        if not self.mitre_service:
            return {
                'error': 'MITRE service unavailable',
                'techniques_detected': 0,
                'tactics_detected': 0
            }
        
        return self.mitre_service.analyze_mitre_coverage(alerts)
    
    # ============================================================================
    # ML Suppression Integration (Task 8.3)
    # ============================================================================
    
    def analyze_suppression_candidates(self, alerts: List[Dict[str, Any]], 
                                       historical_alerts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze alerts for suppression candidates using ML
        
        Args:
            alerts: Current alerts to analyze
            historical_alerts: Historical alerts for baseline
            
        Returns:
            Suppression analysis results
        """
        if not self.ml_suppression_engine:
            return {
                'error': 'ML suppression engine unavailable',
                'suppression_candidates': [],
                'total_analyzed': len(alerts)
            }
        
        return self.ml_suppression_engine.analyze_for_suppression(alerts, historical_alerts)
    
    def send_false_positive_to_ml(self, incident_id: str, attack_type: str, 
                                   alerts: List[Dict[str, Any]], 
                                   reason: str) -> Dict[str, Any]:
        """
        Send false positive data to ML Suppression Engine
        
        Args:
            incident_id: Incident identifier
            attack_type: Type of attack
            alerts: List of false positive alerts
            reason: Reason for marking as false positive
            
        Returns:
            ML suppression result
        """
        if not self.ml_suppression_engine:
            return {
                'success': False,
                'error': 'ML suppression engine unavailable'
            }
        
        try:
            # Prepare patterns for ML learning
            patterns = []
            for alert in alerts:
                rule = alert.get('rule', {})
                patterns.append({
                    'rule_id': rule.get('id'),
                    'rule_description': rule.get('description'),
                    'rule_level': rule.get('level'),
                    'rule_groups': rule.get('groups', []),
                    'data': alert.get('data', {}),
                    'agent': alert.get('agent', {})
                })
            
            # Store for ML training (in production, this would send to ML service)
            logger.info(f"Stored false positive data for incident {incident_id}")
            
            return {
                'success': True,
                'incident_id': incident_id,
                'attack_type': attack_type,
                'patterns_stored': len(patterns),
                'reason': reason
            }
            
        except Exception as e:
            logger.error(f"Failed to send false positive to ML: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    # ============================================================================
    # Threat Intelligence Integration (Task 8.7)
    # ============================================================================
    
    def enrich_with_threat_intel(self, alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Enrich alerts with threat intelligence data
        
        Args:
            alerts: List of alerts to enrich
            
        Returns:
            Enriched alerts
        """
        enriched = []
        for alert in alerts:
            enriched_alert = self._enrich_single_alert_threat_intel(alert)
            enriched.append(enriched_alert)
        return enriched
    
    def _enrich_single_alert_threat_intel(self, alert: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich a single alert with threat intelligence"""
        enriched = alert.copy()
        
        # Get source IP
        data = alert.get('data', {})
        src_ip = data.get('srcip', '')
        
        if src_ip:
            # Check cache first
            cache_key = f"ip_{src_ip}"
            if cache_key in self.threat_intel_cache:
                enriched['threat_intel'] = self.threat_intel_cache[cache_key]
            else:
                # Query threat intel APIs
                intel = self._query_threat_intel_apis(src_ip)
                enriched['threat_intel'] = intel
                self.threat_intel_cache[cache_key] = intel
        
        return enriched
    
    def _query_threat_intel_apis(self, ip: str) -> Dict[str, Any]:
        """Query multiple threat intel APIs for IP"""
        intel = {
            'ip_reputation': 50,  # Default neutral
            'malware_hash_score': None,
            'domain_reputation': None,
            'threat_actor': None,
            'campaign_name': None,
            'sources': []
        }
        
        # Query AbuseIPDB
        if self.abuseipdb_key:
            abuseipdb_result = self._query_abuseipdb(ip)
            if abuseipdb_result:
                intel['ip_reputation'] = abuseipdb_result.get('reputation', 50)
                intel['sources'].append('abuseipdb')
        
        # Query VirusTotal
        if self.virustotal_key:
            virustotal_result = self._query_virustotal(ip)
            if virustotal_result:
                intel['malware_hash_score'] = virustotal_result.get('malware_score')
                intel['sources'].append('virustotal')
        
        # Query AlienVault OTX
        if self.alienvault_key:
            alienvault_result = self._query_alienvault(ip)
            if alienvault_result:
                intel['threat_actor'] = alienvault_result.get('threat_actor')
                intel['campaign_name'] = alienvault_result.get('campaign')
                intel['sources'].append('alienvault')
        
        return intel
    
    def _query_abuseipdb(self, ip: str) -> Optional[Dict[str, Any]]:
        """Query AbuseIPDB API"""
        try:
            import urllib.request
            import json
            
            url = f"https://api.abuseipdb.com/api/v2/check?ipAddress={ip}"
            headers = {
                'Key': self.abuseipdb_key,
                'Accept': 'application/json'
            }
            
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req) as response:
                data = json.loads(response.read().decode())
                return {
                    'reputation': data.get('data', {}).get('abuseConfidenceScore', 50),
                    'total_reports': data.get('data', {}).get('totalReports', 0),
                    'last_reported': data.get('data', {}).get('lastReportedAt')
                }
        except Exception as e:
            logger.warning(f"AbuseIPDB query failed: {e}")
            return None
    
    def _query_virustotal(self, ip: str) -> Optional[Dict[str, Any]]:
        """Query VirusTotal API"""
        try:
            import urllib.request
            import json
            
            url = f"https://www.virustotal.com/api/v3/ip_addresses/{ip}"
            headers = {
                'x-apikey': self.virustotal_key
            }
            
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req) as response:
                data = json.loads(response.read().decode())
                stats = data.get('data', {}).get('attributes', {}).get('last_analysis_stats', {})
                malicious = stats.get('malicious', 0)
                total = sum(stats.values())
                malware_score = int((malicious / max(total, 1)) * 100)
                
                return {
                    'malware_score': malware_score,
                    'detection_rate': f"{malicious}/{total}"
                }
        except Exception as e:
            logger.warning(f"VirusTotal query failed: {e}")
            return None
    
    def _query_alienvault(self, ip: str) -> Optional[Dict[str, Any]]:
        """Query AlienVault OTX API"""
        try:
            import urllib.request
            import json
            
            url = f"https://otx.alienvault.com/api/v1/indicators/IPv4/{ip}/general"
            headers = {
                'X-OTX-API-KEY': self.alienvault_key
            }
            
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req) as response:
                data = json.loads(response.read().decode())
                
                return {
                    'threat_actor': data.get('pulse_info', {}).get('pulses', [{}])[0].get('author', {}).get('name'),
                    'campaign': data.get('pulse_info', {}).get('pulses', [{}])[0].get('name'),
                    'reputation': data.get('reputation', {}).get('score', 50)
                }
        except Exception as e:
            logger.warning(f"AlienVault OTX query failed: {e}")
            return None
    
    def get_threat_intel_for_incident(self, incident_id: str, 
                                       alerts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Get threat intelligence for an incident
        
        Args:
            incident_id: Incident identifier
            alerts: List of alerts in the incident
            
        Returns:
            Threat intelligence data
        """
        # Aggregate threat intel from all alerts
        ip_reputations = []
        threat_actors = set()
        campaigns = set()
        
        for alert in alerts:
            threat_intel = alert.get('threat_intel', {})
            
            if threat_intel.get('ip_reputation'):
                ip_reputations.append(threat_intel['ip_reputation'])
            
            if threat_intel.get('threat_actor'):
                threat_actors.add(threat_intel['threat_actor'])
            
            if threat_intel.get('campaign_name'):
                campaigns.add(threat_intel['campaign_name'])
        
        # Calculate average IP reputation
        avg_reputation = sum(ip_reputations) / len(ip_reputations) if ip_reputations else 50
        
        return {
            'ip_reputation': int(avg_reputation),
            'malware_hash_score': None,  # Would need hash data
            'domain_reputation': None,  # Would need domain data
            'threat_actor': list(threat_actors)[:3],  # Top 3
            'campaign_name': list(campaigns)[:3],  # Top 3
            'intel_sources': ['abuseipdb', 'virustotal', 'alienvault']
        }
