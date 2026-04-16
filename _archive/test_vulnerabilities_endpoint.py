#!/usr/bin/env python3
"""
Test the vulnerabilities endpoint specifically to diagnose the 500 error
"""
import requests
import json

def test_vulnerabilities_endpoint():
    """Test vulnerabilities endpoint in detail"""
    base_url = 'http://localhost:5000'
    
    print('🔍 Testing Vulnerabilities Endpoint')
    print('=' * 50)
    
    # Test 1: Basic endpoint
    print('\n1. Testing basic vulnerabilities endpoint...')
    try:
        response = requests.get(f'{base_url}/api/vulnerabilities/active', timeout=10)
        print(f'   Status: {response.status_code}')
        print(f'   Response time: {response.elapsed.total_seconds()*1000:.1f}ms')
        
        if response.status_code == 500:
            print(f'   Error: {response.text[:500]}')
        elif response.status_code == 200:
            try:
                data = response.json()
                print(f'   Data keys: {list(data.keys())}')
                if 'data' in data:
                    print(f'   Data content: {data["data"]}')
            except:
                print(f'   Raw response: {response.text[:200]}')
        
    except Exception as e:
        print(f'   Exception: {e}')
    
    # Test 2: Check if vulnerability service exists
    print('\n2. Checking vulnerability service...')
    try:
        import sys
        import os
        
        # Add backend to path
        backend_path = os.path.dirname(os.path.abspath(__file__))
        if backend_path not in sys.path:
            sys.path.append(backend_path)
        
        from services.vulnerability_service import VulnerabilityService
        
        service = VulnerabilityService()
        print(f'   ✅ VulnerabilityService imported successfully')
        
        # Test service methods
        if hasattr(service, 'get_active_vulnerabilities'):
            print(f'   ✅ get_active_vulnerabilities method exists')
        else:
            print(f'   ❌ get_active_vulnerabilities method missing')
            
    except ImportError as e:
        print(f'   ❌ Import error: {e}')
    
    # Test 3: Check database tables for vulnerabilities
    print('\n3. Checking database tables...')
    try:
        import psycopg2
        from dotenv import load_dotenv
        
        load_dotenv()
        conn = psycopg2.connect('postgresql://soc_analyst:soc_secure_2026@localhost:5432/soc_platform_enhanced')
        cursor = conn.cursor()
        
        # Check for vulnerability-related tables
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND (table_name LIKE '%vulnerability%' OR table_name LIKE '%cve%')
            ORDER BY table_name;
        """)
        
        vuln_tables = cursor.fetchall()
        
        if vuln_tables:
            print(f'   Found vulnerability tables:')
            for table in vuln_tables:
                print(f'   • {table[0]}')
        else:
            print(f'   No vulnerability tables found')
        
        conn.close()
        
    except Exception as e:
        print(f'   Database check error: {e}')
    
    # Test 4: Check vulnerability API route file
    print('\n4. Checking vulnerability API route...')
    try:
        with open('e:/soc-AI-ops/backend/routes/vulnerability_api.py', 'r') as f:
            content = f.read()
            
        if 'def get_active_vulnerabilities' in content:
            print(f'   ✅ get_active_vulnerabilities function found')
            
            # Extract the function
            lines = content.split('\n')
            func_start = None
            func_end = None
            
            for i, line in enumerate(lines):
                if 'def get_active_vulnerabilities' in line:
                    func_start = i
                elif func_start is not None and line.strip().startswith('def ') and i > func_start:
                    func_end = i
                    break
            
            if func_start is not None and func_end is not None:
                print(f'   Function lines: {func_start+1} to {func_end}')
                for i in range(func_start, min(func_end+1, len(lines))):
                    print(f'     {i+1:2d}: {lines[i][:80]}')
        else:
            print(f'   ❌ get_active_vulnerabilities function not found')
            
    except Exception as e:
        print(f'   File check error: {e}')

if __name__ == "__main__":
    test_vulnerabilities_endpoint()
