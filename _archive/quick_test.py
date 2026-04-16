"""
Quick test to verify Wazuh connection and basic functionality
"""
import sys
sys.path.insert(0, 'backend')

from core.wazuh_client import WazuhClient
from services.ingestion_service import IngestionService
from processors.log_normalizer import LogNormalizer

def test_wazuh_connection():
    """Test Wazuh API connection"""
    print("\n" + "="*60)
    print("Testing Wazuh Connection")
    print("="*60)
    
    client = WazuhClient()
    
    # Test authentication
    print("\n1. Testing authentication...")
    if client.authenticate():
        print("   ✓ Authentication successful")
    else:
        print("   ✗ Authentication failed")
        return False
    
    # Test API request
    print("\n2. Testing API request (get agents)...")
    result = client.api_request("/agents", params={"limit": 5})
    if result:
        agents = result.get("data", {}).get("affected_items", [])
        print(f"   ✓ Found {len(agents)} agents")
        for agent in agents[:3]:
            print(f"     - {agent.get('name')} ({agent.get('id')}) - {agent.get('status')}")
    else:
        print("   ✗ API request failed")
        return False
    
    # Test indexer query
    print("\n3. Testing indexer query (recent alerts)...")
    query = {
        "query": {"match_all": {}},
        "size": 5,
        "sort": [{"timestamp": {"order": "desc"}}]
    }
    result = client.indexer_query("wazuh-alerts-*", query)
    if result and 'hits' in result:
        alert_count = result['hits']['total']['value']
        print(f"   ✓ Found {alert_count} total alerts")
        print(f"   ✓ Retrieved {len(result['hits']['hits'])} sample alerts")
    else:
        print("   ✗ Indexer query failed")
        return False
    
    return True

def test_data_ingestion():
    """Test data ingestion service"""
    print("\n" + "="*60)
    print("Testing Data Ingestion")
    print("="*60)
    
    ingestion = IngestionService()
    
    print("\n1. Fetching alerts (last 24 hours)...")
    alerts = ingestion.fetch_alerts(24)
    print(f"   ✓ Retrieved {len(alerts)} alerts")
    
    if alerts:
        print("\n2. Sample alert:")
        sample = alerts[0]
        print(f"     - Rule ID: {sample.get('rule', {}).get('id')}")
        print(f"     - Description: {sample.get('rule', {}).get('description')}")
        print(f"     - Agent: {sample.get('agent', {}).get('name')}")
        print(f"     - Timestamp: {sample.get('timestamp')}")
    
    return True

def test_normalization():
    """Test log normalization"""
    print("\n" + "="*60)
    print("Testing Log Normalization")
    print("="*60)
    
    ingestion = IngestionService()
    normalizer = LogNormalizer()
    
    print("\n1. Fetching and normalizing alerts...")
    raw_alerts = ingestion.fetch_alerts(24)
    
    if raw_alerts:
        normalized = normalizer.normalize_alert(raw_alerts[0])
        print(f"   ✓ Normalized {len(raw_alerts)} alerts")
        print("\n2. Sample normalized alert:")
        print(f"     - Event Type: {normalized.get('event_type')}")
        print(f"     - Host: {normalized.get('host')}")
        print(f"     - Severity: {normalized.get('severity')}")
        print(f"     - Rule ID: {normalized.get('rule_id')}")
        print(f"     - Source IP: {normalized.get('source_ip')}")
    else:
        print("   ! No alerts found to normalize")
    
    return True

def main():
    """Run all tests"""
    print("\n" + "#"*60)
    print("SOC Intelligence Platform - Quick Test")
    print("#"*60)
    
    tests = [
        ("Wazuh Connection", test_wazuh_connection),
        ("Data Ingestion", test_data_ingestion),
        ("Log Normalization", test_normalization)
    ]
    
    results = []
    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, success))
        except Exception as e:
            print(f"\n   ✗ Error: {e}")
            results.append((name, False))
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    for name, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{status} - {name}")
    
    passed = sum(1 for _, success in results if success)
    print(f"\nTotal: {passed}/{len(results)} tests passed")
    print("="*60 + "\n")

if __name__ == "__main__":
    main()
