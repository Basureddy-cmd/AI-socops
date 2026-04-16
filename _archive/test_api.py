"""
Test script for SOC Intelligence Platform API
"""
import requests
import json
import time
from datetime import datetime

BASE_URL = "http://localhost:5000"

def test_endpoint(name, endpoint):
    """Test a single endpoint"""
    print(f"\n{'='*60}")
    print(f"Testing: {name}")
    print(f"Endpoint: {endpoint}")
    print(f"{'='*60}")
    
    try:
        start_time = time.time()
        response = requests.get(f"{BASE_URL}{endpoint}", timeout=120)  # Increased to 120s
        duration = time.time() - start_time
        
        print(f"Status Code: {response.status_code}")
        print(f"Response Time: {duration:.2f}s")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Response: {json.dumps(data, indent=2)[:500]}...")
            return True
        else:
            print(f"Error: {response.text}")
            return False
    except requests.exceptions.Timeout:
        print(f"⚠️  TIMEOUT after 120 seconds")
        return False
    except Exception as e:
        print(f"Exception: {e}")
        return False

def main():
    """Run all tests"""
    print(f"\n{'#'*60}")
    print(f"SOC Intelligence Platform API Tests")
    print(f"Time: {datetime.now()}")
    print(f"{'#'*60}")
    
    tests = [
        ("Root Endpoint", "/"),
        ("Health Check", "/health"),
        ("Dashboard Overview", "/api/dashboard/overview?hours=24"),
        ("Threat Detection", "/api/dashboard/threat-detection?hours=24"),
        ("Noise Analysis", "/api/noise/analysis?hours=24"),
        ("ML Suppression", "/api/ml/suppression?hours=24"),
        ("Forensic Scores", "/api/forensic/scores?hours=24"),
        ("MITRE Analysis", "/api/mitre/analysis?hours=24"),
        ("Gap Analysis", "/api/gap/analysis?hours=24&days=60"),
        ("Compliance Analysis", "/api/compliance/analysis?hours=24"),
        ("Asset Inventory", "/api/assets/inventory"),
    ]
    
    results = []
    total_time = 0
    
    for name, endpoint in tests:
        start = time.time()
        success = test_endpoint(name, endpoint)
        elapsed = time.time() - start
        total_time += elapsed
        results.append((name, success, elapsed))
    
    # Summary
    print(f"\n{'='*60}")
    print("TEST SUMMARY")
    print(f"{'='*60}")
    
    passed = sum(1 for _, success, _ in results if success)
    total = len(results)
    
    for name, success, elapsed in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{status} - {name} ({elapsed:.2f}s)")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    print(f"Total Time: {total_time:.2f}s")
    print(f"{'='*60}\n")

if __name__ == "__main__":
    main()
