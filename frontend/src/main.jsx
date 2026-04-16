import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import './index.css'

// Global error handling for browser extension async errors
window.addEventListener('error', (event) => {
  if (event.message && event.message.includes('listener indicated an asynchronous response')) {
    event.preventDefault();
    event.stopPropagation();
    console.warn('Suppressed browser extension async error:', event.message);
    return false;
  }
});

window.addEventListener('unhandledrejection', (event) => {
  if (event.reason && event.reason.message && 
      event.reason.message.includes('listener indicated an asynchronous response')) {
    event.preventDefault();
    event.stopPropagation();
    console.warn('Suppressed browser extension async rejection:', event.reason.message);
    return false;
  }
});

// Handle Chrome extension runtime errors
if (typeof chrome !== 'undefined' && chrome.runtime) {
  try {
    chrome.runtime.onMessage.addListener(() => false);
    if (chrome.runtime.onMessageExternal) {
      chrome.runtime.onMessageExternal.addListener(() => false);
    }
  } catch (error) {
    console.warn('Chrome runtime setup failed:', error);
  }
}

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
