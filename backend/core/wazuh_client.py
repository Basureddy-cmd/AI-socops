"""
Wazuh API Client - Core connection handler
"""
import requests
import urllib3
from typing import Dict, Any, Optional
import logging
import os
import re

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

logger = logging.getLogger(__name__)


class WazuhClient:
    """Core Wazuh API client for all SOC operations"""
    
    def __init__(self):
        self.manager_url = os.getenv("WAZUH_MANAGER_URL", "https://127.0.0.1:55000")
        self.indexer_url = os.getenv("WAZUH_INDEXER_URL", "https://127.0.0.1:9200")
        self.api_user = os.getenv("WAZUH_API_USER", "wazuh")
        self.api_password = os.getenv("WAZUH_API_PASSWORD", "")
        self.indexer_user = os.getenv("WAZUH_INDEXER_USER", "admin")
        self.indexer_password = os.getenv("WAZUH_INDEXER_PASSWORD", "")
        self.indexer_timeout = max(2.0, float(os.getenv("WAZUH_INDEXER_TIMEOUT_SECONDS", "6")))
        # Allow querying both hot + archive indices for consistent triage/detail views.
        # OpenSearch supports comma-separated index patterns.
        self.alert_index_pattern = os.getenv("WAZUH_ALERT_INDEX_PATTERN", "wazuh-alerts-*,wazuh-archive-*")
        self.token = None
        if not self.api_password or not self.indexer_password:
            logger.warning("Wazuh credentials are not fully configured in environment variables.")
        logger.info(f"Wazuh alert index pattern: {self.alert_index_pattern}")
        
    def authenticate(self) -> bool:
        """Authenticate with Wazuh API"""
        try:
            response = requests.post(
                f"{self.manager_url}/security/user/authenticate",
                auth=(self.api_user, self.api_password),
                verify=False,
                timeout=10
            )
            if response.status_code == 200:
                self.token = response.json()['data']['token']
                logger.info("Wazuh authentication successful")
                return True
            return False
        except Exception as e:
            logger.error(f"Authentication failed: {e}")
            return False
    
    def get_headers(self) -> Dict[str, str]:
        """Get authenticated headers"""
        if not self.token:
            self.authenticate()
        return {"Authorization": f"Bearer {self.token}"}
    
    def api_request(self, endpoint: str, method: str = "GET", params: Optional[Dict] = None) -> Optional[Dict]:
        """Make authenticated API request"""
        try:
            url = f"{self.manager_url}{endpoint}"
            response = requests.request(
                method=method,
                url=url,
                headers=self.get_headers(),
                params=params,
                verify=False,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"API request failed: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            logger.error(f"API request failed: {e}")
            return None
    
    def indexer_query(self, index: str, query: Dict) -> Optional[Dict]:
        """Query Wazuh indexer (OpenSearch)"""
        try:
            url = f"{self.indexer_url}/{index}/_search"
            response = requests.post(
                url,
                auth=(self.indexer_user, self.indexer_password),
                json=query,
                verify=False,
                timeout=self.indexer_timeout
            )
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.error(f"Indexer query failed: {e}")
            return None
    
    def search_alerts(self, query: Dict, index: Optional[str] = None) -> list:
        """
        Search alerts in Wazuh indexer
        Returns list of hits from the search results
        """
        try:
            result = self.indexer_query(index or self.alert_index_pattern, query)
            if result and 'hits' in result and 'hits' in result['hits']:
                return result['hits']['hits']
            return []
        except Exception as e:
            logger.error(f"Search alerts failed: {e}")
            return []

    def search_alert_by_doc_id_prefix(self, doc_id_prefix: str, hours: int = 720) -> list:
        """
        Resolve alert document(s) by _id prefix (matches triage alert_id doc hash prefix).
        Uses wildcard on _id plus time filter for performance.
        """
        if not doc_id_prefix:
            return []
        query = {
            "query": {
                "bool": {
                    "must": [
                        {"wildcard": {"_id": {"value": f"{doc_id_prefix}*"}}},
                        {
                            "bool": {
                                "should": [
                                    {"range": {"@timestamp": {"gte": f"now-{hours}h", "lte": "now"}}},
                                    {"range": {"timestamp": {"gte": f"now-{hours}h", "lte": "now"}}},
                                ],
                                "minimum_should_match": 1,
                            }
                        },
                    ]
                }
            },
            "size": 5,
            "_source": True,
            "sort": [
                {"@timestamp": {"order": "desc", "unmapped_type": "date"}},
                {"timestamp": {"order": "desc", "unmapped_type": "date"}},
            ],
        }
        return self.search_alerts(query)

    def search_active_response_events(
        self,
        source_ip: str,
        agent_id: Optional[str] = None,
        hours: int = 168,
        size: int = 20,
        index: Optional[str] = None,
    ) -> list:
        """
        Search for Wazuh Active Response events related to a source IP.

        Wazuh schemas vary by version/integration. We use a tolerant query that matches
        either structured fields or text content in full_log/message.
        """
        if not source_ip:
            return []

        must = []
        if agent_id:
            must.append({"term": {"agent.id": agent_id}})

        ip_should = [
            {"term": {"data.srcip": source_ip}},
            {"term": {"data.src_ip": source_ip}},
            {"match_phrase": {"full_log": source_ip}},
            {"match_phrase": {"message": source_ip}},
        ]

        ar_should = [
            {"match_phrase": {"full_log": "active-response"}},
            {"match_phrase": {"full_log": "firewall-drop"}},
            {"match_phrase": {"full_log": "host-deny"}},
            {"match_phrase": {"rule.groups": "active_response"}},
            {"match_phrase": {"rule.groups": "active-response"}},
            {"match_phrase": {"rule.groups": "ar"}},
            {"match_phrase": {"rule.description": "active response"}},
        ]

        query = {
            "query": {
                "bool": {
                    "must": must + [
                        {
                            "bool": {
                                "should": [
                                    {"range": {"@timestamp": {"gte": f"now-{hours}h", "lte": "now"}}},
                                    {"range": {"timestamp": {"gte": f"now-{hours}h", "lte": "now"}}},
                                ],
                                "minimum_should_match": 1,
                            }
                        },
                        {"bool": {"should": ip_should, "minimum_should_match": 1}},
                        {"bool": {"should": ar_should, "minimum_should_match": 1}},
                    ],
                }
            },
            "size": size,
            "_source": True,
            "sort": [
                {"@timestamp": {"order": "desc", "unmapped_type": "date"}},
                {"timestamp": {"order": "desc", "unmapped_type": "date"}},
            ],
        }
        return self.search_alerts(query, index=index or self.alert_index_pattern)

    @staticmethod
    def parse_active_response_status(source: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Best-effort extraction of active response action status from a Wazuh alert source.
        Returns: {action: 'blocked'|'unblocked'|'unknown', tool, reason, timestamp, source_ip}
        """
        if not source:
            return None
        raw = str(source.get('full_log') or source.get('message') or '')
        raw_l = raw.lower()

        # Look for tool names
        tool = None
        for t in ("firewall-drop", "host-deny", "pf", "ipset", "netsh"):
            if t in raw_l:
                tool = t
                break

        action = "unknown"
        # Common verbs seen in active-response logs
        if any(x in raw_l for x in ("unblock", "remove", "delete", "undo", "revert")):
            action = "unblocked"
        elif any(x in raw_l for x in ("block", "add", "deny", "drop")):
            action = "blocked"

        # Try structured hints
        data = source.get('data') or {}
        for key in ("command", "action", "status"):
            v = str(data.get(key) or "").lower()
            if v in ("add", "block", "deny", "drop"):
                action = "blocked"
            if v in ("delete", "remove", "unblock"):
                action = "unblocked"

        # Extract IP if present
        src_ip = data.get('srcip') or data.get('src_ip')
        if not src_ip:
            m = re.search(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", raw)
            src_ip = m.group(0) if m else None

        ts = source.get('timestamp') or source.get('@timestamp')
        return {
            "action": action,
            "tool": tool,
            "timestamp": ts,
            "source_ip": src_ip,
            "reason": source.get('rule', {}).get('description') or None,
        }
