"""
Threat Intelligence Configuration
Configuration settings for TI service integration
"""
import os
from typing import Dict, Any

def get_threat_intelligence_config() -> Dict[str, Any]:
    """
    Get threat intelligence configuration from environment variables
    
    Environment variables:
    - VIRUSTOTAL_API_KEY: VirusTotal API key (free tier: 4 requests/minute)
    - ABUSEIPDB_API_KEY: AbuseIPDB API key (free tier: 1000 requests/day)
    - OTX_API_KEY: AlienVault OTX API key (free with registration)
    - REDIS_HOST: Redis host for caching (default: localhost)
    - REDIS_PORT: Redis port (default: 6379)
    - REDIS_DB: Redis database number (default: 0)
    """
    
    config = {
        # API Keys (set these in environment variables)
        'virustotal_api_key': os.getenv('VIRUSTOTAL_API_KEY'),
        'abuseipdb_api_key': os.getenv('ABUSEIPDB_API_KEY'),
        'otx_api_key': os.getenv('OTX_API_KEY'),
        
        # Redis configuration for caching
        'redis_host': os.getenv('REDIS_HOST', 'localhost'),
        'redis_port': int(os.getenv('REDIS_PORT', 6379)),
        'redis_db': int(os.getenv('REDIS_DB', 0)),
        
        # Rate limiting settings
        'rate_limits': {
            'virustotal': {
                'max_calls': 4,
                'period_seconds': 60
            },
            'abuseipdb': {
                'max_calls': 1000,
                'period_seconds': 86400  # 24 hours
            },
            'otx': {
                'max_calls': 100,
                'period_seconds': 60
            }
        },
        
        # Cache TTL settings (in hours)
        'cache_ttl': {
            'malicious': 24,      # Cache malicious indicators for 24 hours
            'suspicious': 12,     # Cache suspicious indicators for 12 hours
            'clean': 6,           # Cache clean indicators for 6 hours
            'error': 1            # Cache errors for 1 hour
        },
        
        # Priority-based enrichment settings
        'enrichment_priorities': {
            'critical': {
                'use_all_sources': True,
                'bypass_rate_limits': False,  # Still respect rate limits
                'cache_only': False
            },
            'high': {
                'use_all_sources': True,
                'bypass_rate_limits': False,
                'cache_only': False
            },
            'medium': {
                'use_all_sources': False,  # Use primary sources only
                'bypass_rate_limits': False,
                'cache_only': False
            },
            'low': {
                'use_all_sources': False,
                'bypass_rate_limits': False,
                'cache_only': True  # Cache only, no API calls
            }
        },
        
        # Geographic risk scoring
        'geo_risk': {
            'high_risk_countries': ['CN', 'RU', 'KP', 'IR', 'SY'],
            'medium_risk_countries': ['PK', 'BD', 'VN', 'IN', 'BR'],
            'high_risk_score': 80,
            'medium_risk_score': 60,
            'low_risk_score': 30
        },
        
        # Indicator filtering
        'indicator_filters': {
            'skip_private_ips': True,
            'skip_internal_domains': True,
            'internal_domain_suffixes': ['.local', '.internal', '.corp', '.lan'],
            'min_domain_length': 4,
            'max_indicators_per_alert': 10
        }
    }
    
    return config

def validate_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate and return configuration with warnings for missing API keys
    """
    warnings = []
    
    # Check API keys
    if not config.get('virustotal_api_key'):
        warnings.append("VirusTotal API key not configured - IP/domain/hash reputation unavailable")
    
    if not config.get('abuseipdb_api_key'):
        warnings.append("AbuseIPDB API key not configured - IP abuse data unavailable")
    
    if not config.get('otx_api_key'):
        warnings.append("AlienVault OTX API key not configured - threat context unavailable")
    
    # Add warnings to config
    config['warnings'] = warnings
    
    return config

# Example environment variable setup (for documentation)
EXAMPLE_ENV_VARS = """
# Threat Intelligence API Keys
export VIRUSTOTAL_API_KEY="your_virustotal_api_key_here"
export ABUSEIPDB_API_KEY="your_abuseipdb_api_key_here"
export OTX_API_KEY="your_otx_api_key_here"

# Redis Configuration (optional - defaults to localhost)
export REDIS_HOST="localhost"
export REDIS_PORT="6379"
export REDIS_DB="0"

# How to get API keys:
# 1. VirusTotal: Register at https://www.virustotal.com/gui/join-us
#    Free tier: 4 requests/minute, 500 requests/day
# 2. AbuseIPDB: Register at https://www.abuseipdb.com/register
#    Free tier: 1000 requests/day
# 3. AlienVault OTX: Register at https://otx.alienvault.com/
#    Free with registration, higher rate limits
"""

# Export a ready-to-use validated config for service imports.
THREAT_INTEL_CONFIG = validate_config(get_threat_intelligence_config())