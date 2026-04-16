#!/usr/bin/env python3
"""
Start SOC Platform Backend
Ensures the backend starts with correct configuration for CORS
"""

import os
import sys
import subprocess
import time

def check_requirements():
    """Check if required packages are installed"""
    
    print("🔍 Checking requirements...")
    
    required_packages = [
        'flask',
        'flask-cors',
        'requests',
        'python-dotenv'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"✅ {package}")
        except ImportError:
            missing_packages.append(package)
            print(f"❌ {package}")
    
    if missing_packages:
        print(f"\n⚠️  Missing packages: {', '.join(missing_packages)}")
        print("Install with: pip install " + " ".join(missing_packages))
        return False
    
    return True

def start_backend():
    """Start the Flask backend"""
    
    print("\n🚀 Starting SOC Platform Backend...")
    
    # Change to backend directory
    backend_dir = "backend"
    if not os.path.exists(backend_dir):
        print("❌ Backend directory not found!")
        return False
    
    # Check if app.py exists
    app_file = os.path.join(backend_dir, "app.py")
    if not os.path.exists(app_file):
        print("❌ backend/app.py not found!")
        return False
    
    print("📍 Backend will be available at:")
    print("   - http://localhost:5000")
    print("   - http://192.168.3.48:5000")
    print("   - http://0.0.0.0:5000")
    print("\n🔗 Your frontend should connect to: http://192.168.3.48:5000")
    print("\n" + "=" * 50)
    
    # Start the backend
    try:
        os.chdir(backend_dir)
        
        # Set environment variables
        env = os.environ.copy()
        env['FLASK_ENV'] = 'development'
        env['FLASK_DEBUG'] = '1'
        
        # Start Flask app
        subprocess.run([sys.executable, "app.py"], env=env)
        
    except KeyboardInterrupt:
        print("\n\n🛑 Backend stopped by user")
    except Exception as e:
        print(f"\n❌ Error starting backend: {str(e)}")
        return False
    
    return True

def main():
    """Main function"""
    
    print("🚀 SOC Platform Backend Starter")
    print("=" * 50)
    
    # Check requirements
    if not check_requirements():
        print("\n❌ Requirements check failed!")
        sys.exit(1)
    
    # Start backend
    if not start_backend():
        print("\n❌ Failed to start backend!")
        sys.exit(1)

if __name__ == "__main__":
    main()