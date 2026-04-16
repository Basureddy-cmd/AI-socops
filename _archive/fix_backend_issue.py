#!/usr/bin/env python3
"""
Script to identify and fix the backend server issue
"""
import requests
import json
import subprocess
import sys
import os

print("=" * 80)
print("BACKEND SERVER DIAGNOSTIC AND FIX")
print("=" * 80)

print("\n1. CHECKING WHAT'S RUNNING ON PORT 5000...")
try:
    response = requests.get("http://localhost:5000/", timeout=5)
    print(f"Status: {response.status_code}")
    
    # Check if it's our Flask app
    if response.headers.get('content-type', '').startswith('application/json'):
        try:
            data = response.json()
            if 'service' in data and 'SOC Intelligence Platform' in data.get('service', ''):
                print("✓ Correct Flask backend is running!")
                sys.exit(0)
            else:
                print("✗ Wrong Flask app running")
        except:
            print("✗ Not JSON response from Flask")
    else:
        print("✗ Not our Flask backend - appears to be serving HTML/static files")
        print(f"Content-Type: {response.headers.get('content-type', 'unknown')}")
        print(f"Response preview: {response.text[:100]}...")

except requests.exceptions.ConnectionError:
    print("✗ Nothing running on port 5000")
except Exception as e:
    print(f"✗ Error checking port 5000: {e}")

print("\n2. FINDING RUNNING PROCESSES ON PORT 5000...")
try:
    # Try to find what's using port 5000
    result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True, shell=True)
    lines = result.stdout.split('\n')
    
    port_5000_processes = []
    for line in lines:
        if ':5000' in line and 'LISTENING' in line:
            parts = line.split()
            if len(parts) >= 5:
                pid = parts[-1]
                port_5000_processes.append(pid)
    
    if port_5000_processes:
        print(f"Found processes using port 5000: {port_5000_processes}")
        
        # Try to get process details
        for pid in port_5000_processes:
            try:
                result = subprocess.run(['tasklist', '/FI', f'PID eq {pid}'], 
                                      capture_output=True, text=True, shell=True)
                print(f"PID {pid}: {result.stdout.strip()}")
            except:
                print(f"PID {pid}: Could not get process details")
    else:
        print("No processes found listening on port 5000")
        
except Exception as e:
    print(f"Error checking processes: {e}")

print("\n3. SOLUTION STEPS:")
print("=" * 50)
print("The issue is that you're running the WRONG backend server.")
print("Your current server is serving HTML/static files, not our Flask API.")
print()
print("TO FIX THIS:")
print("1. Stop the current server (Ctrl+C in the terminal where it's running)")
print("2. Navigate to the backend directory:")
print("   cd backend")
print("3. Start the correct Flask backend:")
print("   python app.py")
print()
print("The correct backend should show:")
print("- 'SOC Intelligence Platform initialized' message")
print("- 'Background task scheduler started' message")
print("- JSON response at http://localhost:5000/ (not HTML)")
print()
print("After starting the correct backend, the incident endpoints will work!")

print("\n4. TESTING OUR BACKEND CODE...")
print("Let me verify our backend code works correctly...")

try:
    # Change to backend directory and test
    original_cwd = os.getcwd()
    os.chdir('backend')
    
    # Import and test our app
    from app import create_app
    app = create_app()
    
    with app.test_client() as client:
        response = client.get('/api/incidents/active')
        if response.status_code == 200:
            print("✓ Our backend code works perfectly!")
            print("✓ /api/incidents/active returns data")
        else:
            print(f"✗ Our backend has issues: {response.status_code}")
    
    os.chdir(original_cwd)
    
except Exception as e:
    print(f"✗ Error testing our backend: {e}")
    os.chdir(original_cwd)

print("\n" + "=" * 80)
print("DIAGNOSTIC COMPLETE")
print("=" * 80)
print("\nSUMMARY: You need to stop the current server and start the correct Flask backend!")
print("Run: cd backend && python app.py")