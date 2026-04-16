#!/usr/bin/env python3
"""
Backend startup script with explicit environment variables
"""
import os
import sys
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Explicitly set critical environment variables
os.environ['WAZUH_INDEXER_URL'] = 'https://103.139.59.211:9200'
os.environ['WAZUH_INDEXER_USER'] = 'admin'
os.environ['WAZUH_INDEXER_PASSWORD'] = '..S2x9WxBEToMOvZUXoaeVDkh8bH8hcV'

print(f"Starting backend with WAZUH_INDEXER_URL: {os.environ['WAZUH_INDEXER_URL']}")

# Import and run the main app
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))
from app import create_app
app = create_app()

if __name__ == '__main__':
    import logging
    logging.basicConfig(level=logging.INFO)
    
    # Start WebSocket broadcast thread
    from services.websocket_service import websocket_service
    websocket_service.init_app(app)
    websocket_service.start_broadcast_thread()
    
    # Run with socketio
    websocket_service.socketio.run(app, host='0.0.0.0', port=5000, debug=False)
