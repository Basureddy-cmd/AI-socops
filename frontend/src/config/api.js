// API Configuration
const stripTrailingSlash = (value) => String(value || '').replace(/\/+$/, '');

const defaultOrigin =
  typeof window !== 'undefined' && window.location?.origin
    ? window.location.origin
    : 'http://localhost:5000';

const API_BASE_URL = stripTrailingSlash(
  import.meta.env.VITE_API_BASE_URL || defaultOrigin
);

const WS_BASE_URL = stripTrailingSlash(
  import.meta.env.VITE_WS_BASE_URL || API_BASE_URL
);

export { API_BASE_URL, WS_BASE_URL };
