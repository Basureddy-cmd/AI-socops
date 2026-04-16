#!/usr/bin/env python3
"""
Test the endpoints that were failing to verify they're now fixed
"""
import requests
import time

def test_endpoint(name, url):
    """Test a single endpoint"""
    try:
        start_time = time.time()
        response = requests.get(url, timeout=10)
        end_time = time.time()
        
        response_time = (end_time - start_time) * 1000
        
        if response.status_code == 200:
            try:
                data = response.json()
                if 'data' in data:
                    data_size = len(str(data['data']))
                    print(f'✅ {name}: {response_time:.1f}ms - {data_size} bytes')
                else:
                    print(f'✅ {name}: {response_time:.1f}ms - Response received')
            except:
                print(f'✅ {name}: {response_time:.1f}ms - Response received')
        else:
            print(f'❌ {name}: {response_time:.1f}ms - Status {response.status_code}')
            
    except Exception as e:
        print(f'❌ {name}: Error - {str(e)[:50]}')

def main():
    """Test previously failing endpoints"""
    base_url = 'http://localhost:5000'
    
    print('🔍 Testing Previously Failing Endpoints')
    print('=' * 60)
    
    # Test endpoints that were showing 500 errors
    endpoints = [
        ('Vulnerabilities Summary', f'{base_url}/api/vulnerabilities/summary'),
        ('Vulnerabilities Statistics', f'{base_url}/api/vulnerabilities/statistics?days=30'),
        ('Vulnerabilities Top CVEs', f'{base_url}/api/vulnerabilities/top-cves?limit=10'),
        ('Forensic Scores', f'{base_url}/api/forensic/scores?hours=24'),
        ('MITRE Analysis', f'{base_url}/api/mitre/analysis?hours=24'),
        ('Gap Analysis', f'{base_url}/api/gap/analysis?hours=24&days=60'),
        ('ML Suppression', f'{base_url}/api/ml/suppression?current_hours=24&historical_hours=168'),
    ]
    
    for name, url in endpoints:
        test_endpoint(name, url)
    
    # Test some working endpoints for comparison
    print(f'\n🔍 Testing Known Working Endpoints (for comparison)')
    print('=' * 60)
    
    working_endpoints = [
        ('Health Check', f'{base_url}/api/health'),
        ('Dashboard Overview', f'{base_url}/api/dashboard/overview?hours=24'),
        ('Security Posture', f'{base_url}/api/security/posture?hours=24'),
    ]
    
    for name, url in working_endpoints:
        test_endpoint(name, url)
    
    print(f'\n📊 Summary')
    print('=' * 60)
    print('If all endpoints show ✅, then the web console errors should be resolved!')
    print('Access your application at: http://localhost:3000')

if __name__ == "__main__":
    main()
