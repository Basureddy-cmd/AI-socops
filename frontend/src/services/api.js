import axios from 'axios'
import { API_BASE_URL } from '../config/api'

const api = axios.create({
  baseURL: `${API_BASE_URL}/api`,
  timeout: 120000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// Dashboard APIs
export const getDashboardOverview = (hours = 24) => 
  api.get(`/dashboard/overview?hours=${hours}`)

export const getThreatDetection = (hours = 24) => 
  api.get(`/dashboard/threat-detection?hours=${hours}`)

// Copilot API
export const askCopilot = (question) => 
  api.post('/copilot/ask', { question })

// Noise Analysis API
export const getNoiseAnalysis = (hours = 24) => 
  api.get(`/noise/analysis?hours=${hours}`)

// ML Suppression API
export const getMLSuppression = (currentHours = 24, historicalHours = 168) => 
  api.get(`/ml/suppression?current_hours=${currentHours}&historical_hours=${historicalHours}`)

// Forensic Scores API
export const getForensicScores = (hours = 24) => 
  api.get(`/forensic/scores?hours=${hours}`)

// MITRE ATT&CK API
export const getMitreAnalysis = (hours = 24) => 
  api.get(`/mitre/analysis?hours=${hours}`)

// Gap Analysis API
export const getGapAnalysis = (hours = 24, days = 60) => 
  api.get(`/gap/analysis?hours=${hours}&days=${days}`)

// Compliance API
export const getComplianceAnalysis = (hours = 24) => 
  api.get(`/compliance/analysis?hours=${hours}`)

// Assets API
export const getAssetInventory = () => 
  api.get('/assets/inventory')

export const getAssetDetails = (agentId) => 
  api.get(`/assets/${agentId}`)

// Security Posture API
export const getSecurityPosture = (hours = 24) => 
  api.get(`/security/posture?hours=${hours}`)

// Vulnerability APIs
export const getActiveVulnerabilities = (limit = 1000) => 
  api.get(`/vulnerabilities/active?limit=${limit}`)

export const getVulnerabilitySummary = () => 
  api.get('/vulnerabilities/summary')

export const getVulnerabilityStatistics = (days = 30) => 
  api.get(`/vulnerabilities/statistics?days=${days}`)

export const getTopCVEs = (limit = 10) => 
  api.get(`/vulnerabilities/top-cves?limit=${limit}`)

// Health Check
export const healthCheck = () => 
  api.get('/health')

// Unified Alert Service APIs
export const getTriageAlerts = (page = 1, pageSize = 50) => 
  api.get(`/unified/alerts/triage?page=${page}&page_size=${pageSize}`)

export const getUnifiedMetrics = (timeRange = '24h') => 
  api.get(`/analytics/triage-metrics?timeRange=${timeRange}`)

export const invalidateUnifiedCache = (pattern = null) => 
  api.post('/unified/cache/invalidate', { pattern })

export default api
