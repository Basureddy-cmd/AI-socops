"""
WebSocket Service for Real-Time Updates
Provides real-time alert and incident updates to connected clients
"""
import json
import asyncio
import logging
from typing import Dict, Set, Any
from datetime import datetime
import threading
from flask_socketio import SocketIO, emit, join_room, leave_room, disconnect
from flask import request
from services.unified_alert_service import unified_alert_service

logger = logging.getLogger(__name__)

class WebSocketService:
    """Real-time WebSocket service for SOC platform"""
    
    def __init__(self, app=None):
        self.socketio = None
        self.connected_clients: Dict[str, Dict] = {}
        self.alert_cache: Dict[str, Any] = {}
        self.incident_cache: Dict[str, Any] = {}
        self.broadcast_thread = None
        self.running = False
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize WebSocket service with Flask app"""
        self.socketio = SocketIO(
            app,
            cors_allowed_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://192.168.3.48:3000", "http://192.168.3.179:3000"],
            async_mode='threading',
            allow_upgrades=True,  # Enable WebSocket upgrades
            ping_timeout=60,
            ping_interval=25
        )
        
        # Register event handlers
        self.socketio.on_event('connect', self.handle_connect)
        self.socketio.on_event('disconnect', self.handle_disconnect)
        self.socketio.on_event('subscribe_alerts', self.handle_subscribe_alerts)
        self.socketio.on_event('subscribe_incidents', self.handle_subscribe_incidents)
        self.socketio.on_event('unsubscribe', self.handle_unsubscribe)
        
        logger.info("WebSocket service initialized")
    
    def handle_connect(self):
        """Handle new client connection"""
        client_id = request.sid
        client_info = {
            'id': client_id,
            'connected_at': datetime.utcnow().isoformat(),
            'subscriptions': set(),
            'user_agent': request.headers.get('User-Agent', 'Unknown')
        }
        
        self.connected_clients[client_id] = client_info
        logger.info(f"Client connected: {client_id}")
        
        # Send initial connection confirmation
        emit('connected', {
            'client_id': client_id,
            'server_time': datetime.utcnow().isoformat(),
            'message': 'Connected to SOC WebSocket'
        })
    
    def handle_disconnect(self):
        """Handle client disconnection"""
        client_id = request.sid
        
        if client_id in self.connected_clients:
            del self.connected_clients[client_id]
            logger.info(f"Client disconnected: {client_id}")
    
    def handle_subscribe_alerts(self, data):
        """Handle subscription to alert updates"""
        client_id = request.sid
        filters = data.get('filters', {})
        
        # Join room for alert updates
        join_room('alerts')
        
        # Update client subscriptions
        if client_id in self.connected_clients:
            self.connected_clients[client_id]['subscriptions'].add('alerts')
            self.connected_clients[client_id]['alert_filters'] = filters
        
        logger.info(f"Client {client_id} subscribed to alerts with filters: {filters}")
        
        # Send current alert stats
        emit('alert_stats', self.get_alert_stats(), room=request.sid)
    
    def handle_subscribe_incidents(self, data):
        """Handle subscription to incident updates"""
        client_id = request.sid
        
        # Join room for incident updates
        join_room('incidents')
        
        # Update client subscriptions
        if client_id in self.connected_clients:
            self.connected_clients[client_id]['subscriptions'].add('incidents')
        
        logger.info(f"Client {client_id} subscribed to incidents")
        
        # Send current incident stats
        emit('incident_stats', self.get_incident_stats(), room=request.sid)
    
    def handle_unsubscribe(self, data):
        """Handle unsubscription from updates"""
        client_id = request.sid
        subscription_type = data.get('type')
        
        if subscription_type == 'alerts':
            leave_room('alerts')
            if client_id in self.connected_clients:
                self.connected_clients[client_id]['subscriptions'].discard('alerts')
        elif subscription_type == 'incidents':
            leave_room('incidents')
            if client_id in self.connected_clients:
                self.connected_clients[client_id]['subscriptions'].discard('incidents')
        
        logger.info(f"Client {client_id} unsubscribed from {subscription_type}")
    
    def get_alert_stats(self) -> Dict[str, Any]:
        """Get current alert statistics"""
        try:
            # Get current alert metrics using the unified API
            from services.unified_alert_service import unified_alert_service
            
            # Create a simple stats object since get_triage_metrics doesn't exist
            alerts_result = unified_alert_service.get_alerts_for_triage(
                page=1,
                page_size=50,
                hours=24,
                filters={},
                include_suppressed=False,
                group=False,
                noise=True,
                aggressive=True
            )
            
            if alerts_result and alerts_result.get('success'):
                data = alerts_result
                return {
                    'timestamp': datetime.utcnow().isoformat(),
                    'stats': {
                        'total_alerts': data.get('pagination', {}).get('total_count', 0),
                        'new_count': data.get('summary', {}).get('new_count', 0),
                        'critical_count': data.get('summary', {}).get('critical_count', 0),
                        'assigned_count': data.get('summary', {}).get('assigned_count', 0),
                        'auto_contained_count': data.get('summary', {}).get('auto_contained_count', 0),
                        'noise_suppressed_count': data.get('summary', {}).get('noise_suppressed_count', 0),
                        'noise_reduction_pct': data.get('summary', {}).get('noise_reduction_pct', 0)
                    },
                    'type': 'alert_stats'
                }
            else:
                return {
                    'timestamp': datetime.utcnow().isoformat(),
                    'stats': {
                        'total_alerts': 0,
                        'new_count': 0,
                        'critical_count': 0,
                        'assigned_count': 0,
                        'auto_contained_count': 0,
                        'noise_suppressed_count': 0,
                        'noise_reduction_pct': 0
                    },
                    'type': 'alert_stats'
                }
                
        except Exception as e:
            logger.error(f"Error getting alert stats: {e}")
            return {
                'timestamp': datetime.utcnow().isoformat(),
                'error': str(e),
                'type': 'alert_stats'
            }
    
    def get_incident_stats(self) -> Dict[str, Any]:
        """Get current incident statistics"""
        try:
            # Placeholder for incident stats - would integrate with incident service
            return {
                'timestamp': datetime.utcnow().isoformat(),
                'stats': {
                    'total_incidents': 0,
                    'active_incidents': 0,
                    'critical_incidents': 0,
                    'resolved_today': 0
                },
                'type': 'incident_stats'
            }
        except Exception as e:
            logger.error(f"Error getting incident stats: {e}")
            return {
                'timestamp': datetime.utcnow().isoformat(),
                'error': str(e),
                'type': 'incident_stats'
            }
    
    def broadcast_alert_update(self, alert_data: Dict[str, Any], update_type: str = 'new'):
        """Broadcast alert update to subscribed clients"""
        try:
            message = {
                'type': 'alert_update',
                'update_type': update_type,
                'timestamp': datetime.utcnow().isoformat(),
                'data': alert_data
            }
            
            self.socketio.emit('alert_update', message, room='alerts')
            logger.debug(f"Broadcasted {update_type} alert update to {len(self.get_subscribed_clients('alerts'))} clients")
            
        except Exception as e:
            logger.error(f"Error broadcasting alert update: {e}")
    
    def broadcast_incident_update(self, incident_data: Dict[str, Any], update_type: str = 'new'):
        """Broadcast incident update to subscribed clients"""
        try:
            message = {
                'type': 'incident_update',
                'update_type': update_type,
                'timestamp': datetime.utcnow().isoformat(),
                'data': incident_data
            }
            
            self.socketio.emit('incident_update', message, room='incidents')
            logger.debug(f"Broadcasted {update_type} incident update to {len(self.get_subscribed_clients('incidents'))} clients")
            
        except Exception as e:
            logger.error(f"Error broadcasting incident update: {e}")
    
    def broadcast_system_status(self, status: Dict[str, Any]):
        """Broadcast system status update"""
        try:
            message = {
                'type': 'system_status',
                'timestamp': datetime.utcnow().isoformat(),
                'data': status
            }
            
            self.socketio.emit('system_status', message)
            logger.debug("Broadcasted system status update")
            
        except Exception as e:
            logger.error(f"Error broadcasting system status: {e}")
    
    def get_subscribed_clients(self, subscription_type: str) -> Set[str]:
        """Get count of clients subscribed to a specific type"""
        count = 0
        for client_info in self.connected_clients.values():
            if subscription_type in client_info.get('subscriptions', set()):
                count += 1
        return count
    
    def get_connection_stats(self) -> Dict[str, Any]:
        """Get WebSocket connection statistics"""
        return {
            'total_connections': len(self.connected_clients),
            'alert_subscribers': self.get_subscribed_clients('alerts'),
            'incident_subscribers': self.get_subscribed_clients('incidents'),
            'timestamp': datetime.utcnow().isoformat()
        }
    
    def start_broadcast_thread(self):
        """Start background thread for periodic broadcasts"""
        if not self.running:
            self.running = True
            self.broadcast_thread = threading.Thread(target=self._broadcast_loop, daemon=True)
            self.broadcast_thread.start()
            logger.info("WebSocket broadcast thread started")
    
    def _broadcast_loop(self):
        """Background loop for periodic broadcasts"""
        while self.running:
            try:
                # Broadcast alert stats every 30 seconds
                alert_subscribers = self.get_subscribed_clients('alerts')
                if alert_subscribers > 0:
                    try:
                        alert_stats = self.get_alert_stats()
                        self.socketio.emit('alert_stats', alert_stats, room='alerts')
                        logger.debug(f"Broadcasted alert stats to {alert_subscribers} clients")
                    except Exception as e:
                        logger.error(f"Error broadcasting alert stats: {e}")
                
                # Broadcast incident stats every 30 seconds
                incident_subscribers = self.get_subscribed_clients('incidents')
                if incident_subscribers > 0:
                    try:
                        incident_stats = self.get_incident_stats()
                        self.socketio.emit('incident_stats', incident_stats, room='incidents')
                        logger.debug(f"Broadcasted incident stats to {incident_subscribers} clients")
                    except Exception as e:
                        logger.error(f"Error broadcasting incident stats: {e}")
                
                # Sleep for 30 seconds
                threading.Event().wait(30)
                
            except Exception as e:
                logger.error(f"Error in broadcast loop: {e}")
                threading.Event().wait(5)
    
    def stop_broadcast_thread(self):
        """Stop background broadcast thread"""
        self.running = False
        if self.broadcast_thread:
            self.broadcast_thread.join(timeout=5)
        logger.info("WebSocket broadcast thread stopped")

# Global WebSocket service instance
websocket_service = WebSocketService()
