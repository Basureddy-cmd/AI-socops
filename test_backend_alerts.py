#!/usr/bin/env python3
"""
Test backend alert fetching directly
"""
import sys
import os
from dotenv import load_dotenv

# Load environment variables from project root
project_root = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(project_root, '.env')
load_dotenv(env_path)

sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from services.unified_alert_service import unified_alert_service
from services.ingestion_service import IngestionService
from core.wazuh_client import WazuhClient
import logging

logging.basicConfig(level=logging.INFO)

def test_backend_alerts():
    print("=== Backend Alert Fetching Test ===")
    print(f"WAZUH_INDEXER_URL: {os.getenv('WAZUH_INDEXER_URL')}")
    print(f"WAZUH_INDEXER_USER: {os.getenv('WAZUH_INDEXER_USER')}")
    
    # Test WazuhClient directly
    print("\n1. Testing WazuhClient...")
    client = WazuhClient()
    
    # Test indexer connection
    query = {
        "query": {
            "bool": {
                "must": [
                    {"range": {"@timestamp": {"gte": "now-24h", "lte": "now"}}}
                ]
            }
        },
        "size": 3,
        "sort": [{"@timestamp": {"order": "desc"}}]
    }
    
    result = client.indexer_query("wazuh-alerts-*,wazuh-archive-*", query)
    if result:
        hits = result.get('hits', {}).get('hits', [])
        print(f"   WazuhClient: SUCCESS - Found {len(hits)} alerts")
        if hits:
            hit = hits[0]
            source = hit.get('_source', {})
            print(f"   Sample: {source.get('rule', {}).get('description', 'N/A')}")
    else:
        print("   WazuhClient: FAILED - No results")
    
    # Test IngestionService
    print("\n2. Testing IngestionService...")
    ingestion = IngestionService()
    
    alerts = ingestion.fetch_alerts_optimized(hours=24, limit=5)
    print(f"   IngestionService: Found {len(alerts)} alerts")
    if alerts:
        alert = alerts[0]
        print(f"   Sample: {alert.get('rule', {}).get('description', 'N/A')}")
    
    # Test UnifiedAlertService
    print("\n3. Testing UnifiedAlertService...")
    service = unified_alert_service
    
    result = service.get_alerts_for_triage(
        page=1,
        page_size=5,
        hours=24,
        filters={},
        include_suppressed=False,
        group=False,
        noise=True,
        aggressive=True
    )
    
    if result and result.get('success'):
        alerts = result.get('alerts', [])
        total = result.get('summary', {}).get('total_count', 0)
        print(f"   UnifiedAlertService: SUCCESS - Total: {total}, Page: {len(alerts)}")
        if alerts:
            alert = alerts[0]
            print(f"   Sample: {alert.get('rule_name', 'N/A')}")
    else:
        print(f"   UnifiedAlertService: FAILED - {result}")
    
    print("\n=== Diagnosis ===")
    print("If WazuhClient works but UnifiedAlertService fails:")
    print("- Issue is in the alert processing pipeline")
    print("- Check noise reduction, false positive suppression, or filtering")
    print("- Check caching logic")
    
    print("\nIf WazuhClient fails:")
    print("- Issue is in indexer connection/authentication")
    print("- Check indexer credentials and connectivity")

if __name__ == "__main__":
    test_backend_alerts()
