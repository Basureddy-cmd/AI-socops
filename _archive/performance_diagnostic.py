#!/usr/bin/env python3
"""Performance Diagnostic - Frontend vs Backend"""
import requests
import time
import logging

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

BASE_URL = "http://192.168.3.48:5000"
FRONTEND_URL = "http://192.168.3.48:3000"

def test_backend_performance():
    """Test backend API response times"""
    logger.info("\n🔧 BACKEND PERFORMANCE TEST")
    logger.info("=" * 60)
    
    endpoints = [
        ("/api/health", "Health Check"),
        ("/api/alerts?page=1&page_size=50", "Alerts Page 1"),
        ("/api/analytics/triage-metrics?timeRange=24h", "Triage Metrics"),
        ("/api/analytics/analyst-workload?timeRange=24h", "Analyst Workload"),
    ]
    
    times = []
    
    for endpoint, name in endpoints:
        try:
            start = time.time()
            response = requests.get(f"{BASE_URL}{endpoint}", timeout=30)
            elapsed = (time.time() - start) * 1000  # Convert to ms
            times.append(elapsed)
            
            status = "✅" if elapsed < 500 else "⚠️" if elapsed < 1000 else "❌"
            logger.info(f"{status} {name:25s}: {elapsed:7.2f}ms")
            
        except Exception as e:
            logger.info(f"❌ {name:25s}: ERROR - {str(e)[:40]}")
    
    if times:
        avg_time = sum(times) / len(times)
        logger.info(f"\n📊 Backend Average Response: {avg_time:.2f}ms")
        logger.info(f"   Status: {'✅ FAST' if avg_time < 500 else '⚠️ MODERATE' if avg_time < 1000 else '❌ SLOW'}")
        return avg_time
    return None

def test_frontend_performance():
    """Test frontend load time"""
    logger.info("\n🎨 FRONTEND PERFORMANCE TEST")
    logger.info("=" * 60)
    
    try:
        start = time.time()
        response = requests.get(FRONTEND_URL, timeout=30)
        elapsed = (time.time() - start) * 1000
        
        status = "✅" if elapsed < 1000 else "⚠️" if elapsed < 2000 else "❌"
        logger.info(f"{status} Frontend Load Time: {elapsed:.2f}ms")
        logger.info(f"   Status: {'✅ FAST' if elapsed < 1000 else '⚠️ MODERATE' if elapsed < 2000 else '❌ SLOW'}")
        
        return elapsed
    except Exception as e:
        logger.info(f"❌ Frontend Load: ERROR - {str(e)}")
        return None

def test_database_performance():
    """Test database query performance"""
    logger.info("\n💾 DATABASE PERFORMANCE TEST")
    logger.info("=" * 60)
    
    try:
        # Test with different page sizes
        for page_size in [10, 50, 100]:
            start = time.time()
            response = requests.get(
                f"{BASE_URL}/api/alerts?page=1&page_size={page_size}",
                timeout=30
            )
            elapsed = (time.time() - start) * 1000
            
            status = "✅" if elapsed < 500 else "⚠️" if elapsed < 1000 else "❌"
            logger.info(f"{status} Query {page_size} alerts: {elapsed:.2f}ms")
            
    except Exception as e:
        logger.info(f"❌ Database Test: ERROR - {str(e)}")

def test_concurrent_requests():
    """Test backend under load"""
    logger.info("\n⚡ CONCURRENT REQUESTS TEST")
    logger.info("=" * 60)
    
    import concurrent.futures
    
    def make_request():
        try:
            start = time.time()
            requests.get(f"{BASE_URL}/api/alerts?page=1&page_size=50", timeout=30)
            return (time.time() - start) * 1000
        except:
            return None
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(make_request) for _ in range(5)]
        times = [f.result() for f in concurrent.futures.as_completed(futures)]
    
    valid_times = [t for t in times if t is not None]
    if valid_times:
        avg = sum(valid_times) / len(valid_times)
        max_time = max(valid_times)
        logger.info(f"✅ 5 Concurrent Requests:")
        logger.info(f"   Average: {avg:.2f}ms")
        logger.info(f"   Max: {max_time:.2f}ms")
        logger.info(f"   Status: {'✅ GOOD' if avg < 1000 else '⚠️ ACCEPTABLE' if avg < 2000 else '❌ SLOW'}")

def main():
    """Main execution"""
    logger.info("\n" + "=" * 60)
    logger.info("🔍 PERFORMANCE DIAGNOSTIC TOOL")
    logger.info("=" * 60)
    
    backend_time = test_backend_performance()
    frontend_time = test_frontend_performance()
    test_database_performance()
    test_concurrent_requests()
    
    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("📊 PERFORMANCE SUMMARY")
    logger.info("=" * 60)
    
    if backend_time and frontend_time:
        if backend_time > frontend_time * 2:
            logger.info("🔴 BACKEND IS SLOW")
            logger.info(f"   Backend: {backend_time:.2f}ms")
            logger.info(f"   Frontend: {frontend_time:.2f}ms")
            logger.info("\n💡 Recommendations:")
            logger.info("   1. Check database query performance")
            logger.info("   2. Add caching for frequently accessed data")
            logger.info("   3. Optimize API endpoints")
            logger.info("   4. Check server resources (CPU, RAM)")
        elif frontend_time > backend_time * 2:
            logger.info("🟡 FRONTEND IS SLOW")
            logger.info(f"   Backend: {backend_time:.2f}ms")
            logger.info(f"   Frontend: {frontend_time:.2f}ms")
            logger.info("\n💡 Recommendations:")
            logger.info("   1. Optimize React components")
            logger.info("   2. Reduce bundle size")
            logger.info("   3. Enable code splitting")
            logger.info("   4. Use React.memo for expensive components")
        else:
            logger.info("✅ BOTH FRONTEND AND BACKEND ARE BALANCED")
            logger.info(f"   Backend: {backend_time:.2f}ms")
            logger.info(f"   Frontend: {frontend_time:.2f}ms")
    
    logger.info("=" * 60)

if __name__ == '__main__':
    main()