#!/usr/bin/env python3
"""
API Key Setup Script
Sets up your threat intelligence API keys for the SOC platform
"""
import os

def setup_api_keys():
    """Set up API keys as environment variables"""
    
    # Your API keys
    api_keys = {
        'ABUSEIPDB_API_KEY': 'db3dd73bc2ab7e1fcee8f721272c60064215122ca85b071026869ed6c62d231ae911a2e0e8654bb5',
        'VIRUSTOTAL_API_KEY': '3e2571330432de722176561c5e4a15ec505bd524f3de5063bfc7879a8a1fc28b',
        'OTX_API_KEY': '8edd1af07d5539e577b42bae5c30205c5d44a88126c098f62597e6a857e9a6d9'
    }
    
    print("🔑 Setting up Threat Intelligence API Keys...")
    
    # Set environment variables for current session
    for key, value in api_keys.items():
        os.environ[key] = value
        print(f"✅ {key} configured")
    
    print("\n📋 API Keys configured for current session!")
    print("   - AbuseIPDB: Ready (1000 requests/day)")
    print("   - VirusTotal: Ready (4 requests/minute)")  
    print("   - AlienVault OTX: Ready (100 requests/minute)")
    
    return api_keys

def create_env_file():
    """Create .env file for persistent configuration"""
    
    env_content = """# Threat Intelligence API Keys
ABUSEIPDB_API_KEY=db3dd73bc2ab7e1fcee8f721272c60064215122ca85b071026869ed6c62d231ae911a2e0e8654bb5
VIRUSTOTAL_API_KEY=3e2571330432de722176561c5e4a15ec505bd524f3de5063bfc7879a8a1fc28b
OTX_API_KEY=8edd1af07d5539e577b42bae5c30205c5d44a88126c098f62597e6a857e9a6d9

# Redis Configuration (optional)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
"""
    
    try:
        with open('.env', 'w') as f:
            f.write(env_content)
        print("✅ Created .env file for persistent API key storage")
        print("   - Keys will be available after restart")
        print("   - Add .env to .gitignore to keep keys secure")
        return True
    except Exception as e:
        print(f"⚠️  Could not create .env file: {e}")
        return False

def test_api_keys():
    """Test that API keys are working"""
    print("\n🧪 Testing API Key Configuration...")
    
    try:
        import sys
        sys.path.append('backend')
        
        from config.threat_intelligence_config import get_threat_intelligence_config, validate_config
        
        config = get_threat_intelligence_config()
        validated_config = validate_config(config)
        
        print("  Configuration test:")
        print(f"    VirusTotal API key: {'✅ Configured' if config.get('virustotal_api_key') else '❌ Missing'}")
        print(f"    AbuseIPDB API key: {'✅ Configured' if config.get('abuseipdb_api_key') else '❌ Missing'}")
        print(f"    OTX API key: {'✅ Configured' if config.get('otx_api_key') else '❌ Missing'}")
        
        if not validated_config.get('warnings'):
            print("✅ All API keys configured successfully!")
            return True
        else:
            print("⚠️  Some warnings:")
            for warning in validated_config['warnings']:
                print(f"    - {warning}")
            return False
            
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False

def main():
    """Main setup function"""
    print("🚀 Threat Intelligence API Key Setup\n")
    
    # Set up API keys for current session
    setup_api_keys()
    
    # Create .env file for persistence
    create_env_file()
    
    # Test configuration
    if test_api_keys():
        print("\n🎉 API Key Setup Complete!")
        print("\n📋 Next Steps:")
        print("1. ✅ API keys are configured and ready")
        print("2. 🧪 Run: python test_threat_intelligence_with_apis.py")
        print("3. 🚀 Start backend: python backend/app.py")
        print("4. 📊 Monitor API usage in provider dashboards")
        
        print("\n⚠️  Important Notes:")
        print("   - AbuseIPDB: 1000 requests/day limit")
        print("   - VirusTotal: 4 requests/minute limit")
        print("   - System will cache results to minimize API calls")
        print("   - Private IPs are filtered (no API calls)")
        
    else:
        print("\n❌ Setup incomplete - check errors above")
    
    return 0

if __name__ == '__main__':
    exit(main())