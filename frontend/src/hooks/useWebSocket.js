/**
 * WebSocket Hook for Real-Time Updates
 * Uses singleton service to prevent reconnection storms
 */
import { useState, useEffect, useCallback, useRef } from 'react';
import websocketService from '../services/websocketService';

export const useWebSocket = (options = {}) => {
  const {
    autoConnect = true,
    subscriptions = [],
    onConnect = null,
    onDisconnect = null,
    onAlertUpdate = null,
    onIncidentUpdate = null,
    onSystemStatus = null,
    onError = null
  } = options;

  const [isConnected, setIsConnected] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState('disconnected');
  const [lastMessage, setLastMessage] = useState(null);
  const [alertStats, setAlertStats] = useState(null);
  const [incidentStats, setIncidentStats] = useState(null);
  const [systemStatus, setSystemStatus] = useState(null);
  
  const listenersRef = useRef(new Map());
  const mountedRef = useRef(true);

  // Cleanup listeners on unmount
  useEffect(() => {
    mountedRef.current = true;
    
    return () => {
      mountedRef.current = false;
      
      // Remove all listeners
      listenersRef.current.forEach((callback, event) => {
        websocketService.removeListener(event, callback);
      });
      listenersRef.current.clear();
    };
  }, []);

  // Update connection status from service
  const handleStatusChange = useCallback((data) => {
    if (!mountedRef.current) return;
    
    setIsConnected(data.status === 'connected');
    setConnectionStatus(data.status);
    
    if (data.status === 'connected' && onConnect) {
      onConnect();
    } else if (data.status === 'disconnected' && onDisconnect && data.reason) {
      onDisconnect(data.reason);
    } else if (data.status === 'error' && onError) {
      onError(data.error || new Error('Connection error'));
    }
  }, [onConnect, onDisconnect, onError]);

  // Handle alert updates
  const handleAlertUpdate = useCallback((data) => {
    if (!mountedRef.current) return;
    setLastMessage(data);
    if (onAlertUpdate) {
      onAlertUpdate(data);
    }
  }, [onAlertUpdate]);

  // Handle incident updates
  const handleIncidentUpdate = useCallback((data) => {
    if (!mountedRef.current) return;
    setLastMessage(data);
    if (onIncidentUpdate) {
      onIncidentUpdate(data);
    }
  }, [onIncidentUpdate]);

  // Handle system status
  const handleSystemStatus = useCallback((data) => {
    if (!mountedRef.current) return;
    setSystemStatus(data);
    if (onSystemStatus) {
      onSystemStatus(data);
    }
  }, [onSystemStatus]);

  // Handle alert stats
  const handleAlertStats = useCallback((data) => {
    if (!mountedRef.current) return;
    setAlertStats(data);
  }, []);

  // Handle incident stats
  const handleIncidentStats = useCallback((data) => {
    if (!mountedRef.current) return;
    setIncidentStats(data);
  }, []);

  // Setup listeners
  useEffect(() => {
    // Register listeners
    const listeners = {
      status: handleStatusChange,
      alert_update: handleAlertUpdate,
      incident_update: handleIncidentUpdate,
      system_status: handleSystemStatus,
      alert_stats: handleAlertStats,
      incident_stats: handleIncidentStats
    };

    Object.entries(listeners).forEach(([event, callback]) => {
      websocketService.addListener(event, callback);
      listenersRef.current.set(event, callback);
    });

    return () => {
      // Cleanup listeners
      Object.entries(listeners).forEach(([event, callback]) => {
        websocketService.removeListener(event, callback);
      });
    };
  }, [handleStatusChange, handleAlertUpdate, handleIncidentUpdate, handleSystemStatus, handleAlertStats, handleIncidentStats]);

  // Initialize connection
  useEffect(() => {
    if (autoConnect) {
      websocketService.init().catch((error) => {
        console.error('Failed to initialize WebSocket:', error);
      });
    }
  }, [autoConnect]);

  // Handle subscriptions
  useEffect(() => {
    if (isConnected && subscriptions.length > 0) {
      subscriptions.forEach(type => {
        websocketService.subscribe(type);
      });
    }
  }, [isConnected, subscriptions]);

  // Manual connection control
  const connect = useCallback(() => {
    return websocketService.init();
  }, []);

  const disconnect = useCallback(() => {
    websocketService.disconnect();
  }, []);

  const subscribe = useCallback((type, filters = {}) => {
    websocketService.subscribe(type, filters);
  }, []);

  const unsubscribe = useCallback((type) => {
    websocketService.unsubscribe(type);
  }, []);

  const sendEvent = useCallback((event, data) => {
    return websocketService.send(event, data);
  }, []);

  return {
    // Connection state
    isConnected,
    connectionStatus,
    
    // Data
    lastMessage,
    alertStats,
    incidentStats,
    systemStatus,
    
    // Methods
    connect,
    disconnect,
    subscribe,
    unsubscribe,
    sendEvent,
    
    // Service reference
    service: websocketService
  };
};

export default useWebSocket;
