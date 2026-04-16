#!/usr/bin/env python3
"""
Test forensic endpoint to verify it's fixed
"""
import requests
import json

def test_forensic_endpoint():
    """Test forensic scores endpoint"""
    try:
        response = requests.get('http://localhost:5000/api/forensic/scores?hours=24', timeout=10)
        
        print(f'Status Code: {response.status_code}')
        print(f'Response Time: {response.elapsed.total_seconds()*1000:.1f}ms')
        
        if response.status_code == 200:
            try:
                data = response.json()
                print(f'Data Keys: {list(data.keys())}')
                if 'data' in data:
                    print(f'Forensic Data: {len(str(data["data"]))} bytes')
            except json.JSONDecodeError:
                print(f'Raw Response: {response.text[:200]}')
        else:
            print(f'Error Response: {response.text[:200]}')
            
    except Exception as e:
        print(f'Test Error: {e}')

if __name__ == "__main__":
    test_forensic_endpoint()
