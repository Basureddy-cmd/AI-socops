#!/usr/bin/env python3
"""
Comprehensive API performance testing to identify bottlenecks
"""
import requests
import time
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

def test_endpoint_performance(endpoint, base_url='http://localhost:5000'):
    """Test single endpoint performance"""
    try:
        start_time = time.time()
        response = requests.get(f'{base_url}{endpoint}', timeout=10)
        end_time = time.time()
        
        response_time = round((end_time - start_time) * 1000, 2)
        
        return {
            'endpoint': endpoint,
            'status_code': response.status_code,
            'response_time_ms': response_time,
            'success': response.status_code == 200,
            'content_length': len(response.content) if response.content else 0,
            'error': None
        }
        
    except requests.exceptions.Timeout:
        return {
            'endpoint': endpoint,
            'status_code': 0,
            'response_time_ms': 10000,
            'success': False,
            'content_length': 0,
            'error': 'Timeout'
        }
    except Exception as e:
        return {
            'endpoint': endpoint,
            'status_code': 0,
            'response_time_ms': 10000,
            'success': False,
            'content_length': 0,
            'error': str(e)
        }

def test_concurrent_load(endpoint, base_url='http://localhost:5000', concurrent_requests=5):
    """Test endpoint under concurrent load"""
    try:
        with ThreadPoolExecutor(max_workers=concurrent_requests) as executor:
            futures = [executor.submit(test_endpoint_performance, endpoint, base_url) 
                      for _ in range(concurrent_requests)]
            results = [future.result() for future in as_completed(futures)]
        
        successful = [r for r in results if r['success']]
        if successful:
            avg_time = sum(r['response_time_ms'] for r in successful) / len(successful)
            success_rate = len(successful) / len(results) * 100
            return {
                'endpoint': endpoint,
                'concurrent_requests': concurrent_requests,
                'success_rate': success_rate,
                'avg_response_time_ms': avg_time,
                'successful_requests': len(successful),
                'failed_requests': len(results) - len(successful)
            }
        else:
            return {
                'endpoint': endpoint,
                'concurrent_requests': concurrent_requests,
                'success_rate': 0,
                'avg_response_time_ms': 0,
                'successful_requests': 0,
                'failed_requests': concurrent_requests
            }
    except Exception as e:
        return {
            'endpoint': endpoint,
            'concurrent_requests': concurrent_requests,
            'success_rate': 0,
            'avg_response_time_ms': 0,
            'successful_requests': 0,
            'failed_requests': concurrent_requests,
            'error': str(e)
        }

def main():
    """Main performance testing function"""
    base_url = 'http://localhost:5000'
    
    # All API endpoints to test
    endpoints = [
        '/api/health',
        '/api/unified/health',
        '/api/unified/metrics',
        '/api/unified/alerts/triage',
        '/api/noise/analysis',
        '/api/security/posture',
        '/api/dashboard/overview',
        '/api/assets/inventory',
        '/api/vulnerabilities/active',
        '/api/threat/detection',
        '/api/compliance/analysis',
        '/api/incidents/active'
    ]
    
    print('🔍 API Endpoint Performance Analysis')
    print('=' * 70)
    
    # Test individual endpoints
    print('\n📊 Individual Endpoint Performance:')
    print('-' * 70)
    
    results = []
    for endpoint in endpoints:
        result = test_endpoint_performance(endpoint, base_url)
        results.append(result)
        
        status = '✅' if result['success'] else '❌'
        time_str = f"{result['response_time_ms']:>8.1f}ms"
        print(f'{status} {endpoint:<35} {time_str:<10} {result["status_code"]}')
    
    # Performance summary
    print('\n📈 Performance Summary:')
    print('-' * 70)
    
    successful = [r for r in results if r['success']]
    failed = [r for r in results if not r['success']]
    
    if successful:
        avg_time = sum(r['response_time_ms'] for r in successful) / len(successful)
        max_time = max(r['response_time_ms'] for r in successful)
        min_time = min(r['response_time_ms'] for r in successful)
        print(f'✅ Successful: {len(successful)}/{len(results)} endpoints')
        print(f'📈 Response Time: Avg={avg_time:.1f}ms, Min={min_time:.1f}ms, Max={max_time:.1f}ms')
    
    if failed:
        print(f'❌ Failed: {len(failed)}/{len(results)} endpoints')
        for f in failed:
            print(f'   • {f["endpoint"]} - {f.get("error", "Unknown error")}')
    
    # Identify bottlenecks
    slow_endpoints = [r for r in successful if r['response_time_ms'] > 2000]
    if slow_endpoints:
        print(f'\n⚠️  Slow Endpoints (>2s):')
        for s in sorted(slow_endpoints, key=lambda x: x['response_time_ms'], reverse=True):
            print(f'   • {s["endpoint"]} - {s["response_time_ms"]:.1f}ms')
    
    # Test concurrent load on key endpoints
    print(f'\n🔄 Concurrent Load Testing (5 concurrent requests):')
    print('-' * 70)
    
    key_endpoints = ['/api/unified/metrics', '/api/noise/analysis', '/api/unified/alerts/triage']
    concurrent_results = []
    
    for endpoint in key_endpoints:
        concurrent_result = test_concurrent_load(endpoint, base_url, 5)
        concurrent_results.append(concurrent_result)
        
        status = '✅' if concurrent_result['success_rate'] > 80 else '❌'
        success_rate_str = f"{concurrent_result['success_rate']:.1f}%"
        avg_time_str = f"{concurrent_result['avg_response_time_ms']:.1f}ms"
        print(f'{status} {endpoint:<35} {success_rate_str:<10} {avg_time_str}')
    
    # Recommendations
    print(f'\n💡 Bottleneck Analysis & Recommendations:')
    print('-' * 70)
    
    if failed:
        print(f'🚨 Critical Issues:')
        print(f'   • {len(failed)} endpoints are failing completely')
        print(f'   • Check backend service status')
        print(f'   • Verify database connectivity')
    
    if slow_endpoints:
        print(f'⚠️  Performance Issues:')
        for s in sorted(slow_endpoints, key=lambda x: x['response_time_ms'], reverse=True)[:3]:
            print(f'   • {s["endpoint"]} - {s["response_time_ms"]:.1f}ms (optimize queries/caching)')
    
    concurrent_failures = [r for r in concurrent_results if r['success_rate'] < 80]
    if concurrent_failures:
        print(f'🔄 Concurrency Issues:')
        for cf in concurrent_failures:
            print(f'   • {cf["endpoint"]} - {cf["success_rate"]:.1f}% success rate (add connection pooling)')
    
    if not failed and not slow_endpoints and not concurrent_failures:
        print(f'✅ No major bottlenecks detected!')
        print(f'   • All endpoints responding normally')
        print(f'   • Response times are acceptable')
        print(f'   • Concurrent load handling is good')

if __name__ == "__main__":
    main()
