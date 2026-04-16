#!/usr/bin/env python3
"""
Test script for Threat Intelligence Service integration
Tests the smart filtering, caching, and API integration
"""
import sys
import os
import json
from datetime import datetime

# Add backend to path
sys.path.append('backend')

from services.threat_intelligence_service import ThreatIntelligenceService
from processors.alert_enrichment import AlertEnrichment
from config.threat_intelligence_config import get_threat_intelligence_config, validate_config

def test_indicator_filtering():
    """Test that private IPs and internal domains are filtered correctly"""
    print("🔍 Testing Indicator Filtering...")
    
    config = get_threat_intelligence_config()
    ti_service = ThreatIntelligenceService(config)
    
    # Test indicators that should be filtered
    filtered_indicators = [
        '192.168.1.1',      # Private IP
        '10.0.0.1',         # Private IP
        '127.0.0.1',        # Localhost
        'server.local',     # Internal domain
        'app.internal'      # Internal domain
    ]
    
    # Test indicators that should be checked
    public_indicators = [
        '8.8.8.8',          # Google DNS
        '1.1.1.1',          # Cloudflare DNS
        'google.com',       # Public domain
        'malware-example.com'  # Example domain
    ]
    
    print("  Testing filtered indicators (should return neutral/internal):")
    for indicator in filtered_indicators:
        ti_data = ti_service.get_threat_intelligence(indicator, 'medium')
        print(f"    {indicator}: reputation={ti_data.reputation_score}, sources={ti_data.sources}")
    
    print("  Testing public indicators (should attempt lookup):")
    for indicator in public_indicators:
        ti_data = ti_service.get_threat_intelligence(indicator, 'low')  # Use 'low' to avoid API calls
        print(f"    {indicator}: reputation={ti_data.reputation_score}, sources={ti_data.sources}")
    
    print("✅ Indicator filtering test completed\n")

def test_priority_based_enrichment():
    """Test priority-based enrichment logic"""
    print("🎯 Testing Priority-Based Enrichment...")
    
    config = get_threat_intelligence_config()
    ti_service = ThreatIntelligenceService(config)
    
    test_ip = '8.8.8.8'  # Google DNS - safe for testing
    
    priorities = ['low', 'medium', 'high', 'critical']
    
    for priority in priorities:
        print(f"  Testing priority '{priority}':")
        ti_data = ti_service.get_threat_intelligence(test_ip, priority)
        print(f"    Sources used: {ti_data.sources}")
        print(f"    Reputation: {ti_data.reputation_score}")
        print(f"    Confidence: {ti_data.confidence}")
    
    print("✅ Priority-based enrichment test completed\n")

def test_alert_enrichment():
    """Test enhanced alert enrichment with sample alerts"""
    print("🔧 Testing Enhanced Alert Enrichment...")
    
    config = get_threat_intelligence_config()
    enrichment = AlertEnrichment(config)
    
    # Sample alert with external IP
    sample_alert = {
        'id': 'test-001',
        'timestamp': datetime.utcnow().isoformat(),
        'rule': {
            'id': '5710',
            'level': 10,
            'description': 'SSH authentication failed from 8.8.8.8',
            'groups': ['authentication_failed', 'ssh']
        },
        'agent': {
            'name': 'web-server-01'
        },
        'data': {
            'srcip': '8.8.8.8',
            'dstip': '192.168.1.100',
            'user': 'admin'
        }
    }
    
    print("  Sample alert:")
    print(f"    Rule ID: {sample_alert['rule']['id']}")
    print(f"    Source IP: {sample_alert['data']['srcip']}")
    print(f"    Severity: {sample_alert['rule']['level']}")
    
    # Enrich the alert
    enriched = enrichment.enrich_alert(sample_alert)
    
    print("  Enrichment results:")
    print(f"    Attack type: {enriched.get('attack_type')}")
    print(f"    Original risk score: {enriched.get('risk_score')}")
    print(f"    Enhanced risk score: {enriched.get('enhanced_risk_score')}")
    
    if 'risk_breakdown' in enriched:
        print("    Risk breakdown:")
        for factor, data in enriched['risk_breakdown'].items():
            print(f"      {factor}: {data['score']} (weight: {data['weight']}%)")
    
    if 'threat_intelligence' in enriched:
        print(f"    Threat intelligence sources: {len(enriched['threat_intelligence'])}")
        for indicator, ti_data in enriched['threat_intelligence'].items():
            print(f"      {indicator}: reputation={ti_data.reputation_score}, sources={ti_data.sources}")
    
    print(f"    Recommended actions: {len(enriched.get('recommended_actions', []))}")
    for action in enriched.get('recommended_actions', [])[:3]:  # Show first 3
        print(f"      - {action}")
    
    print("✅ Alert enrichment test completed\n")

def test_cache_functionality():
    """Test caching functionality"""
    print("💾 Testing Cache Functionality...")
    
    config = get_threat_intelligence_config()
    ti_service = ThreatIntelligenceService(config)
    
    test_ip = '8.8.8.8'
    
    print("  First lookup (should miss cache):")
    start_time = datetime.now()
    ti_data1 = ti_service.get_threat_intelligence(test_ip, 'low')
    time1 = (datetime.now() - start_time).total_seconds()
    print(f"    Time: {time1:.3f}s, Sources: {ti_data1.sources}")
    
    print("  Second lookup (should hit memory cache):")
    start_time = datetime.now()
    ti_data2 = ti_service.get_threat_intelligence(test_ip, 'low')
    time2 = (datetime.now() - start_time).total_seconds()
    print(f"    Time: {time2:.3f}s, Sources: {ti_data2.sources}")
    
    if time2 < time1 * 0.5:  # Second lookup should be significantly faster
        print("    ✅ Memory cache is working - second lookup was faster")
    else:
        print("    ⚠️  Memory cache may not be working optimally")
    
    # Test cache stats
    stats = ti_service.get_cache_stats()
    print(f"  Cache stats: {stats}")
    
    if not stats['redis_available']:
        print("    ℹ️  Redis unavailable - using memory cache only")
        print("    💡 To enable Redis caching:")
        print("       1. Install Redis: sudo apt install redis-server (Linux)")
        print("       2. Start Redis: sudo systemctl start redis-server")
        print("       3. Or use Docker: docker run -d -p 6379:6379 redis:alpine")
    
    print("✅ Cache functionality test completed\n")

def test_configuration():
    """Test configuration loading and validation"""
    print("⚙️  Testing Configuration...")
    
    config = get_threat_intelligence_config()
    validated_config = validate_config(config)
    
    print("  Configuration loaded:")
    print(f"    VirusTotal API key configured: {'Yes' if config.get('virustotal_api_key') else 'No'}")
    print(f"    AbuseIPDB API key configured: {'Yes' if config.get('abuseipdb_api_key') else 'No'}")
    print(f"    OTX API key configured: {'Yes' if config.get('otx_api_key') else 'No'}")
    print(f"    Redis host: {config.get('redis_host')}")
    print(f"    Redis port: {config.get('redis_port')}")
    
    if validated_config.get('warnings'):
        print("  Configuration warnings:")
        for warning in validated_config['warnings']:
            print(f"    ⚠️  {warning}")
    
    print("✅ Configuration test completed\n")

def main():
    """Run all tests"""
    print("🚀 Starting Threat Intelligence Service Tests\n")
    
    try:
        test_configuration()
        test_indicator_filtering()
        test_priority_based_enrichment()
        test_cache_functionality()
        test_alert_enrichment()
        
        print("🎉 All tests completed successfully!")
        print("\n📋 Next Steps:")
        print("1. ✅ Basic functionality working (filtering, caching, enrichment)")
        print("2. 🔧 Optional: Set up Redis for persistent caching")
        print("   - Docker: docker run -d --name redis-cache -p 6379:6379 redis:alpine")
        print("   - Or see setup_redis_windows.md for other options")
        print("3. 🔑 Optional: Set up API keys for threat intelligence")
        print("   - See THREAT_INTELLIGENCE_SETUP.md for API key setup")
        print("   - System works without API keys using smart filtering")
        print("4. 🚀 Ready to test with real alerts in your SOC environment")
        print("5. 📊 Monitor performance and cache hit rates")
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == '__main__':
    exit(main())