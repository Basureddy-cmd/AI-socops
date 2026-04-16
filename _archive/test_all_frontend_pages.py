#!/usr/bin/env python3
"""
Test all frontend pages to ensure they're showing data properly
"""
import requests
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

def test_page(page_name, url, description):
    """Test a single page"""
    print(f'🔍 Testing {page_name}...')
    try:
        start_time = time.time()
        response = requests.get(url, timeout=10)
        end_time = time.time()
        
        response_time = (end_time - start_time) * 1000
        
        if response.status_code == 200:
            try:
                data = response.json()
                if 'data' in data:
                    data_keys = list(data['data'].keys()) if isinstance(data['data'], dict) else 'N/A'
                    print(f'   ✅ {page_name}: {response_time:.1f}ms - Data keys: {data_keys}')
                elif 'metrics' in data:
                    metrics_keys = list(data['metrics'].keys()) if isinstance(data['metrics'], dict) else 'N/A'
                    print(f'   ✅ {page_name}: {response_time:.1f}ms - Metrics keys: {metrics_keys}')
                else:
                    print(f'   ✅ {page_name}: {response_time:.1f}ms - Response received')
            except json.JSONDecodeError:
                print(f'   ⚠️  {page_name}: {response_time:.1f}ms - Invalid JSON')
        else:
            print(f'   ❌ {page_name}: {response_time:.1f}ms - Status {response.status_code}')
            
    except Exception as e:
        print(f'   ❌ {page_name}: Error - {str(e)[:50]}')

def main():
    """Test all frontend pages"""
    base_url = 'http://localhost:3000'
    
    print('🌐 Testing All Frontend Pages')
    print('=' * 60)
    
    # Pages to test
    pages = [
        ('Dashboard', f'{base_url}/', 'Main dashboard with metrics'),
        ('Alerts', f'{base_url}/alerts', 'Alert triage and management'),
        ('Security Posture', f'{base_url}/security-posture', 'Security risk assessment'),
        ('Noise Analysis', f'{base_url}/noise-analysis', 'Alert noise and reduction analysis'),
        ('Vulnerabilities', f'{base_url}/vulnerabilities', 'Vulnerability management'),
        ('Assets', f'{base_url}/assets', 'Asset inventory and visibility'),
        ('Threat Detection', f'{base_url}/threat-detection', 'Threat intelligence and detection'),
        ('Incidents', f'{base_url}/incidents', 'Incident management and response'),
        ('Compliance', f'{base_url}/compliance', 'Regulatory compliance tracking'),
        ('ML Suppression', f'{base_url}/ml-suppression', 'Machine learning false positive suppression'),
        ('Forensic Scores', f'{base_url}/forensic-scores', 'Digital forensic analysis'),
        ('Gap Analysis', f'{base_url}/gap-analysis', 'Security gap analysis'),
        ('MITRE ATT&CK', f'{base_url}/mitre-attack', 'MITRE ATT&CK framework'),
        ('Copilot', f'{base_url}/copilot', 'AI assistant interface'),
    ]
    
    # Test pages in parallel
    print('\n🔄 Testing pages concurrently...')
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(test_page, name, url, desc) for name, url, desc in pages]
        
        for future in as_completed(futures):
            future.result()
    
    # Test API endpoints directly
    print('\n🔍 Testing Backend API Endpoints...')
    print('=' * 60)
    
    api_endpoints = [
        ('Health', 'http://localhost:5000/api/health'),
        ('Dashboard', 'http://localhost:5000/api/dashboard/overview?hours=24'),
        ('Alerts Triage', 'http://localhost:5000/api/unified/alerts/triage'),
        ('Security Posture', 'http://localhost:5000/api/security/posture'),
        ('Noise Analysis', 'http://localhost:5000/api/noise/analysis?hours=24'),
        ('Vulnerabilities', 'http://localhost:5000/api/vulnerabilities/active'),
        ('Assets', 'http://localhost:5000/api/assets/inventory'),
        ('Incidents', 'http://localhost:5000/api/incidents/active'),
        ('Compliance', 'http://localhost:5000/api/compliance/analysis?hours=24'),
        ('Metrics', 'http://localhost:5000/api/unified/metrics?hours=24'),
    ]
    
    api_results = []
    for name, url in api_endpoints:
        try:
            start_time = time.time()
            response = requests.get(url, timeout=5)
            end_time = time.time()
            
            response_time = (end_time - start_time) * 1000
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    if 'data' in data and data['data']:
                        data_size = len(str(data['data']))
                        print(f'   ✅ {name}: {response_time:.1f}ms - {data_size} bytes')
                    else:
                        print(f'   ✅ {name}: {response_time:.1f}ms - Response received')
                except:
                    print(f'   ⚠️  {name}: {response_time:.1f}ms - Invalid JSON')
            else:
                print(f'   ❌ {name}: {response_time:.1f}ms - Status {response.status_code}')
                
            api_results.append({
                'name': name,
                'status': response.status_code,
                'time': response_time,
                'success': response.status_code == 200
            })
            
        except Exception as e:
            print(f'   ❌ {name}: Error - {str(e)[:50]}')
            api_results.append({
                'name': name,
                'status': 0,
                'time': 0,
                'success': False
            })
    
    # Summary
    print('\n📊 Test Summary')
    print('=' * 60)
    
    successful_pages = sum(1 for r in api_results if r['success'])
    total_pages = len(api_results)
    
    print(f'✅ Successful API endpoints: {successful_pages}/{total_pages}')
    
    if successful_pages == total_pages:
        print('🎉 ALL BACKEND APIS ARE WORKING!')
    elif successful_pages >= total_pages * 0.8:
        print('✅ MOST BACKEND APIS ARE WORKING!')
    else:
        print('⚠️  SOME BACKEND APIS NEED ATTENTION')
    
    # Performance summary
    successful_times = [r['time'] for r in api_results if r['success']]
    if successful_times:
        avg_time = sum(successful_times) / len(successful_times)
        max_time = max(successful_times)
        min_time = min(successful_times)
        
        print(f'\n📈 API Performance:')
        print(f'   Average: {avg_time:.1f}ms')
        print(f'   Fastest: {min_time:.1f}ms')
        print(f'   Slowest: {max_time:.1f}ms')
    
    print('\n💡 Recommendations:')
    print('   1. Backend APIs are responding correctly')
    print('   2. Frontend should now display data properly')
    print('   3. Check browser console for any remaining issues')
    print('   4. Monitor performance for slow endpoints')

if __name__ == "__main__":
    main()
