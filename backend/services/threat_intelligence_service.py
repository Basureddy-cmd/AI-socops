"""
Smart Threat Intelligence Service
Implements efficient TI lookup with filtering, caching, and rate limiting
"""
import ipaddress
import hashlib
import time
import logging
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import requests
import redis
from threading import Lock

logger = logging.getLogger(__name__)


@dataclass
class ThreatIntelData:
    """Threat intelligence data structure"""
    indicator: str
    indicator_type: str  # 'ip', 'domain', 'hash', 'url'
    reputation_score: int = 50  # 0-100, 50 = neutral
    is_malicious: bool = False
    is_suspicious: bool = False
    threat_categories: List[str] = field(default_factory=list)
    sources: List[str] = field(default_factory=list)
    confidence: float = 0.0
    last_updated: datetime = field(default_factory=datetime.utcnow)
    ttl_hours: int = 24


@dataclass
class RateLimiter:
    """Simple rate limiter for API calls"""
    max_calls: int
    period_seconds: int
    calls: List[float] = field(default_factory=list)
    lock: Lock = field(default_factory=Lock)
    
    def can_make_call(self) -> bool:
        """Check if we can make an API call within rate limits"""
        with self.lock:
            now = time.time()
            # Remove old calls outside the period
            self.calls = [call_time for call_time in self.calls 
                         if now - call_time < self.period_seconds]
            
            if len(self.calls) < self.max_calls:
                self.calls.append(now)
                return True
            return False


class ThreatIntelligenceService:
    """
    Smart threat intelligence service with filtering, caching, and rate limiting
    
    Key features:
    - Filters out private/internal IPs before API calls
    - Multi-level caching (Redis + in-memory)
    - Rate limiting for free API tiers
    - Priority-based enrichment
    - Graceful degradation on API failures
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        
        # Initialize Redis cache
        try:
            self.redis_client = redis.Redis(
                host=config.get('redis_host', 'localhost'),
                port=config.get('redis_port', 6379),
                db=config.get('redis_db', 0),
                decode_responses=True,
                socket_connect_timeout=2,  # 2 second timeout
                socket_timeout=2
            )
            self.redis_client.ping()
            logger.info("Redis cache connected successfully")
        except Exception as e:
            logger.info(f"Redis cache unavailable, using memory cache only: {e}")
            self.redis_client = None
        
        # In-memory cache for frequently accessed data
        self.memory_cache = {}
        self.memory_cache_ttl = 300  # 5 minutes
        
        # Rate limiters for different APIs
        self.rate_limiters = {
            'virustotal': RateLimiter(max_calls=4, period_seconds=60),  # 4/minute
            'abuseipdb': RateLimiter(max_calls=1000, period_seconds=86400),  # 1000/day
            'otx': RateLimiter(max_calls=100, period_seconds=60)  # More generous
        }
        
        # API configurations
        self.api_keys = {
            'virustotal': config.get('virustotal_api_key'),
            'abuseipdb': config.get('abuseipdb_api_key'),
            'otx': config.get('otx_api_key')
        }
        
        # Private IP ranges for filtering
        self.private_networks = [
            ipaddress.IPv4Network('10.0.0.0/8'),
            ipaddress.IPv4Network('172.16.0.0/12'),
            ipaddress.IPv4Network('192.168.0.0/16'),
            ipaddress.IPv4Network('127.0.0.0/8'),
            ipaddress.IPv4Network('169.254.0.0/16'),
            ipaddress.IPv4Network('224.0.0.0/4'),  # Multicast
        ]
        
        logger.info("Threat Intelligence Service initialized")
    
    def enrich_indicators(self, indicators: List[str], priority: str = 'medium') -> Dict[str, ThreatIntelData]:
        """
        Enrich multiple indicators with threat intelligence
        
        Args:
            indicators: List of IPs, domains, hashes to check
            priority: 'low', 'medium', 'high', 'critical' - affects TI lookup depth
        
        Returns:
            Dict mapping indicators to ThreatIntelData
        """
        results = {}
        
        for indicator in indicators:
            try:
                ti_data = self.get_threat_intelligence(indicator, priority)
                if ti_data:
                    results[indicator] = ti_data
            except Exception as e:
                logger.error(f"Failed to enrich indicator {indicator}: {e}")
                # Return neutral data on failure
                results[indicator] = ThreatIntelData(
                    indicator=indicator,
                    indicator_type=self._detect_indicator_type(indicator),
                    reputation_score=50,  # Neutral
                    sources=['error']
                )
        
        return results
    
    def get_threat_intelligence(self, indicator: str, priority: str = 'medium') -> Optional[ThreatIntelData]:
        """
        Get threat intelligence for a single indicator with smart filtering
        
        Priority levels:
        - low: Cache only, no API calls
        - medium: Cache + limited API calls
        - high: Cache + full API calls
        - critical: All sources, bypass some rate limits
        """
        if not indicator:
            return None
        
        indicator = indicator.strip().lower()
        indicator_type = self._detect_indicator_type(indicator)
        
        # Step 1: Filter out indicators we shouldn't check
        if not self._should_check_indicator(indicator, indicator_type):
            return ThreatIntelData(
                indicator=indicator,
                indicator_type=indicator_type,
                reputation_score=0,  # Internal/safe
                sources=['filtered']
            )
        
        # Step 2: Check memory cache first
        cache_key = f"ti:{indicator}"
        cached_data = self._get_from_memory_cache(cache_key)
        if cached_data:
            logger.debug(f"Memory cache hit for {indicator}")
            return cached_data
        
        # Step 3: Check Redis cache
        if self.redis_client:
            cached_data = self._get_from_redis_cache(cache_key)
            if cached_data:
                logger.debug(f"Redis cache hit for {indicator}")
                # Store in memory cache for faster access
                self._store_in_memory_cache(cache_key, cached_data)
                return cached_data
        
        # Step 4: Priority-based API lookup
        if priority == 'low':
            # Low priority: no API calls, return neutral
            return ThreatIntelData(
                indicator=indicator,
                indicator_type=indicator_type,
                reputation_score=50,
                sources=['no_lookup']
            )
        
        # Step 5: Query external APIs based on priority
        ti_data = self._query_external_apis(indicator, indicator_type, priority)
        
        # Step 6: Cache the result
        if ti_data:
            self._store_in_caches(cache_key, ti_data)
        
        return ti_data
    
    def _should_check_indicator(self, indicator: str, indicator_type: str) -> bool:
        """
        Determine if we should check this indicator against TI feeds
        
        Filters out:
        - Private IP addresses
        - Internal domains
        - Localhost addresses
        - Known safe indicators
        """
        if indicator_type == 'ip':
            try:
                ip = ipaddress.IPv4Address(indicator)
                # Check if IP is in private ranges
                for network in self.private_networks:
                    if ip in network:
                        logger.debug(f"Skipping private IP: {indicator}")
                        return False
                return True
            except ipaddress.AddressValueError:
                # Invalid IP format
                return False
        
        elif indicator_type == 'domain':
            # Skip internal domains
            internal_domains = ['.local', '.internal', '.corp', '.lan']
            if any(indicator.endswith(domain) for domain in internal_domains):
                logger.debug(f"Skipping internal domain: {indicator}")
                return False
            return True
        
        elif indicator_type == 'hash':
            # Always check hashes (they're usually malware-related)
            return True
        
        elif indicator_type == 'url':
            # Skip internal URLs
            if any(internal in indicator for internal in ['localhost', '127.0.0.1', '192.168.', '10.']):
                return False
            return True
        
        return True
    
    def _detect_indicator_type(self, indicator: str) -> str:
        """Detect the type of indicator"""
        try:
            ipaddress.IPv4Address(indicator)
            return 'ip'
        except ipaddress.AddressValueError:
            pass
        
        if len(indicator) == 32 and all(c in '0123456789abcdef' for c in indicator):
            return 'hash'  # MD5
        elif len(indicator) == 40 and all(c in '0123456789abcdef' for c in indicator):
            return 'hash'  # SHA1
        elif len(indicator) == 64 and all(c in '0123456789abcdef' for c in indicator):
            return 'hash'  # SHA256
        elif indicator.startswith(('http://', 'https://')):
            return 'url'
        else:
            return 'domain'
    
    def _query_external_apis(self, indicator: str, indicator_type: str, priority: str) -> Optional[ThreatIntelData]:
        """Query external threat intelligence APIs"""
        ti_data = ThreatIntelData(
            indicator=indicator,
            indicator_type=indicator_type
        )
        ti_data.provider_details = {}
        
        sources_used = []
        
        # Check if API keys are loaded
        vt_key = self.api_keys.get('virustotal')
        abuse_key = self.api_keys.get('abuseipdb')
        otx_key = self.api_keys.get('otx')
        
        logger.info(f"API Keys loaded - VT: {'SET' if vt_key else 'NOT_SET'}, "
                   f"AbuseIPDB: {'SET' if abuse_key else 'NOT_SET'}, "
                   f"OTX: {'SET' if otx_key else 'NOT_SET'}")
        
        # VirusTotal lookup
        if vt_key and self.rate_limiters['virustotal'].can_make_call():
            try:
                vt_data = self._query_virustotal(indicator, indicator_type)
                if vt_data:
                    ti_data.reputation_score = min(ti_data.reputation_score, vt_data.get('reputation_score', 50))
                    if vt_data.get('is_malicious'):
                        ti_data.is_malicious = True
                    if vt_data.get('is_suspicious'):
                        ti_data.is_suspicious = True
                    if vt_data.get('threat_categories'):
                        ti_data.threat_categories.extend(vt_data['threat_categories'])
                    if vt_data.get('confidence') is not None:
                        ti_data.confidence = max(ti_data.confidence, float(vt_data.get('confidence') or 0.0))
                    if vt_data.get('details'):
                        ti_data.details = vt_data.get('details')
                    if vt_data.get('vt_stats'):
                        ti_data.vt_stats = vt_data.get('vt_stats')
                    ti_data.provider_details['virustotal'] = {
                        'detections': vt_data.get('vt_stats', {}),
                        'details': vt_data.get('details'),
                        'confidence': vt_data.get('confidence'),
                    }
                    sources_used.append('virustotal')
            except Exception as e:
                logger.warning(f"VirusTotal lookup failed for {indicator}: {e}")
        
        # AbuseIPDB lookup (IP addresses only)
        if indicator_type == 'ip' and abuse_key and self.rate_limiters['abuseipdb'].can_make_call():
            try:
                abuse_data = self._query_abuseipdb(indicator)
                if abuse_data:
                    ti_data.reputation_score = min(ti_data.reputation_score, abuse_data.get('reputation_score', 50))
                    ti_data.is_malicious = ti_data.is_malicious or abuse_data.get('is_malicious', False)
                    ti_data.is_suspicious = ti_data.is_suspicious or abuse_data.get('is_suspicious', False)
                    if abuse_data.get('threat_categories'):
                        ti_data.threat_categories.extend(abuse_data.get('threat_categories', []))
                    if abuse_data.get('confidence') is not None:
                        ti_data.confidence = max(ti_data.confidence, float(abuse_data.get('confidence') or 0.0))
                    if abuse_data.get('details'):
                        ti_data.details = abuse_data.get('details')
                    ti_data.provider_details['abuseipdb'] = {
                        'abuse_confidence': abuse_data.get('abuse_confidence'),
                        'total_reports': abuse_data.get('total_reports'),
                        'distinct_users': abuse_data.get('distinct_users'),
                        'details': abuse_data.get('details'),
                    }
                    sources_used.append('abuseipdb')
            except Exception as e:
                logger.warning(f"AbuseIPDB lookup failed for {indicator}: {e}")
        
        # AlienVault OTX lookup (if high/critical priority)
        if priority in ['high', 'critical'] and otx_key and self.rate_limiters['otx'].can_make_call():
            try:
                otx_data = self._query_otx(indicator, indicator_type)
                if otx_data:
                    ti_data.is_malicious = otx_data.get('is_malicious', False)
                    ti_data.pulse_count = otx_data.get('pulse_count', 0)
                    ti_data.provider_details['otx'] = {
                        'pulse_count': otx_data.get('pulse_count', 0),
                        'details': otx_data.get('details'),
                    }
                    if otx_data.get('pulse_count', 0) > 0:
                        ti_data.is_malicious = True
                        sources_used.append('otx')
            except Exception as e:
                logger.warning(f"OTX API error: {e}")
        
        # If we got any data, return it; otherwise return neutral
        if sources_used:
            ti_data.sources = sources_used
            ti_data.threat_categories = sorted(set(ti_data.threat_categories))
            logger.info(f"Threat intel lookup successful for {indicator}: sources={sources_used}")
            return ti_data
        else:
            logger.warning(f"No threat intel sources available for {indicator}")
            return ThreatIntelData(
                indicator=indicator,
                indicator_type=indicator_type,
                reputation_score=50,
                sources=['no_sources']
            )
    
    def _query_virustotal(self, indicator: str, indicator_type: str) -> Optional[Dict[str, Any]]:
        """Query VirusTotal API"""
        if not self.api_keys.get('virustotal'):
            return None
        
        headers = {'x-apikey': self.api_keys['virustotal']}
        
        try:
            if indicator_type == 'ip':
                url = f"https://www.virustotal.com/api/v3/ip_addresses/{indicator}"
            elif indicator_type == 'domain':
                url = f"https://www.virustotal.com/api/v3/domains/{indicator}"
            elif indicator_type == 'hash':
                url = f"https://www.virustotal.com/api/v3/files/{indicator}"
            else:
                return None
            
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if 'data' in data:
                attributes = data['data']['attributes']
                last_analysis_stats = attributes.get('last_analysis_stats', {})
                
                # Parse VT v3 response
                malicious = last_analysis_stats.get('malicious', 0)
                suspicious = last_analysis_stats.get('suspicious', 0)
                undetected = last_analysis_stats.get('undetected', 0)
                total = malicious + suspicious + undetected
                
                total = total if total > 0 else 1
                confidence = min(1.0, (malicious + suspicious) / total)

                if malicious > 0:
                    reputation_score = max(10, 100 - (malicious / total * 100))
                    is_malicious = True
                    threat_categories = ['malware']
                elif suspicious > 0:
                    reputation_score = max(20, 100 - (suspicious / total * 100))
                    is_malicious = False
                    threat_categories = ['suspicious']
                else:
                    reputation_score = 80  # Clean
                    is_malicious = False
                    threat_categories = []
                
                return {
                    'reputation_score': int(reputation_score),
                    'is_malicious': is_malicious,
                    'is_suspicious': suspicious > 0,
                    'threat_categories': threat_categories,
                    'confidence': round(confidence, 3),
                    'vt_stats': {
                        'malicious': malicious,
                        'suspicious': suspicious,
                        'undetected': undetected,
                    },
                    'details': f"VT detections: {malicious} malicious, {suspicious} suspicious"
                }
            
        except Exception as e:
            logger.error(f"VirusTotal API error: {e}")
            
        return None
    
    def _query_abuseipdb(self, ip: str) -> Optional[Dict[str, Any]]:
        """Query AbuseIPDB API"""
        if not self.api_keys.get('abuseipdb'):
            return None
        
        headers = {
            'Key': self.api_keys['abuseipdb'],
            'Accept': 'application/json'
        }
        
        try:
            url = "https://api.abuseipdb.com/api/v2/check"
            params = {
                'ipAddress': ip,
                'maxAgeInDays': 90,
                'verbose': ''
            }
            
            response = requests.get(url, headers=headers, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if 'data' in data:
                d = data['data'] or {}
                abuse_conf = int(d.get('abuseConfidenceScore') or 0)
                total_reports = int(d.get('totalReports') or 0)
                distinct_users = int(d.get('numDistinctUsers') or 0)
                # Convert AbuseIPDB confidence (high=bad) to reputation score (low=bad)
                reputation_score = max(0, min(100, 100 - abuse_conf))
                is_malicious = abuse_conf >= 75
                is_suspicious = 25 <= abuse_conf < 75
                categories = []
                if is_malicious:
                    categories.append('abuse_reports')
                elif is_suspicious:
                    categories.append('suspicious_reports')
                return {
                    'reputation_score': reputation_score,
                    'is_malicious': is_malicious,
                    'is_suspicious': is_suspicious,
                    'threat_categories': categories,
                    'confidence': round(abuse_conf / 100.0, 3),
                    'details': f"AbuseIPDB reports: {total_reports} ({distinct_users} reporters), confidence={abuse_conf}%",
                    'abuse_confidence': abuse_conf,
                    'total_reports': total_reports,
                    'distinct_users': distinct_users,
                }
            
        except Exception as e:
            logger.error(f"AbuseIPDB API error: {e}")
            
        return None
    
    def _query_otx(self, indicator: str, indicator_type: str) -> Optional[Dict[str, Any]]:
        """Query AlienVault OTX API"""
        if not self.api_keys.get('otx'):
            return None
        
        headers = {'X-OTX-API-KEY': self.api_keys['otx']}
        
        try:
            if indicator_type == 'ip':
                url = f"https://otx.alienvault.com/api/v1/indicators/IPv4/{indicator}/general"
            elif indicator_type == 'domain':
                url = f"https://otx.alienvault.com/api/v1/indicators/domain/{indicator}/general"
            elif indicator_type == 'hash':
                url = f"https://otx.alienvault.com/api/v1/indicators/file/{indicator}/general"
            else:
                return None
            
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            # Parse OTX response
            pulse_count = len(data.get('pulse_info', {}).get('pulses', []))
            is_malicious = pulse_count > 0
            
            return {
                'is_malicious': is_malicious,
                'pulse_count': pulse_count,
                'details': f"OTX pulses: {pulse_count}",
            }
            
        except Exception as e:
            logger.error(f"OTX API error: {e}")
            
        return None
    
    def _get_from_memory_cache(self, key: str) -> Optional[ThreatIntelData]:
        """Get data from in-memory cache"""
        if key in self.memory_cache:
            data, timestamp = self.memory_cache[key]
            if time.time() - timestamp < self.memory_cache_ttl:
                return data
            else:
                del self.memory_cache[key]
        return None
    
    def _store_in_memory_cache(self, key: str, data: ThreatIntelData):
        """Store data in in-memory cache"""
        self.memory_cache[key] = (data, time.time())
        
        # Simple cache cleanup - remove oldest entries if cache gets too large
        if len(self.memory_cache) > 1000:
            oldest_key = min(self.memory_cache.keys(), 
                           key=lambda k: self.memory_cache[k][1])
            del self.memory_cache[oldest_key]
    
    def _get_from_redis_cache(self, key: str) -> Optional[ThreatIntelData]:
        """Get data from Redis cache"""
        if not self.redis_client:
            return None
        
        try:
            cached_json = self.redis_client.get(key)
            if cached_json:
                import json
                data_dict = json.loads(cached_json)
                # Convert back to ThreatIntelData
                data_dict['last_updated'] = datetime.fromisoformat(data_dict['last_updated'])
                return ThreatIntelData(**data_dict)
        except Exception as e:
            logger.warning(f"Redis cache read error: {e}")
        
        return None
    
    def _store_in_redis_cache(self, key: str, data: ThreatIntelData):
        """Store data in Redis cache"""
        if not self.redis_client:
            return
        
        try:
            import json
            # Convert to dict for JSON serialization
            data_dict = {
                'indicator': data.indicator,
                'indicator_type': data.indicator_type,
                'reputation_score': data.reputation_score,
                'is_malicious': data.is_malicious,
                'is_suspicious': data.is_suspicious,
                'threat_categories': data.threat_categories,
                'sources': data.sources,
                'confidence': data.confidence,
                'last_updated': data.last_updated.isoformat(),
                'ttl_hours': data.ttl_hours
            }
            
            # Store with TTL
            ttl_seconds = data.ttl_hours * 3600
            self.redis_client.setex(key, ttl_seconds, json.dumps(data_dict))
            
        except Exception as e:
            logger.warning(f"Redis cache write error: {e}")
    
    def _store_in_caches(self, key: str, data: ThreatIntelData):
        """Store data in both memory and Redis caches"""
        self._store_in_memory_cache(key, data)
        self._store_in_redis_cache(key, data)
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics for monitoring"""
        stats = {
            'memory_cache_size': len(self.memory_cache),
            'redis_available': self.redis_client is not None
        }
        
        if self.redis_client:
            try:
                info = self.redis_client.info()
                stats['redis_used_memory'] = info.get('used_memory_human', 'unknown')
                stats['redis_connected_clients'] = info.get('connected_clients', 0)
            except Exception as e:
                stats['redis_error'] = str(e)
        
        return stats
    
    def clear_cache(self, pattern: str = None):
        """Clear cache entries (for testing/maintenance)"""
        # Clear memory cache
        if pattern:
            keys_to_remove = [k for k in self.memory_cache.keys() if pattern in k]
            for key in keys_to_remove:
                del self.memory_cache[key]
        else:
            self.memory_cache.clear()
        
        # Clear Redis cache
        if self.redis_client and pattern:
            try:
                keys = self.redis_client.keys(f"*{pattern}*")
                if keys:
                    self.redis_client.delete(*keys)
            except Exception as e:
                logger.warning(f"Redis cache clear error: {e}")