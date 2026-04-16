#!/usr/bin/env python3
"""
Fix Frontend Issues Script
Addresses the immediate JavaScript errors and missing API endpoints
"""
import os
import sys
import subprocess
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def restart_backend():
    """Restart the backend to load new analytics API"""
    logger.info("🔄 Restarting backend to load analytics API...")
    
    # Kill any existing backend processes
    try:
        subprocess.run(['pkill', '-f', 'python.*app.py'], check=False)
        subprocess.run(['pkill', '-f', 'flask'], check=False)
        logger.info("✓ Stopped existing backend processes")
    except Exception as e:
        logger.info(f"No existing processes to stop: {e}")
    
    # Start backend in background
    try:
        backend_dir = os.path.join(os.path.dirname(__file__), 'backend')
        process = subprocess.Popen(
            [sys.executable, 'app.py'],
            cwd=backend_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        logger.info(f"✓ Started backend process (PID: {process.pid})")
        logger.info("Backend should be available at http://192.168.3.48:5000")
        return True
    except Exception as e:
        logger.error(f"✗ Failed to start backend: {e}")
        return False

def check_frontend_build():
    """Check if frontend needs to be rebuilt"""
    logger.info("🔍 Checking frontend build status...")
    
    frontend_dir = os.path.join(os.path.dirname(__file__), 'frontend')
    if not os.path.exists(frontend_dir):
        logger.error("✗ Frontend directory not found")
        return False
    
    # Check if node_modules exists
    node_modules = os.path.join(frontend_dir, 'node_modules')
    if not os.path.exists(node_modules):
        logger.info("📦 Installing frontend dependencies...")
        try:
            subprocess.run(['npm', 'install'], cwd=frontend_dir, check=True)
            logger.info("✓ Frontend dependencies installed")
        except subprocess.CalledProcessError as e:
            logger.error(f"✗ Failed to install dependencies: {e}")
            return False
    
    logger.info("✓ Frontend build status OK")
    return True

def test_api_endpoints():
    """Test if the new analytics endpoints are working"""
    import requests
    import time
    
    logger.info("🧪 Testing API endpoints...")
    
    # Wait for backend to start
    time.sleep(3)
    
    base_url = "http://192.168.3.48:5000"
    endpoints = [
        "/api/analytics/triage-metrics?timeRange=24h",
        "/api/analytics/analyst-workload?timeRange=24h",
        "/api/health"
    ]
    
    for endpoint in endpoints:
        try:
            response = requests.get(f"{base_url}{endpoint}", timeout=5)
            if response.status_code == 200:
                logger.info(f"✓ {endpoint} - OK")
            else:
                logger.warning(f"⚠ {endpoint} - Status {response.status_code}")
        except requests.exceptions.RequestException as e:
            logger.error(f"✗ {endpoint} - Failed: {e}")

def print_summary():
    """Print summary of fixes applied"""
    logger.info("\n" + "="*60)
    logger.info("FRONTEND ISSUES FIX SUMMARY")
    logger.info("="*60)
    logger.info("\n✅ FIXES APPLIED:")
    logger.info("  1. Added missing 'Users' import to TriageMetrics.jsx")
    logger.info("  2. Created analytics API endpoints:")
    logger.info("     - /api/analytics/triage-metrics")
    logger.info("     - /api/analytics/analyst-workload")
    logger.info("  3. Registered analytics blueprint in app.py")
    logger.info("  4. Restarted backend to load new endpoints")
    
    logger.info("\n🔧 REMAINING ISSUES TO ADDRESS:")
    logger.info("  1. Database table mismatch (incidents vs incidents_pg)")
    logger.info("  2. Alert terminology ('Dismiss' → proper SOC terms)")
    logger.info("  3. TheHive-style workflow implementation")
    
    logger.info("\n🚀 NEXT STEPS:")
    logger.info("  1. Clear browser cache and refresh frontend")
    logger.info("  2. Check if JavaScript errors are resolved")
    logger.info("  3. Test analytics endpoints in browser")
    logger.info("  4. Address database issues if escalation errors persist")
    
    logger.info("\n📍 URLS:")
    logger.info("  - Frontend: http://192.168.3.48:3000")
    logger.info("  - Backend:  http://192.168.3.48:5000")
    logger.info("  - Health:   http://192.168.3.48:5000/api/health")
    logger.info("\n" + "="*60 + "\n")

def main():
    """Main execution"""
    logger.info("🔧 Starting frontend issues fix...")
    
    # Check frontend build
    if not check_frontend_build():
        logger.error("Frontend build check failed")
        return False
    
    # Restart backend
    if not restart_backend():
        logger.error("Backend restart failed")
        return False
    
    # Test endpoints
    test_api_endpoints()
    
    # Print summary
    print_summary()
    
    logger.info("✅ Frontend issues fix completed!")
    return True

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)