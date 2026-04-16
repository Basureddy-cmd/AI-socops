#!/usr/bin/env python3
"""
Script to start the correct Flask backend for incident management
"""
import os
import sys
import subprocess
import time
import requests

print("=" * 80)
print("STARTING CORRECT FLASK BACKEND")
print("=" * 80)

# Step 1: Kill any existing processes on port 5000
print("\n1. STOPPING EXISTING SERVERS ON PORT 5000...")
try:
    # Kill processes using port 5000
    result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True, shell=True)
    lines = result.stdout.split('\n')
    
    pids_to_kill = []
    for line in lines:
        if ':5000' in line and 'LISTENING' in line:
            parts = line.split()
            if len(parts) >= 5:
                pid = parts[-1]
                if pid.isdigit():
                    pids_to_kill.append(pid)
    
    for pid in set(pids_to_kill):  # Remove duplicates
        try:
            subprocess.run(['taskkill', '/PID', pid, '/F'], 
                         capture_output=True, shell=True)
            print(f"   ✓ Killed process PID {pid}")
        except:
            print(f"   ✗ Could not kill PID {pid}")
    
    if not pids_to_kill:
        print("   No processes found on port 5000")
    
    # Wait a moment for processes to fully terminate
    time.sleep(2)
    
except Exception as e:
    print(f"   Error stopping processes: {e}")

# Step 2: Navigate to backend directory
print("\n2. NAVIGATING TO BACKEND DIRECTORY...")
try:
    backend_dir = os.path.join(os.getcwd(), 'backend')
    if os.path.exists(backend_dir):
        os.chdir(backend_dir)
        print(f"   ✓ Changed to: {os.getcwd()}")
    else:
        print(f"   ✗ Backend directory not found: {backend_dir}")
        sys.exit(1)
except Exception as e:
    print(f"   ✗ Error changing directory: {e}")
    sys.exit(1)

# Step 3: Check if app.py exists
print("\n3. CHECKING FLASK APP...")
if os.path.exists('app.py'):
    print("   ✓ app.py found")
else:
    print("   ✗ app.py not found in backend directory")
    sys.exit(1)

# Step 4: Start the Flask backend
print("\n4. STARTING FLASK BACKEND...")
print("   Command: python app.py")
print("   This will start the correct Flask backend with incident management APIs")
print("   You should see:")
print("   - 'Background task scheduler started' message")
print("   - 'SOC Intelligence Platform initialized' message")
print("   - Server running on http://127.0.0.1:5000")
print()
print("   Press Ctrl+C to stop the server when needed")
print()
print("=" * 80)
print("STARTING SERVER NOW...")
print("=" * 80)

# Start the Flask app
try:
    subprocess.run([sys.executable, 'app.py'], check=True)
except KeyboardInterrupt:
    print("\n\nServer stopped by user")
except Exception as e:
    print(f"\nError starting Flask app: {e}")