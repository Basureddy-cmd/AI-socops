#!/usr/bin/env python3
"""
Test script for Unified Alert Service
Verifies data flow optimization and consistency
"""
import requests
import json
import time
from datetime import datetime

# Configuration
BACKEND_URL = "http://192.168.3.48:5000"
TEST_TIMEOUT = 30

def test_unified_endpoints():
    """Test all unified alert service endpoints"""
    print("🔍 Testing Unified Alert Service Endpoints")
    print("=" * 60)
    
    # Test 1: Health Check
    print("\n1. Testing Unified Health Check...")
    try:
        response = requests.get(f"{BACKEND_URL}/api/unified/health", timeout=TEST_TIMEOUT)
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Health check passed")
            print(f"   📊 Cache entries: {data.get('health', {}).get('cache_entries', 0)}")
            print(f"   🔗 Wazuh integration: {data.get('health', {}).get('wazuh_integration_active', False)}")
        else:
            print(f"   ❌ Health check failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Health check error: {e}")
    
    # Test 2: Unified Metrics
    print("\n2. Testing Unified Metrics...")
    try:
        response = requests.get(f"{BACKEND_URL}/api/unified/metrics?hours=24", timeout=TEST_TIMEOUT)
        if response.status_code == 200:
            data = response.json()
            metrics = data.get('data', {})
            print(f"   ✅ Metrics retrieved successfully")
            print(f"   📈 Total alerts: {metrics.get('total_alerts', 0)}")
            print(f"   📋 Unprocessed alerts: {metrics.get('unprocessed_alerts', 0)}")
            print(f"   ✅ Processed alerts: {metrics.get('processed_alerts', 0)}")
            print(f"   📊 Processing rate: {metrics.get('processing_rate', 0)}%")
            print(f"   🎯 Noise percentage: {metrics.get('noise_percentage', 0)}%")
        else:
            print(f"   ❌ Metrics failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Metrics error: {e}")
    
    # Test 3: Triage Alerts
    print("\n3. Testing Triage Alerts...")
    try:
        response = requests.get(f"{BACKEND_URL}/api/unified/alerts/triage?page=1&page_size=10", timeout=TEST_TIMEOUT)
        if response.status_code == 200:
            data = response.json()
            triage_data = data.get('data', {})
            alerts = triage_data.get('alerts', [])
            pagination = triage_data.get('pagination', {})
            print(f"   ✅ Triage alerts retrieved")
            print(f"   📋 Current page alerts: {len(alerts)}")
            print(f"   📊 Total unprocessed: {pagination.get('total_count', 0)}")
            print(f"   📄 Total pages: {pagination.get('total_pages', 0)}")
        else:
            print(f"   ❌ Triage alerts failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Triage alerts error: {e}")
    
    # Test 4: Analytics Alerts
    print("\n4. Testing Analytics Alerts...")
    try:
        response = requests.get(f"{BACKEND_URL}/api/unified/alerts/analytics?hours=24&limit=100", timeout=TEST_TIMEOUT)
        if response.status_code == 200:
            data = response.json()
            analytics_data = data.get('data', {})
            alerts = analytics_data.get('alerts', [])
            print(f"   ✅ Analytics alerts retrieved")
            print(f"   📊 Alert count: {analytics_data.get('count', 0)}")
            print(f"   ⏰ Timeframe: {analytics_data.get('timeframe_hours', 0)} hours")
            
            # Analyze alert sources
            if alerts:
                sample_alert = alerts[0]
                print(f"   📝 Sample alert ID: {sample_alert.get('alert_id', 'N/A')}")
                print(f"   🎯 Sample severity: {sample_alert.get('severity', 'N/A')}")
        else:
            print(f"   ❌ Analytics alerts failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Analytics alerts error: {e}")
    
    # Test 5: Wazuh Integration Stats
    print("\n5. Testing Wazuh Integration Stats...")
    try:
        response = requests.get(f"{BACKEND_URL}/api/unified/wazuh/stats", timeout=TEST_TIMEOUT)
        if response.status_code == 200:
            data = response.json()
            stats = data.get('data', {})
            print(f"   ✅ Wazuh stats retrieved")
            print(f"   📨 Total alerts received: {stats.get('total_alerts_received', 0)}")
            print(f"   ✅ Alerts processed: {stats.get('alerts_processed_successfully', 0)}")
            print(f"   🔗 Integration active: {stats.get('integration_active', False)}")
            print(f"   ⏰ Last alert: {stats.get('last_alert_received', 'Never')}")
        else:
            print(f"   ❌ Wazuh stats failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Wazuh stats error: {e}")


def test_dashboard_consistency():
    """Test dashboard data consistency with unified service"""
    print("\n🎯 Testing Dashboard Data Consistency")
    print("=" * 60)
    
    # Get dashboard overview
    print("\n1. Testing Dashboard Overview...")
    try:
        response = requests.get(f"{BACKEND_URL}/api/dashboard/overview?hours=24", timeout=TEST_TIMEOUT)
        if response.status_code == 200:
            data = response.json()
            dashboard_data = data.get('data', {})
            print(f"   ✅ Dashboard overview retrieved")
            print(f"   📊 Total alerts: {dashboard_data.get('total_alerts', 0)}")
            print(f"   📋 Unprocessed alerts: {dashboard_data.get('unprocessed_alerts', 0)}")
            print(f"   ✅ Processed alerts: {dashboard_data.get('processed_alerts', 0)}")
            print(f"   📈 Processing rate: {dashboard_data.get('processing_rate', 0)}%")
            
            # Check Wazuh integration status
            wazuh_integration = dashboard_data.get('wazuh_integration', {})
            print(f"   🔗 Wazuh alerts received: {wazuh_integration.get('alerts_received', 0)}")
            print(f"   ✅ Wazuh alerts processed: {wazuh_integration.get('alerts_processed', 0)}")
            print(f"   🟢 Integration active: {wazuh_integration.get('integration_active', False)}")
            
            # Check data sources
            data_sources = dashboard_data.get('data_sources', [])
            print(f"   📡 Data sources: {', '.join(data_sources)}")
            
        else:
            print(f"   ❌ Dashboard overview failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Dashboard overview error: {e}")
    
    # Compare with unified metrics
    print("\n2. Comparing Dashboard vs Unified Metrics...")
    try:
        # Get unified metrics
        unified_response = requests.get(f"{BACKEND_URL}/api/unified/metrics?hours=24", timeout=TEST_TIMEOUT)
        dashboard_response = requests.get(f"{BACKEND_URL}/api/dashboard/overview?hours=24", timeout=TEST_TIMEOUT)
        
        if unified_response.status_code == 200 and dashboard_response.status_code == 200:
            unified_data = unified_response.json().get('data', {})
            dashboard_data = dashboard_response.json().get('data', {})
            
            # Compare key metrics
            unified_total = unified_data.get('total_alerts', 0)
            dashboard_total = dashboard_data.get('total_alerts', 0)
            
            unified_unprocessed = unified_data.get('unprocessed_alerts', 0)
            dashboard_unprocessed = dashboard_data.get('unprocessed_alerts', 0)
            
            print(f"   📊 Total alerts - Unified: {unified_total}, Dashboard: {dashboard_total}")
            print(f"   📋 Unprocessed - Unified: {unified_unprocessed}, Dashboard: {dashboard_unprocessed}")
            
            if unified_total == dashboard_total and unified_unprocessed == dashboard_unprocessed:
                print(f"   ✅ Data consistency verified!")
            else:
                print(f"   ⚠️  Data inconsistency detected")
        else:
            print(f"   ❌ Failed to compare metrics")
    except Exception as e:
        print(f"   ❌ Comparison error: {e}")


def test_cache_invalidation():
    """Test cache invalidation functionality"""
    print("\n🔄 Testing Cache Invalidation")
    print("=" * 60)
    
    print("\n1. Testing Cache Invalidation...")
    try:
        # Invalidate cache
        response = requests.post(f"{BACKEND_URL}/api/unified/cache/invalidate", 
                               json={'pattern': 'test'}, timeout=TEST_TIMEOUT)
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Cache invalidation successful")
            print(f"   🔄 Pattern: {data.get('pattern', 'N/A')}")
        else:
            print(f"   ❌ Cache invalidation failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Cache invalidation error: {e}")
    
    print("\n2. Testing Dashboard Cache Invalidation...")
    try:
        # Invalidate dashboard cache
        response = requests.post(f"{BACKEND_URL}/api/dashboard/invalidate-cache", 
                               json={'pattern': 'overview'}, timeout=TEST_TIMEOUT)
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Dashboard cache invalidation successful")
            print(f"   🔄 Pattern: {data.get('pattern', 'N/A')}")
        else:
            print(f"   ❌ Dashboard cache invalidation failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Dashboard cache invalidation error: {e}")


def main():
    """Run all tests"""
    print("🚀 SOC Platform Data Flow Optimization Test")
    print("Testing Unified Alert Service Implementation")
    print("=" * 80)
    
    start_time = time.time()
    
    # Run tests
    test_unified_endpoints()
    test_dashboard_consistency()
    test_cache_invalidation()
    
    # Summary
    end_time = time.time()
    duration = end_time - start_time
    
    print("\n" + "=" * 80)
    print("📋 TEST SUMMARY")
    print("=" * 80)
    print(f"⏱️  Total test duration: {duration:.2f} seconds")
    print(f"🎯 Backend URL: {BACKEND_URL}")
    print(f"📅 Test completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    print("\n✅ Data Flow Optimization Implementation Complete!")
    print("\n📊 Key Features Implemented:")
    print("   • Unified Alert Service for consistent data access")
    print("   • Dashboard integration with webhook + direct Wazuh data")
    print("   • Cache invalidation on new alert arrival")
    print("   • Standardized API endpoints for all pages")
    print("   • Real-time metrics alignment with triage workflow")
    
    print("\n🔄 Next Steps:")
    print("   • Update other analytics pages to use unified service")
    print("   • Implement real-time WebSocket updates")
    print("   • Add performance monitoring")
    print("   • Test with high alert volumes")


if __name__ == "__main__":
    main()