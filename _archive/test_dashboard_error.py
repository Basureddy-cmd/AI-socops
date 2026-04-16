#!/usr/bin/env python3
"""
Test dashboard endpoint and diagnose 500 error
"""
import requests
import json
import time

def test_dashboard_endpoint():
    """Test dashboard endpoint specifically"""
    base_url = 'http://localhost:5000'
    
    print('🔍 Testing Dashboard Endpoint')
    print('=' * 50)
    
    # Test 1: Basic health check
    print('\n1. Testing health endpoint...')
    try:
        health_response = requests.get(f'{base_url}/api/health', timeout=5)
        print(f'   Health: {health_response.status_code} - {health_response.text[:100]}')
    except Exception as e:
        print(f'   Health Error: {e}')
    
    # Test 2: Dashboard overview with different parameters
    print('\n2. Testing dashboard overview...')
    
    test_params = [
        {},  # No parameters
        {'time_range': '24h'},
        {'time_range': '7d'},
        {'time_range': '30d'},
        {'hours': 24},
        {'hours': 168}
    ]
    
    for i, params in enumerate(test_params):
        print(f'\n   Test {i+1}: {params}')
        try:
            start_time = time.time()
            
            if params:
                param_string = '&'.join([f'{k}={v}' for k, v in params.items()])
                url = f'{base_url}/api/dashboard/overview?{param_string}'
            else:
                url = f'{base_url}/api/dashboard/overview'
            
            response = requests.get(url, timeout=10)
            end_time = time.time()
            
            response_time = (end_time - start_time) * 1000
            
            print(f'   Status: {response.status_code}')
            print(f'   Time: {response_time:.1f}ms')
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    if 'data' in data:
                        print(f'   Data keys: {list(data["data"].keys())}')
                    else:
                        print(f'   Data keys: {list(data.keys())}')
                except:
                    print(f'   Response: {response.text[:200]}')
            else:
                print(f'   Error: {response.text[:200]}')
                
        except Exception as e:
            print(f'   Exception: {e}')
    
    # Test 3: Check if dashboard API exists
    print('\n3. Checking available API endpoints...')
    try:
        routes_response = requests.get(f'{base_url}/api/', timeout=5)
        print(f'   Available routes: {routes_response.status_code}')
        if routes_response.status_code == 200:
            print(f'   Routes: {routes_response.text[:200]}')
    except:
        print('   Could not get routes')
    
    # Test 4: Check backend logs for errors
    print('\n4. Checking for common issues...')
    
    # Test database connection
    try:
        import psycopg2
        conn = psycopg2.connect('postgresql://soc_analyst:soc_secure_2026@localhost:5432/soc_platform_enhanced')
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM incident_timeline_pg')
        count = cursor.fetchone()[0]
        print(f'   Database test: {count} timeline records found')
        conn.close()
    except Exception as e:
        print(f'   Database test failed: {e}')
    
    # Test Wazuh connection
    try:
        wazuh_response = requests.get('https://103.139.59.211:55000/health', timeout=5, verify=False)
        print(f'   Wazuh health: {wazuh_response.status_code}')
    except:
        print('   Wazuh health check failed')

if __name__ == "__main__":
    test_dashboard_endpoint()
