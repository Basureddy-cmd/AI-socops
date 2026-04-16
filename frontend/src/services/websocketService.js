/**
 * Singleton WebSocket Service
 * Prevents reconnection storms by maintaining a single socket instance
 */
import { io } from 'socket.io-client';
import { WS_BASE_URL } from '../config/api';

class WebSocketService {
  constructor() {
    this.socket = null;
    this.isConnected = false;
    this.connectionStatus = 'disconnected';
    this.listeners = new Map();
    this.connectPromise = null;
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
    this.reconnectDelay = 2000;
    this.reconnectTimeout = null;
    
    // WebSocket configuration
    this.config = {
      transports: ['websocket', 'polling'], // Allow WebSocket upgrades with polling fallback
      timeout: 10000,
      reconnection: false, // We'll handle reconnection manually
      forceNew: false
    };
  }

  /**
   * Initialize the WebSocket connection
   */
  init() {
    if (this.socket && this.socket.connected) {
      return Promise.resolve();
    }
    if (this.connectPromise) {
      return this.connectPromise;
    }
    if (this.connectionStatus === 'connecting' && this.socket) {
      return Promise.resolve();
    }

    this.connectPromise = new Promise((resolve, reject) => {
      try {
        console.log('Initializing WebSocket connection...');
        this.connectionStatus = 'connecting';
        this.notifyListeners('status', { status: 'connecting' });

        if (this.socket) {
          try {
            this.socket.removeAllListeners();
            this.socket.disconnect();
          } catch (error) {
            console.warn('Socket cleanup before reconnect failed:', error);
          }
          this.socket = null;
        }

        this.socket = io(WS_BASE_URL, this.config);

        // Connection established
        this.socket.on('connect', () => {
          console.log('WebSocket connected');
          this.isConnected = true;
          this.connectionStatus = 'connected';
          this.reconnectAttempts = 0;
          
          // Auto-subscribe to alerts
          this.socket.emit('subscribe_alerts', { filters: {} });
          
          this.notifyListeners('status', { status: 'connected' });
          this.notifyListeners('connected', { socket: this.socket });
          this.connectPromise = null;
          resolve();
        });

        // Connection lost
        this.socket.on('disconnect', (reason) => {
          console.log('WebSocket disconnected:', reason);
          this.isConnected = false;
          this.connectionStatus = 'disconnected';
          
          this.notifyListeners('status', { status: 'disconnected' });
          this.notifyListeners('disconnected', { reason });
          this.connectPromise = null;
          
          // Only attempt reconnection if it wasn't intentional
          if (reason !== 'io client disconnect') {
            this.scheduleReconnect();
          }
        });

        // Connection error
        this.socket.on('connect_error', (error) => {
          console.error('WebSocket connection error:', error);
          this.connectionStatus = 'error';
          
          this.notifyListeners('status', { status: 'error', error });
          this.notifyListeners('error', { error });
          this.connectPromise = null;
          
          this.scheduleReconnect();
          reject(error);
        });

        // Server confirmation
        this.socket.on('connected', (data) => {
          console.log('WebSocket connection confirmed:', data);
          this.notifyListeners('confirmed', data);
        });

        // Alert updates
        this.socket.on('alert_update', (data) => {
          this.notifyListeners('alert_update', data);
        });

        // Backward-compatible event name used by webhook ingress.
        this.socket.on('new_alert', (data) => {
          this.notifyListeners('alert_update', data);
        });

        // Incident updates
        this.socket.on('incident_update', (data) => {
          this.notifyListeners('incident_update', data);
        });

        // Alert statistics
        this.socket.on('alert_stats', (data) => {
          this.notifyListeners('alert_stats', data);
        });

        // Incident statistics
        this.socket.on('incident_stats', (data) => {
          this.notifyListeners('incident_stats', data);
        });

        // System status
        this.socket.on('system_status', (data) => {
          this.notifyListeners('system_status', data);
        });

      } catch (error) {
        console.error('Failed to initialize WebSocket:', error);
        this.connectionStatus = 'error';
        this.connectPromise = null;
        reject(error);
      }
    });

    return this.connectPromise;
  }

  /**
   * Schedule reconnection attempt
   */
  scheduleReconnect() {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      console.log('Max reconnection attempts reached');
      this.connectionStatus = 'error';
      this.notifyListeners('status', { status: 'error', message: 'Max reconnection attempts reached' });
      return;
    }

    this.reconnectAttempts++;
    const delay = Math.min(this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1), 10000);
    
    console.log(`Scheduling reconnection attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts} in ${delay}ms`);
    
    this.reconnectTimeout = setTimeout(() => {
      this.init().catch(() => {
        // Reconnection failed, will be handled by the disconnect event
      });
    }, delay);
  }

  /**
   * Disconnect the WebSocket
   */
  disconnect() {
    // Clear any pending reconnection
    if (this.reconnectTimeout) {
      clearTimeout(this.reconnectTimeout);
      this.reconnectTimeout = null;
    }

    // Reset state
    this.reconnectAttempts = 0;
    this.isConnected = false;
    this.connectionStatus = 'disconnected';

    // Disconnect socket
    if (this.socket) {
      this.socket.disconnect();
      this.socket = null;
    }
    this.connectPromise = null;

    this.notifyListeners('status', { status: 'disconnected' });
  }

  /**
   * Add event listener
   */
  addListener(event, callback) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, new Set());
    }
    this.listeners.get(event).add(callback);
  }

  /**
   * Remove event listener
   */
  removeListener(event, callback) {
    if (this.listeners.has(event)) {
      this.listeners.get(event).delete(callback);
    }
  }

  /**
   * Notify all listeners of an event
   */
  notifyListeners(event, data) {
    if (this.listeners.has(event)) {
      this.listeners.get(event).forEach(callback => {
        try {
          const result = callback(data);
          // Handle async callbacks that return promises
          if (result && typeof result.catch === 'function') {
            result.catch(error => {
              console.error(`Async error in WebSocket listener for ${event}:`, error);
            });
          }
        } catch (error) {
          console.error(`Error in WebSocket listener for ${event}:`, error);
        }
      });
    }
  }

  /**
   * Subscribe to updates
   */
  subscribe(type, filters = {}) {
    if (this.socket && this.socket.connected) {
      if (type === 'alerts') {
        this.socket.emit('subscribe_alerts', { filters });
      } else if (type === 'incidents') {
        this.socket.emit('subscribe_incidents', {});
      }
    }
  }

  /**
   * Unsubscribe from updates
   */
  unsubscribe(type) {
    if (this.socket && this.socket.connected) {
      this.socket.emit('unsubscribe', { type });
    }
  }

  /**
   * Send custom event
   */
  send(event, data) {
    if (this.socket && this.socket.connected) {
      this.socket.emit(event, data);
      return true;
    }
    return false;
  }

  /**
   * Get connection status
   */
  getStatus() {
    return {
      isConnected: this.isConnected,
      status: this.connectionStatus,
      reconnectAttempts: this.reconnectAttempts
    };
  }
}

// Export singleton instance
export const websocketService = new WebSocketService();
export default websocketService;
