#!/usr/bin/env python3
"""
Fix CORS Issue for SOC Platform
This script updates the Flask app to properly handle CORS for your frontend IP
"""

import os
import sys

def fix_cors_configuration():
    """Update the Flask app CORS configuration"""
    
    # Read the current app.py
    app_file = "backend/app.py"
    
    if not os.path.exists(app_file):
        print("❌ backend/app.py not found!")
        return False
    
    with open(app_file, 'r') as f:
        content = f.read()
    
    # Check if CORS is already configured correctly
    if '"http://192.168.3.48:3000"' in content:
        print("✅ CORS already configured for your frontend IP")
        return True
    
    # Update CORS configuration
    old_cors = '''    # Enable CORS with specific configuration
    CORS(app, resources={
        r"/api/*": {
            "origins": [
                "http://127.0.0.1:3000", 
                "http://localhost:3000",
                "http://192.168.3.48:3000"  # Add your actual frontend IP
            ],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization", "X-API-Key"],
            "supports_credentials": True
        }
    })'''
    
    new_cors = '''    # Enable CORS with specific configuration
    CORS(app, resources={
        r"/api/*": {
            "origins": [
                "http://127.0.0.1:3000", 
                "http://localhost:3000",
                "http://192.168.3.48:3000",  # Your frontend IP
                "http://0.0.0.0:3000",
                "*"  # Allow all origins for development
            ],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization", "X-API-Key"],
            "supports_credentials": True
        }
    })'''
    
    # Replace the CORS configuration
    if old_cors in content:
        content = content.replace(old_cors, new_cors)
        
        with open(app_file, 'w') as f:
            f.write(content)
        
        print("✅ Updated CORS configuration in backend/app.py")
        return True
    else:
        print("⚠️  Could not find exact CORS configuration to update")
        print("Please manually update the CORS origins in backend/app.py")
        return False

def start_backend_with_correct_host():
    """Start the backend with correct host binding"""
    
    print("\n🚀 Starting SOC Platform Backend...")
    print("📍 Backend will be available at:")
    print("   - http://localhost:5000")
    print("   - http://192.168.3.48:5000")
    print("   - http://0.0.0.0:5000")
    
    # Change to backend directory
    os.chdir("backend")
    
    # Start the Flask app with host binding
    os.system("python app.py")

if __name__ == "__main__":
    print("🔧 SOC Platform CORS Fix")
    print("=" * 50)
    
    # Fix CORS configuration
    if fix_cors_configuration():
        print("\n✅ CORS configuration updated successfully!")
        
        print("\n📋 Next Steps:")
        print("1. Start the backend: python backend/app.py")
        print("2. Make sure backend runs on 0.0.0.0:5000 (not just localhost)")
        print("3. Your frontend should now be able to connect")
        
        # Ask if user wants to start backend now
        response = input("\n🤔 Start backend now? (y/n): ").lower().strip()
        if response in ['y', 'yes']:
            start_backend_with_correct_host()
    else:
        print("\n❌ Failed to update CORS configuration")
        print("Please manually update backend/app.py CORS settings")