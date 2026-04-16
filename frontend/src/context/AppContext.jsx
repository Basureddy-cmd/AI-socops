import React, { createContext, useContext, useReducer, useCallback } from 'react';

// Initial state
const initialState = {
  // User session
  user: null,
  
  // Global loading states
  loading: {
    alerts: false,
    incidents: false,
    ai: false,
  },
  
  // Global error states
  errors: {
    alerts: null,
    incidents: null,
    ai: null,
  },
  
  // Connection status
  connectionStatus: 'connected', // 'connected', 'connecting', 'error'
  
  // Global filters
  globalFilters: {
    timeRange: '24h',
    severity: '',
    status: '',
  },
  
  // Notifications
  notifications: [],
};

// Action types
const ActionTypes = {
  SET_USER: 'SET_USER',
  SET_LOADING: 'SET_LOADING',
  SET_ERROR: 'SET_ERROR',
  SET_CONNECTION_STATUS: 'SET_CONNECTION_STATUS',
  SET_GLOBAL_FILTERS: 'SET_GLOBAL_FILTERS',
  ADD_NOTIFICATION: 'ADD_NOTIFICATION',
  CLEAR_NOTIFICATIONS: 'CLEAR_NOTIFICATIONS',
};

// Reducer
const appReducer = (state, action) => {
  switch (action.type) {
    case ActionTypes.SET_USER:
      return { ...state, user: action.payload };
      
    case ActionTypes.SET_LOADING:
      return {
        ...state,
        loading: { ...state.loading, [action.payload.key]: action.payload.value }
      };
      
    case ActionTypes.SET_ERROR:
      return {
        ...state,
        errors: { ...state.errors, [action.payload.key]: action.payload.value }
      };
      
    case ActionTypes.SET_CONNECTION_STATUS:
      return { ...state, connectionStatus: action.payload };
      
    case ActionTypes.SET_GLOBAL_FILTERS:
      return { ...state, globalFilters: { ...state.globalFilters, ...action.payload } };
      
    case ActionTypes.ADD_NOTIFICATION:
      return {
        ...state,
        notifications: [...state.notifications, {
          id: Date.now(),
          ...action.payload,
          timestamp: new Date().toISOString(),
        }]
      };
      
    case ActionTypes.CLEAR_NOTIFICATIONS:
      return { ...state, notifications: [] };
      
    default:
      return state;
  }
};

// Create context
const AppContext = createContext();

// Provider component
export const AppProvider = ({ children }) => {
  const [state, dispatch] = useReducer(appReducer, initialState);

  // Action creators
  const actions = {
    setUser: useCallback((user) => dispatch({ type: ActionTypes.SET_USER, payload: user }), []),
    
    setLoading: useCallback((key, value) => 
      dispatch({ type: ActionTypes.SET_LOADING, payload: { key, value } }), []),
    
    setError: useCallback((key, value) => 
      dispatch({ type: ActionTypes.SET_ERROR, payload: { key, value } }), []),
    
    setConnectionStatus: useCallback((status) => 
      dispatch({ type: ActionTypes.SET_CONNECTION_STATUS, payload: status }), []),
    
    setGlobalFilters: useCallback((filters) => 
      dispatch({ type: ActionTypes.SET_GLOBAL_FILTERS, payload: filters }), []),
    
    addNotification: useCallback((notification) => 
      dispatch({ type: ActionTypes.ADD_NOTIFICATION, payload: notification }), []),
    
    clearNotifications: useCallback(() => 
      dispatch({ type: ActionTypes.CLEAR_NOTIFICATIONS }), []),
  };

  const value = {
    ...state,
    ...actions,
  };

  return (
    <AppContext.Provider value={value}>
      {children}
    </AppContext.Provider>
  );
};

// Hook to use context
export const useApp = () => {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within an AppProvider');
  }
  return context;
};

export default AppContext;
