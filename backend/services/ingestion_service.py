"""
Module 1: Data Ingestion Layer
Collects logs and security telemetry from multiple sources
"""
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from core.wazuh_client import WazuhClient
import logging
import os

logger = logging.getLogger(__name__)


class IngestionService:
    """Handles data collection from Wazuh and other sources"""
    
    def __init__(self):
        self.client = WazuhClient()
    
    def fetch_alerts(self, hours: int = 24, limit: int = 500) -> List[Dict[str, Any]]:
        """Fetch alerts from Wazuh indexer with limit"""
        query = {
            "query": {
                "bool": {
                    "must": [
                        {"range": {"timestamp": {"gte": f"now-{hours}h"}}}
                    ]
                }
            },
            "size": limit,
            "sort": [{"timestamp": {"order": "desc"}}]
        }
        
        index_pattern = os.getenv("WAZUH_ALERT_INDEX_PATTERN", "wazuh-alerts-*,wazuh-archive-*")
        result = self.client.indexer_query(index_pattern, query)
        if result and 'hits' in result:
            return [
                {
                    **hit.get('_source', {}),
                    '_doc_id': hit.get('_id')
                }
                for hit in result['hits']['hits']
            ]
        return []
    
    def fetch_fim_events(self, hours: int = 24, limit: int = 200) -> List[Dict[str, Any]]:
        """Fetch File Integrity Monitoring events with limit"""
        query = {
            "query": {
                "bool": {
                    "must": [
                        {"match": {"rule.groups": "syscheck"}},
                        {"range": {"timestamp": {"gte": f"now-{hours}h"}}}
                    ]
                }
            },
            "size": limit,
            "sort": [{"timestamp": {"order": "desc"}}]
        }
        
        index_pattern = os.getenv("WAZUH_ALERT_INDEX_PATTERN", "wazuh-alerts-*,wazuh-archive-*")
        result = self.client.indexer_query(index_pattern, query)
        if result and 'hits' in result:
            return [hit['_source'] for hit in result['hits']['hits']]
        return []
    
    def fetch_vulnerability_data(self, limit: int = 200) -> List[Dict[str, Any]]:
        """Fetch vulnerability scan results with limit"""
        query = {
            "query": {"match": {"rule.groups": "vulnerability-detector"}},
            "size": limit,
            "sort": [{"timestamp": {"order": "desc"}}]
        }
        
        index_pattern = os.getenv("WAZUH_ALERT_INDEX_PATTERN", "wazuh-alerts-*,wazuh-archive-*")
        result = self.client.indexer_query(index_pattern, query)
        if result and 'hits' in result:
            return [hit['_source'] for hit in result['hits']['hits']]
        return []
    
    def get_agent_logs(self, agent_id: str, hours: int = 24, limit: int = 500) -> List[Dict[str, Any]]:
        """Fetch logs for specific agent with limit"""
        query = {
            "query": {
                "bool": {
                    "must": [
                        {"match": {"agent.id": agent_id}},
                        {"range": {"timestamp": {"gte": f"now-{hours}h"}}}
                    ]
                }
            },
            "size": limit,
            "sort": [{"timestamp": {"order": "desc"}}]
        }
        
        index_pattern = os.getenv("WAZUH_ALERT_INDEX_PATTERN", "wazuh-alerts-*,wazuh-archive-*")
        result = self.client.indexer_query(index_pattern, query)
        if result and 'hits' in result:
            return [hit['_source'] for hit in result['hits']['hits']]
        return []
    
    def fetch_alerts_optimized(self, hours: int = 24, limit: int = 10000) -> List[Dict[str, Any]]:
        """
        Optimized fetch for dashboard that needs more data
        Uses time-based index pattern and field selection for better performance
        """
        hot_index_pattern = self._recent_hot_indices(hours)
        fallback_pattern = os.getenv("WAZUH_ALERT_INDEX_PATTERN", "wazuh-alerts-*,wazuh-archive-*")
        short_window_fallback = str(os.getenv("WAZUH_ENABLE_WILDCARD_FALLBACK_SHORT_WINDOW", "false")).strip().lower() in ("1", "true", "yes")
        # Use Elasticsearch date math (matches Wazuh @timestamp / timestamp fields reliably).
        range_clause = {"range": {"@timestamp": {"gte": f"now-{hours}h", "lte": "now"}}}
        range_clause_ts = {"range": {"timestamp": {"gte": f"now-{hours}h", "lte": "now"}}}
        query = {
            "_source": [
                "timestamp",
                "@timestamp",
                "full_log",
                "rule.id",
                "rule.level",
                "rule.description",
                "rule.groups",
                "rule.mitre.id",
                "rule.mitre.tactic",
                "agent.id",
                "agent.name",
                "data.srcip",
                "data.dstip",
                "data.dstuser",
                "data.src_geo",
                "data.source_geo",
                "data.geo",
                "data.geolocation",
                "data.latitude",
                "data.longitude",
                "data.country",
                "data.country_name",
                "data.city",
                "data.src_country",
                "data.src_city",
                "data.src_latitude",
                "data.src_longitude",
                "syscheck.path"
            ],
            "query": {
                "bool": {
                    "must": [
                        {
                            "bool": {
                                "should": [range_clause, range_clause_ts],
                                "minimum_should_match": 1
                            }
                        }
                    ]
                }
            },
            "size": limit,
            "sort": [
                {"@timestamp": {"order": "desc", "unmapped_type": "date"}},
                {"timestamp": {"order": "desc", "unmapped_type": "date"}},
            ],
        }

        result = self.client.indexer_query(hot_index_pattern, query)

        def _extract_hits(res):
            if not res or 'hits' not in res:
                return []
            return res.get('hits', {}).get('hits', []) or []

        hits = _extract_hits(result)

        # Fallback to wildcard only for longer windows, or when explicitly enabled for short windows.
        should_use_wildcard = hours > 48 or short_window_fallback
        if len(hits) == 0 and should_use_wildcard:
            wildcard_result = self.client.indexer_query(fallback_pattern, query)
            wildcard_hits = _extract_hits(wildcard_result)
            if wildcard_hits:
                hits = wildcard_hits

        if hits:
            return [
                {
                    **hit.get('_source', {}),
                    '_doc_id': hit.get('_id')
                }
                for hit in hits
            ]
        return []

    def fetch_alerts_since(self, since_ts: str, hours: int = 24, limit: int = 1500) -> List[Dict[str, Any]]:
        """
        Incremental fetch: return alerts from since_ts -> now.
        Uses gte to avoid missing equal-timestamp events; caller should dedupe by _doc_id.
        """
        if not since_ts:
            return self.fetch_alerts_optimized(hours=hours, limit=limit)

        query = {
            "_source": [
                "timestamp",
                "@timestamp",
                "full_log",
                "rule.id",
                "rule.level",
                "rule.description",
                "rule.groups",
                "rule.mitre.id",
                "rule.mitre.tactic",
                "agent.id",
                "agent.name",
                "data.srcip",
                "data.dstip",
                "data.dstuser",
                "data.src_geo",
                "data.source_geo",
                "data.geo",
                "data.geolocation",
                "data.latitude",
                "data.longitude",
                "data.country",
                "data.country_name",
                "data.city",
                "data.src_country",
                "data.src_city",
                "data.src_latitude",
                "data.src_longitude",
                "syscheck.path"
            ],
            "query": {
                "bool": {
                    "must": [
                        {
                            "bool": {
                                "should": [
                                    {"range": {"@timestamp": {"gte": since_ts, "lte": "now"}}},
                                    {"range": {"timestamp": {"gte": since_ts, "lte": "now"}}},
                                ],
                                "minimum_should_match": 1
                            }
                        },
                        {
                            "bool": {
                                "should": [
                                    {"range": {"@timestamp": {"gte": f"now-{hours}h", "lte": "now"}}},
                                    {"range": {"timestamp": {"gte": f"now-{hours}h", "lte": "now"}}},
                                ],
                                "minimum_should_match": 1
                            }
                        }
                    ]
                }
            },
            "size": limit,
            "sort": [
                {"@timestamp": {"order": "desc", "unmapped_type": "date"}},
                {"timestamp": {"order": "desc", "unmapped_type": "date"}},
            ],
        }

        pattern = self._recent_hot_indices(hours)
        result = self.client.indexer_query(pattern, query)
        hits = result.get('hits', {}).get('hits', []) if result and 'hits' in result else []
        if not hits and hours > 48:
            fallback_pattern = os.getenv("WAZUH_ALERT_INDEX_PATTERN", "wazuh-alerts-*,wazuh-archive-*")
            result = self.client.indexer_query(fallback_pattern, query)
            hits = result.get('hits', {}).get('hits', []) if result and 'hits' in result else []
        if hits:
            return [
                {
                    **hit.get('_source', {}),
                    '_doc_id': hit.get('_id')
                }
                for hit in hits
            ]
        return []

    def _recent_hot_indices(self, hours: int) -> str:
        """
        Query a small set of explicit hot indices instead of broad wildcards.
        For short windows this is much faster and still covers day-boundary cases.
        """
        day_count = max(1, min(4, int((max(1, hours) - 1) // 24) + 2))
        today = datetime.now()
        parts = []
        for offset in range(day_count):
            parts.append(f"wazuh-alerts-4.x-{(today - timedelta(days=offset)).strftime('%Y.%m.%d')}")
        return ",".join(parts)
