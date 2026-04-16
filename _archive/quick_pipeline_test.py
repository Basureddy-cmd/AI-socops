#!/usr/bin/env python3
"""
Quick Pipeline Test - Verify SOC platform is working
"""
import requests
import time

def test_soc_platform():
    """Quick test of SOC platform functionality"""
    print("🚀 Quick SOC Platform Test")
    print("=" * 40)
    
    base_url = "http://localhost:5000"
    
    # Test key endpoints
    tests = [
        ("/api/health", "Health Check"),
        ("/api/dashboard/overview", "Dashboard"),
        ("/api/incidents/active", "Incidents"),
        ("/api/alerts/recent", "Alerts"),
        ("/api/assets/summary", "Assets")
    ]
    
    results = []
    
    for endpoint, name in tests:
        try:
            print(f"Testing {name}...")
            response = requests.get(f"{base_url}{endpoint}", timeout=5)
            
            if response.status_code == 200:
                print(f"  ✅ {name}: OK")
                results.append(True)
            else:
                print(f"  ⚠️  {name}: Status {response.status_code}")
                results.append(False)
                
        except requests.exceptions.ConnectionError:
            print(f"  ❌ {name}: Connection failed")
            results.append(False)
        except Exception as e:
            print(f"  ❌ {name}: {e}")
            results.append(False)
    
    # Summary
    success_count = sum(results)
    total_count = len(results)
    success_rate = (success_count / total_count) * 100
    
    print(f"\n📊 Results: {success_count}/{total_count} endpoints working ({success_rate:.1f}%)")
    
    if success_rate >= 80:
        print("🟢 EXCELLENT - Platform is healthy!")
    elif success_rate >= 60:
        print("🟡 GOOD - Most features working")
    else:
        print("🔴 ISSUES - Check backend logs")
    
    # Test threat intelligence if backend is working
    if success_count > 0:
        print(f"\n🔍 Testing Threat Intelligence...")
        try:
            import sys
            sys.path.append('backend')
            from services.threat_intelligence_service import ThreatIntelligenceService
            from config.threat_intelligence_config import get_threat_intelligence_config
            
            config = get_threat_intelligence_config()
            ti_service = ThreatIntelligenceService(config)
            
            # Quick test
            ti_data = ti_service.get_threat_intelligence("8.8.8.8", 'low')
            if ti_data:
                print(f"  ✅ Threat Intelligence: Working (reputation: {ti_data.reputation_score})")
            else:
                print(f"  ⚠️  Threat Intelligence: No data returned")
                
        except Exception as e:
            print(f"  ❌ Threat Intelligence: {e}")
    
    return success_rate >= 60

if __name__ == '__main__':
    success = test_soc_platform()
    exit(0 if success else 1)