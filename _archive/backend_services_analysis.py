#!/usr/bin/env python3
"""
Backend services and Wazuh connection analysis
"""
import requests
import time
import subprocess
import json
from concurrent.futures import ThreadPoolExecutor
import sys

def test_wazuh_connections():
    """Test Wazuh API and Indexer connections"""
    print('🌐 Wazuh Connection Analysis')
    print('=' * 60)
    
    wazuh_endpoints = [
        ('https://103.139.59.211:55000/health', 'Wazuh Manager API'),
        ('https://103.139.59.211:55000/agents', 'Wazuh Agents List'),
        ('https://103.139.59.211:9200/_cluster/health', 'Wazuh Indexer Health'),
        ('https://103.139.59.211:9200/_cat/indices', 'Wazuh Indices List'),
    ]
    
    results = []
    
    for url, description in wazuh_endpoints:
        try:
            start_time = time.time()
            response = requests.get(url, timeout=10, verify=False)
            end_time = time.time()
            
            response_time = (end_time - start_time) * 1000
            
            result = {
                'service': description,
                'url': url,
                'status_code': response.status_code,
                'response_time_ms': response_time,
                'success': response.status_code == 200
            }
            results.append(result)
            
            status = '✅' if response.status_code == 200 else '❌'
            print(f'{status} {description:<25} {response_time:>8.1f}ms  {response.status_code}')
            
        except requests.exceptions.SSLError:
            print(f'⚠️  {description:<25} SSL_ERROR  (insecure connection)')
            results.append({'service': description, 'success': False, 'error': 'SSL Error'})
        except requests.exceptions.Timeout:
            print(f'⏰ {description:<25} TIMEOUT   (connection failed)')
            results.append({'service': description, 'success': False, 'error': 'Timeout'})
        except Exception as e:
            print(f'❌ {description:<25} ERROR     {str(e)[:20]}')
            results.append({'service': description, 'success': False, 'error': str(e)})
    
    return results

def test_backend_services():
    """Test backend service components"""
    print(f'\n🔧 Backend Service Analysis')
    print('=' * 60)
    
    # Test Flask app
    try:
        start_time = time.time()
        response = requests.get('http://localhost:5000/api/health', timeout=5)
        flask_time = (time.time() - start_time) * 1000
        
        if response.status_code == 200:
            print(f'✅ Flask App Health: {flask_time:.1f}ms')
        else:
            print(f'❌ Flask App Health: Status {response.status_code}')
    except Exception as e:
        print(f'❌ Flask App Health: {str(e)[:30]}')
    
    # Test key backend modules
    backend_modules = [
        'core.wazuh_client',
        'services.asset_service', 
        'services.unified_alert_service',
        'processors.noise_analyzer',
        'processors.alert_enrichment'
    ]
    
    print(f'\n📦 Backend Module Check:')
    for module in backend_modules:
        try:
            # Try to import the module
            exec(f"from {module} import *")
            print(f'✅ {module:<30} OK')
        except ImportError as e:
            print(f'❌ {module:<30} MISSING - {str(e)[:30]}')
        except Exception as e:
            print(f'⚠️  {module:<30} ERROR - {str(e)[:30]}')

def analyze_slow_endpoints():
    """Analyze the slowest endpoints from our previous test"""
    print(f'\n🐌 Slow Endpoint Analysis')
    print('=' * 60)
    
    slow_endpoints = [
        ('/api/assets/inventory', 11600.2, 'AssetService.get_asset_inventory_with_risk'),
        ('/api/unified/metrics', 8348.0, 'UnifiedAlertService.get_metrics'),
        ('/api/noise/analysis', 7274.3, 'NoiseAnalyzer.analyze_noise'),
        ('/api/unified/alerts/triage', 6414.1, 'UnifiedAlertService.get_alerts_for_triage'),
        ('/api/vulnerabilities/active', 5769.6, 'VulnerabilityService.get_active_vulnerabilities'),
    ]
    
    for endpoint, time_ms, likely_service in slow_endpoints:
        print(f'🐌 {endpoint:<30} {time_ms:>8.1f}ms')
        print(f'   📝 Likely service: {likely_service}')
        print(f'   💡 Potential issues:')
        
        if 'assets' in endpoint:
            print(f'      • Multiple Wazuh API calls for agent data')
            print(f'      • Risk calculation processing')
            print(f'      • Vulnerability aggregation')
        elif 'metrics' in endpoint:
            print(f'      • Large data aggregation')
            print(f'      • Multiple database queries')
            print(f'      • Statistical calculations')
        elif 'noise' in endpoint:
            print(f'      • Complex alert analysis')
            print(f'      • Pattern detection algorithms')
            print(f'      • Historical data processing')
        elif 'triage' in endpoint:
            print(f'      • Alert filtering and sorting')
            print(f'      • Pagination processing')
            print(f'      • Alert enrichment')
        elif 'vulnerabilities' in endpoint:
            print(f'      • CVE database lookups')
            print(f'      • CVSS score calculations')
            print(f'      • Agent vulnerability mapping')
        
        print(f'   🔧 Optimizations:')
        print(f'      • Add response caching')
        print(f'      • Optimize database queries')
        print(f'      • Implement pagination')
        print(f'      • Use background processing')
        print()

def check_cache_status():
    """Check if caching is implemented"""
    print(f'💾 Cache Implementation Check')
    print('=' * 60)
    
    try:
        # Check if Flask-Caching is used
        with open('e:/soc-AI-ops/backend/app.py', 'r') as f:
            app_content = f.read()
            
        if 'flask_caching' in app_content or 'Cache' in app_content:
            print(f'✅ Flask-Caching appears to be imported')
        else:
            print(f'❌ Flask-Caching not found in app.py')
        
        # Check cache service
        try:
            with open('e:/soc-AI-ops/backend/services/cache_service.py', 'r') as f:
                cache_content = f.read()
                print(f'✅ Cache service exists')
                
            if 'redis' in cache_content.lower():
                print(f'✅ Redis caching implemented')
            elif 'simple' in cache_content.lower():
                print(f'⚠️  Simple caching (consider Redis for production)')
        except FileNotFoundError:
            print(f'❌ Cache service not found')
        
    except Exception as e:
        print(f'❌ Error checking cache implementation: {e}')

def check_database_status():
    """Check database setup and status"""
    print(f'\n🗄️  Database Status Check')
    print('=' * 60)
    
    # Check if PostgreSQL is running
    try:
        result = subprocess.run(['pg_isready'], capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            print(f'✅ PostgreSQL is running')
        else:
            print(f'❌ PostgreSQL is not running')
    except FileNotFoundError:
        print(f'❌ PostgreSQL not installed or not in PATH')
    except Exception as e:
        print(f'⚠️  Could not check PostgreSQL status: {e}')
    
    # Check database creation scripts
    db_scripts = [
        'e:/soc-AI-ops/backend/database/setup_database.py',
        'e:/soc-AI-ops/backend/database/create_database.py',
        'e:/soc-AI-ops/backend/database/migrate.py'
    ]
    
    print(f'\n📋 Database Scripts:')
    for script in db_scripts:
        try:
            with open(script, 'r') as f:
                content = f.read()
                print(f'✅ {script.split("/")[-1]:<25} Found')
        except FileNotFoundError:
            print(f'❌ {script.split("/")[-1]:<25} Missing')

def main():
    """Main analysis function"""
    print('🔍 Comprehensive Backend Analysis')
    print('=' * 70)
    
    # Test Wazuh connections
    wazuh_results = test_wazuh_connections()
    
    # Test backend services
    test_backend_services()
    
    # Analyze slow endpoints
    analyze_slow_endpoints()
    
    # Check cache implementation
    check_cache_status()
    
    # Check database status
    check_database_status()
    
    # Summary
    print(f'\n🎯 Bottleneck Summary & Recommendations')
    print('=' * 70)
    
    successful_wazuh = sum(1 for r in wazuh_results if r['success'])
    print(f'🌐 Wazuh Services: {successful_wazuh}/{len(wazuh_results)} working')
    
    print(f'\n🚨 Critical Issues:')
    print(f'   • Database connection failed (soc_ops_db doesn\'t exist)')
    print(f'   • Multiple API endpoints timing out (>10s)')
    print(f'   • No response caching implemented')
    
    print(f'\n⚠️  Performance Issues:')
    print(f'   • Asset inventory: 11.6s (needs optimization)')
    print(f'   • Metrics aggregation: 8.3s (needs caching)')
    print(f'   • Noise analysis: 7.3s (needs optimization)')
    
    print(f'\n💡 Immediate Actions:')
    print(f'   1. Setup/create database: python backend/database/setup_database.py')
    print(f'   2. Implement response caching for slow endpoints')
    print(f'   3. Optimize Wazuh API calls (batch requests)')
    print(f'   4. Add database query optimization')
    print(f'   5. Implement background processing for heavy calculations')

if __name__ == "__main__":
    main()
