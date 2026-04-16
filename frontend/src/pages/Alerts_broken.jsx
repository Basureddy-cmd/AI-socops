import React, { useState, useEffect, useRef } from 'react';
import { API_BASE_URL } from '../config/api';
import { useLocation, useNavigate } from 'react-router-dom';
import { 
  AlertTriangle, 
  Search, 
  Eye, 
  User,
  RefreshCw,
  Clock,
  Shield,
  Wifi,
  WifiOff,
  Bookmark
} from 'lucide-react';
import Card from '../components/Card';
import Badge from '../components/Badge';
import LoadingSpinner from '../components/LoadingSpinner';
import TriageMetrics from '../components/TriageMetrics';
import ThreatMap from '../components/ThreatMap';
import AlertGroups from '../components/AlertGroups';
import SavedQueries from '../components/SavedQueries';
import { getCurrentAnalyst } from '../utils/currentAnalyst';
import { getCurrentUser } from '../utils/auth';
import { ConfirmModal, ToastStack } from '../components/InlineDialogs';
import { SeverityBadge, StatusBadge, WorkspaceHeader } from '../components/CaseUiPrimitives';
import useWebSocket from '../hooks/useWebSocket';

const Alerts = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [recentIncidents, setRecentIncidents] = useState([]);
  const [incidentsLoading, setIncidentsLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('alerts'); // 'alerts' or 'incidents'
  const [unreadCount, setUnreadCount] = useState(0);
  const [selectedAlerts, setSelectedAlerts] = useState([]);
  const [bulkAction, setBulkAction] = useState('');
  const [showBulkAssign, setShowBulkAssign] = useState(false);
  const [showAdvancedFilters, setShowAdvancedFilters] = useState(false);
  const [showSavedQueries, setShowSavedQueries] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState('connected'); // 'connected', 'connecting', 'error'
  const [alertStats, setAlertStats] = useState({
    new_count: 0,
    assigned_count: 0,
    critical_count: 0,
    total_count: 0,
    raw_total_count: 0,
    noise_suppressed_count: 0,
    noise_reduction_pct: 0,
  });
  const [filters, setFilters] = useState({
    status: '',
    severity: '',
    assigned_to: '',
    search: '',
    timeRange: '24h',
    dateFrom: '',
    dateTo: '',
    sourceIp: '',
    destIp: '',
    ruleId: '',
    mitreId: '',
    iocSearch: '',
    autoContained: '',
  });
  const [analysts, setAnalysts] = useState([]);
  const [pagination, setPagination] = useState({
    page: 1,
    page_size: 50,
    total_count: 0,
    total_pages: 1
  });
  const currentAnalyst = getCurrentAnalyst();
  const currentUser = getCurrentUser();
  const [toast, setToast] = useState(null);
  const [confirmState, setConfirmState] = useState({ open: false, message: '', onConfirm: null });
  const [promptState, setPromptState] = useState({ open: false, title: '', value: '', onSubmit: null, placeholder: '' });
  const [pendingUndo, setPendingUndo] = useState(null);
  const [selectedRowIndex, setSelectedRowIndex] = useState(0);
  const latestFetchSeq = useRef(0);
  const alertsAbortRef = useRef(null);
  const [noiseControls, setNoiseControls] = useState({
    group: true,
    hideNoise: true,
    aggressive: true,
    includeSuppressed: false,
  });

  // Fetch alerts from API with retry logic
  const fetchAlerts = async (retryCount = 0, showLoader = true) => {
    console.log('fetchAlerts called - page:', pagination.page, 'retryCount:', retryCount, 'showLoader:', showLoader);
    const requestSeq = ++latestFetchSeq.current;
    if (showLoader) setLoading(true);
    if (retryCount === 0) setConnectionStatus('connecting');
    
    try {
      // Cancel any in-flight request to avoid piling up pending fetches.
      if (alertsAbortRef.current) {
        try { alertsAbortRef.current.abort(); } catch {}
      }
      const controller = new AbortController();
      alertsAbortRef.current = controller;

      const params = new URLSearchParams({
        page: pagination.page,
        page_size: pagination.page_size,
        group: noiseControls.group ? '1' : '0',
        noise: noiseControls.hideNoise ? '1' : '0',
        aggressive: noiseControls.aggressive ? '1' : '0',
        include_suppressed: noiseControls.includeSuppressed ? '1' : '0',
        ...Object.fromEntries(Object.entries(filters).filter(([_, v]) => v))
      });

      const response = await fetch(`${API_BASE_URL}/api/unified/alerts/triage?${params}`, {
        signal: controller.signal,
      });
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      
      const data = await response.json();
      
      if (requestSeq !== latestFetchSeq.current) {
        return;
      }
      if (data.status === 'success') {
        const resultData = data.data;
        setAlerts(resultData.alerts || []);
        setPagination(resultData.pagination || {});
        if (resultData.summary) {
          const s = resultData.summary;
          const assignedIncidentsForCurrent = (recentIncidents || []).filter(
            (i) => isAssignedToCurrent(i?.assigned_to)
          ).length;
          setAlertStats({
            new_count: Number(s.new_count || 0),
            assigned_count: Math.max(Number(s.assigned_count || 0), assignedIncidentsForCurrent),
            critical_count: Number(s.critical_count || 0),
            total_count: Number(s.total_count || 0),
            raw_total_count: Number(s.raw_total_count || 0),
            noise_suppressed_count: Number(s.noise_suppressed_count || 0),
            noise_reduction_pct: Number(s.noise_reduction_pct || 0),
          });
          setUnreadCount(Number(s.new_count || 0));
        }
        setConnectionStatus('connected');
      } else {
        console.warn('API returned success=false:', data);
        // Keep previous data to avoid jarring UI reset during backend restarts.
        setConnectionStatus('error');
      }
      
    } catch (error) {
      if (error?.name === 'AbortError') {
        return;
      }
      console.error('Error fetching alerts:', error);
      
      // Retry logic for connection errors
      if (retryCount < 2 && (error.message.includes('Failed to fetch') || error.message.includes('ERR_CONNECTION_REFUSED'))) {
        console.log(`Retrying alerts fetch (attempt ${retryCount + 1}/3)...`);
        setConnectionStatus('connecting');
        setTimeout(() => fetchAlerts(retryCount + 1, showLoader), 2000);
        return;
      }
      
      // Keep last snapshot on errors; avoid clearing table during backend refresh.
      setConnectionStatus('error');
    } finally {
      console.log('fetchAlerts finally block - showLoader:', showLoader, 'setting loading to false');
      if (showLoader) setLoading(false);
    }
  };

  // Fetch unread alert count
  const fetchUnreadCount = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/analytics/triage-metrics?timeRange=${filters.timeRange || '24h'}`);
      const data = await response.json();
      
      if (response.ok && data?.success) {
        const metrics = data.data || {};
        setUnreadCount(Number(metrics.unprocessed_alerts || 0));
      }
    } catch (error) {
      console.error('Error fetching unread count:', error);
    }
  };

  // Fetch alert statistics (aggregated across all alerts, not just current page)
  const fetchAlertStats = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/analytics/triage-metrics?timeRange=${filters.timeRange || '24h'}`);
      const data = await response.json();
      
      if (response.ok && data?.success) {
        const metrics = data.data || {};
        const severityDist = metrics.severityDistribution || metrics.severity_distribution || {};
        const assignedFromVisible = (alerts || []).filter(a => String(a.status || '').toLowerCase() === 'assigned').length;
        const unprocessed = Number(metrics.unprocessed_alerts || 0);
        const total = Number(metrics.total_alerts || 0);
        const processed = Number(metrics.processed_alerts || 0);
        setAlertStats({
          new_count: unprocessed,
          // Prefer backend processed if available, otherwise derive from visible triage rows.
          assigned_count: processed > 0 ? processed : assignedFromVisible,
          critical_count: Number(severityDist.critical || 0),
          total_count: total
        });
        setUnreadCount(unprocessed);
      }
    } catch (error) {
      console.error('Error fetching alert stats:', error);
      // Fallback: calculate from current page
      setAlertStats({
        new_count: alerts.filter(a => a.status === 'new').length,
        assigned_count: alerts.filter(a => a.status === 'assigned').length,
        critical_count: alerts.filter(a => a.severity === 'Critical').length,
        total_count: pagination.total_count
      });
    }
  };

  // Fetch recent incidents with retry logic
  const fetchRecentIncidents = async (retryCount = 0) => {
    setIncidentsLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/active?limit=5`);
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      
      const data = await response.json();
      
      if (data.success) {
        setRecentIncidents(data.incidents || []);
      } else {
        console.warn('Incidents API returned success=false:', data);
        // Keep last known incidents snapshot on transient failures.
      }
    } catch (error) {
      console.error('Error fetching recent incidents:', error);
      
      // Retry logic for connection errors
      if (retryCount < 2 && (error.message.includes('Failed to fetch') || error.message.includes('ERR_CONNECTION_REFUSED'))) {
        console.log(`Retrying incidents fetch (attempt ${retryCount + 1}/3)...`);
        setTimeout(() => fetchRecentIncidents(retryCount + 1), 2000);
        return;
      }
      
      // Keep existing incidents snapshot on fetch errors.
    } finally {
      setIncidentsLoading(false);
    }
  };

  // Fetch real analysts from API
  const fetchAnalysts = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/analyst-workload/analysts`);
      const data = await response.json();
      
      if (data.success) {
        setAnalysts(data.analysts || []);
      } else {
        console.warn('Failed to fetch analysts:', data);
        setAnalysts([]);
      }
    } catch (error) {
      console.error('Error fetching analysts:', error);
      setAnalysts([]);
    }
  };

  const getAnalystLabel = (a) => {
    const name = a?.name || a?.id || 'Unknown';
    return `${name}`;
  };

  const fallbackAnalysts = [
    { id: 'analyst1', name: 'Nanda kumar', email: 'nanda.kumar@fidelistech.com', level: 'L1', workload_percent: 50 },
    { id: 'analyst2', name: 'Chetan Naik', email: 'chetan.n@fidelistech.com', level: 'L2', workload_percent: 80 },
    { id: 'analyst3', name: 'Basavara Halli', email: 'basavaraj.h@fidelistech.com', level: 'L3', workload_percent: 30 },
  ];

  const analystOptions = (analysts && analysts.length > 0) ? analysts : fallbackAnalysts;
  const currentAnalystMeta = analystOptions.find(
    (a) => String(a?.id || '').toLowerCase() === String(currentAnalyst || '').toLowerCase()
  ) || null;
  const currentIdentitySet = new Set(
    [
      currentAnalyst,
      currentUser?.id,
      currentUser?.name,
      currentUser?.email,
      currentAnalystMeta?.id,
      currentAnalystMeta?.name,
      currentAnalystMeta?.email,
    ]
      .map((v) => String(v || '').trim().toLowerCase())
      .filter(Boolean)
  );
  const isAssignedToCurrent = (value) => currentIdentitySet.has(String(value || '').trim().toLowerCase());
  const currentAnalystDisplay = currentAnalystMeta?.name || currentUser?.name || currentAnalyst;
  const resolveAnalystDisplay = (value) => {
    const v = String(value || '').trim();
    if (!v) return 'Unassigned';
    const match = analystOptions.find((a) => {
      const id = String(a?.id || '').toLowerCase();
      const name = String(a?.name || '').toLowerCase();
      const email = String(a?.email || '').toLowerCase();
      const x = v.toLowerCase();
      return x === id || x === name || x === email;
    });
    return match?.name || v;
  };
  const hiddenAdvancedFilterCount = ['sourceIp', 'destIp', 'ruleId', 'mitreId', 'iocSearch']
    .filter((k) => String(filters[k] || '').trim().length > 0).length;
  const assignedIncidentsForCurrent = (recentIncidents || []).filter(
    (i) => isAssignedToCurrent(i?.assigned_to)
  ).length;
  const assignedCardCount = Math.max(Number(alertStats.assigned_count || 0), assignedIncidentsForCurrent);
  const showAssignedVsTriageHint =
    alertStats.total_count === 0 && assignedCardCount > 0;

  useEffect(() => {
    fetchAlerts();
    fetchAnalysts(); // Fetch real analysts
    fetchRecentIncidents();
  }, [filters, pagination.page, noiseControls]);

  useEffect(() => {
    const params = new URLSearchParams(location.search || '');
    const keys = ['search', 'status', 'severity', 'assigned_to', 'timeRange', 'sourceIp', 'destIp', 'ruleId', 'mitreId', 'iocSearch', 'autoContained'];
    const incoming = {};
    let hasAny = false;
    for (const k of keys) {
      if (params.has(k)) {
        incoming[k] = params.get(k) || '';
        hasAny = true;
      }
    }
    if (!hasAny) return;
    setFilters((prev) => {
      const next = { ...prev, ...incoming };
      const changed = keys.some((k) => String(prev[k] || '') !== String(next[k] || ''));
      return changed ? next : prev;
    });
  }, [location.search]);

  useEffect(() => {
    setPagination((prev) => ({ ...prev, page: 1 }));
  }, [filters.status, filters.severity, filters.assigned_to, filters.search, filters.timeRange, filters.sourceIp, filters.destIp, filters.ruleId, filters.mitreId, filters.iocSearch, filters.autoContained]);

  // Backend-driven refresh (from Header button) without full page reload.
  useEffect(() => {
    const onBackendRefreshed = () => {
      fetchAlerts(0, false);
      fetchAnalysts();
      fetchRecentIncidents();
    };
    window.addEventListener('app:backend-refreshed', onBackendRefreshed);
    return () => window.removeEventListener('app:backend-refreshed', onBackendRefreshed);
  }, [filters, pagination.page]);

  useEffect(() => {
    setSelectedRowIndex(0);
  }, [alerts.length, activeTab]);

  const showToast = (message, type = 'success') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 3500);
  };

  const requestConfirm = (message, onConfirm) => {
    setConfirmState({ open: true, message, onConfirm });
  };

  const requestPrompt = (title, placeholder, onSubmit) => {
    setPromptState({ open: true, title, value: '', onSubmit, placeholder });
  };

  const scheduleUndoable = (label, actionFn) => {
    if (pendingUndo?.timer) clearTimeout(pendingUndo.timer);
    const timer = setTimeout(async () => {
      try {
        await actionFn();
      } finally {
        setPendingUndo(null);
      }
    }, 5000);
    setPendingUndo({ label, timer });
    showToast(`${label} queued. Undo within 5s`, 'info');
  };

  // Auto-refresh every 30 seconds
  useEffect(() => {
    const interval = setInterval(() => {
      fetchAlerts(0, false);
    }, 30000);
    return () => clearInterval(interval);
  }, [filters, pagination.page]);

  // WebSocket integration for real-time updates
  const {
    isConnected: wsConnected,
    connectionStatus: wsStatus,
    alertStats: wsAlertStats,
    onAlertUpdate: handleWsAlertUpdate,
    onSystemStatus: handleWsSystemStatus
  } = useWebSocket({
    autoConnect: true,
    subscriptions: ['alerts'],
    onConnect: () => {
      console.log('WebSocket connected for real-time alerts');
    },
    onDisconnect: () => {
      console.log('WebSocket disconnected');
    },
    onAlertUpdate: (data) => {
      // Handle real-time alert updates
      if (data.update_type === 'new') {
        // Refresh alerts if new ones arrive
        fetchAlerts(0, false);
      } else if (data.update_type === 'updated') {
        // Update specific alert in the list
        setAlerts(prev => prev.map(alert => 
          alert.alert_id === data.data.alert_id 
            ? { ...alert, ...data.data }
            : alert
        ));
      }
    },
    onSystemStatus: (data) => {
      // Handle system status updates
      console.log('System status update:', data);
    },
    onError: (error) => {
      console.error('WebSocket error:', error);
      setToast({ type: 'warning', message: 'Real-time updates unavailable' });
    }
  });

  // Apply saved query filters
  const applySavedQuery = (queryFilters) => {
    setFilters(prev => ({
      ...prev,
      ...queryFilters
    }));
    setShowSavedQueries(false);
    setToast({ type: 'success', message: 'Applied saved query filters' });
  };

  // Update connection status based on WebSocket
  useEffect(() => {
    if (wsConnected) {
      setConnectionStatus('connected');
    } else if (wsStatus === 'connecting') {
      setConnectionStatus('connecting');
    } else if (wsStatus === 'error') {
      setConnectionStatus('error');
    }
  }, [wsConnected, wsStatus]);

  // Keyboard row navigation for triage speed (TheHive-like analyst workflow)
  useEffect(() => {
    const onKey = (e) => {
      if (activeTab !== 'alerts') return;
      if (showBulkAssign || confirmState.open || promptState.open) return;
      const tag = (e.target?.tagName || '').toLowerCase();
      if (tag === 'input' || tag === 'textarea' || tag === 'select') return;
      if (!alerts.length) return;

      if (e.key === 'ArrowDown') {
        e.preventDefault();
        setSelectedRowIndex((idx) => Math.min(idx + 1, alerts.length - 1));
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        setSelectedRowIndex((idx) => Math.max(idx - 1, 0));
      } else if (e.key === 'Enter') {
        e.preventDefault();
        const a = alerts[selectedRowIndex];
        if (a?.alert_id) navigate(`/alerts/${a.alert_id}`);
      } else if (e.key === ' ') {
        e.preventDefault();
        const a = alerts[selectedRowIndex];
        if (a?.alert_id) toggleAlertSelection(a.alert_id);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [activeTab, alerts, selectedRowIndex, showBulkAssign, confirmState.open, promptState.open]);

  // Toggle alert selection
  const toggleAlertSelection = (alertId) => {
    setSelectedAlerts(prev => 
      prev.includes(alertId) 
        ? prev.filter(id => id !== alertId)
        : [...prev, alertId]
    );
  };

  // Select all alerts
  const selectAllAlerts = () => {
    if (selectedAlerts.length === alerts.length) {
      setSelectedAlerts([]);
    } else {
      setSelectedAlerts(alerts.map(alert => alert.alert_id));
    }
  };

  // Execute bulk action
  const executeBulkAction = async () => {
    if (!bulkAction || selectedAlerts.length === 0) return;

    try {
      switch (bulkAction) {
        case 'assign':
          setShowBulkAssign(true);
          break;
        case 'ignore':
          bulkMarkIgnored();
          break;
        case 'false-positive':
          bulkMarkFalsePositive();
          break;
        case 'incident':
          bulkCreateIncident();
          break;
      }
    } catch (error) {
      console.error('Bulk action error:', error);
    }
  };

  const bulkMarkFalsePositive = async () => {
    requestConfirm(`Mark ${selectedAlerts.length} alerts as false positive?`, async () => {
      setLoading(true);

      const selectedCount = selectedAlerts.length;
      let successCount = 0;

    for (const alertId of selectedAlerts) {
      try {
        const response = await fetch(`${API_BASE_URL}/api/alerts/${alertId}/false-positive`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ analyst: currentAnalyst, reason: 'Bulk false positive' })
        });
        if (response.ok) successCount++;
      } catch (error) {
        console.error(`Failed to mark ${alertId} as false positive:`, error);
      }
    }
    
    setSelectedAlerts([]);
    setBulkAction('');
    
    // Always reset to page 1 after bulk actions to show remaining alerts from the beginning
    setPagination(prev => ({ ...prev, page: 1 }));
    
      setLoading(false);
      showToast(`Marked ${successCount}/${selectedCount} alerts as false positive`);
      fetchAlerts(0, false);
    });
  };

  const bulkMarkIgnored = async () => {
    requestConfirm(`Mark ${selectedAlerts.length} alerts as ignored?`, async () => {
      setLoading(true);

      const selectedCount = selectedAlerts.length;
      let successCount = 0;

    for (const alertId of selectedAlerts) {
      try {
        const response = await fetch(`${API_BASE_URL}/api/alerts/${alertId}/ignore`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ 
            analyst: currentAnalyst,
            reason: 'Bulk ignored',
            status: 'ignored'
          })
        });
        if (response.ok) successCount++;
      } catch (error) {
        console.error(`Failed to ignore ${alertId}:`, error);
      }
    }
    
    setSelectedAlerts([]);
    setBulkAction('');
    
    // Always reset to page 1 after bulk actions to show remaining alerts from the beginning
    setPagination(prev => ({ ...prev, page: 1 }));
    
      setLoading(false);
      showToast(`Marked ${successCount}/${selectedCount} alerts as ignored`);
      fetchAlerts(0, false);
    });
  };

  const bulkCreateIncident = async () => {
    requestPrompt('Enter incident title', 'Bulk Incident', async (title) => {
      if (!title) return;
      setLoading(true);
      try {
        const response = await fetch(`${API_BASE_URL}/api/incidents/bulk-create`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            title,
            alert_ids: selectedAlerts,
            analyst: currentAnalyst
          })
        });

        if (response.ok) {
          const data = await response.json();
          setSelectedAlerts([]);
          setBulkAction('');
          fetchAlerts(0, false);
          showToast(`Created incident ${data.incident_id} from selected alerts`);
        }
      } catch (error) {
        console.error('Bulk incident creation error:', error);
      } finally {
        setLoading(false);
      }
    });
  };

  const updateIncidentStatus = async (incidentId, status) => {
    if (!status) return;
    const requiresReason = ['Containment', 'Resolved', 'Closed'].includes(status);
    requestPrompt(
      `Status reason for ${status}${requiresReason ? ' (required)' : ' (optional)'}`,
      'Add context for timeline audit...',
      async (reason) => {
        const text = (reason || '').trim();
        if (requiresReason && !text) {
          showToast(`Reason is required for ${status}`, 'error');
          return;
        }
        try {
          const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/status`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status, analyst: currentAnalyst, reason: text })
          });
          const data = await response.json().catch(() => ({}));
          if (response.ok) {
            showToast(`Incident ${incidentId} status updated to ${status}`);
            fetchRecentIncidents();
          } else {
            showToast(data?.error || data?.message || 'Status update failed', 'error');
          }
        } catch (error) {
          console.error('Error updating incident status:', error);
          showToast('Status update failed', 'error');
        }
      }
    );
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleString();
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <WorkspaceHeader
        title="Alert Triage"
        subtitle="TheHive-style analyst workspace for high-priority alerts"
        right={(
          <>
            <button
              onClick={() => setShowSavedQueries(!showSavedQueries)}
              className={`px-3 py-1 rounded-lg text-sm transition-colors mr-3 ${
                showSavedQueries 
                  ? 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200' 
                  : 'bg-gray-100 text-gray-800 dark:bg-gray-900/40 dark:text-gray-200'
              }`}
            >
              <Bookmark size={16} className="inline mr-1" />
              Saved Queries
            </button>
            <span
              className={`case-connection-pill flex items-center gap-2 ${
              connectionStatus === 'connected'
                ? 'bg-green-100 text-green-800 border-green-200 dark:bg-green-900/40 dark:text-green-200 dark:border-green-800'
                : connectionStatus === 'connecting'
                  ? 'bg-amber-100 text-amber-900 border-amber-200 dark:bg-amber-900/40 dark:text-amber-100 dark:border-amber-800'
                  : 'bg-red-100 text-red-800 border-red-200 dark:bg-red-900/40 dark:text-red-200 dark:border-red-800'
            }`}
            >
              {wsConnected ? (
                <Wifi size={12} className="animate-pulse" />
              ) : wsStatus === 'connecting' ? (
                <Wifi size={12} className="animate-spin" />
              ) : (
                <WifiOff size={12} />
              )}
              {connectionStatus === 'connected' 
                ? (wsConnected ? 'Real-time' : 'Connected') 
                : connectionStatus === 'connecting' 
                  ? 'Connecting' 
                  : 'Connection Error'
              }
            </span>
          </>
        )}
      />

      {/* Tab Navigation */}
      <div className="flex border-b border-gray-200 dark:border-gray-700 mb-5">
        <button
          type="button"
          onClick={() => setActiveTab('alerts')}
          className={`case-workspace-tab ${activeTab === 'alerts' ? 'case-workspace-tab-active' : ''}`}
        >
          Alert Triage
          <span className="ml-2 inline-flex min-w-[1.25rem] justify-center px-1.5 py-px text-[10px] font-bold bg-red-100 text-red-800 dark:bg-red-900/70 dark:text-red-200 rounded-sm border border-red-200/80 dark:border-red-800">
            {Number(pagination?.total_count || alerts.length || 0)}
          </span>
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('metrics')}
          className={`case-workspace-tab ${activeTab === 'metrics' ? 'case-workspace-tab-active' : ''}`}
        >
          Performance Metrics
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('grouped')}
          className={`case-workspace-tab ${activeTab === 'grouped' ? 'case-workspace-tab-active' : ''}`}
        >
          Grouped Alerts
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('threatmap')}
          className={`case-workspace-tab ${activeTab === 'threatmap' ? 'case-workspace-tab-active' : ''}`}
        >
          ThreatMap
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('incidents')}
          className={`case-workspace-tab ${activeTab === 'incidents' ? 'case-workspace-tab-active' : ''}`}
        >
          Active Incidents
        </button>
      </div>

      {/* Saved Queries Sidebar */}
      {showSavedQueries && (
        <div className="fixed right-0 top-0 h-full w-96 bg-white dark:bg-gray-800 shadow-xl z-40 overflow-hidden">
          <div className="flex items-center justify-between p-4 border-b border-gray-200 dark:border-gray-700">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">Saved Queries</h3>
            <button
              onClick={() => setShowSavedQueries(false)}
              className="p-2 text-gray-600 hover:text-gray-900 dark:text-gray-400 dark:hover:text-white transition-colors"
            >
              <X size={16} />
            </button>
          </div>
          <div className="h-full overflow-y-auto">
            <SavedQueries onApplyQuery={applySavedQuery} currentFilters={filters} />
          </div>
        </div>
      )}

      {/* Tab Content */}
      {activeTab === 'alerts' && (
        <>
          {/* Bulk Actions Bar */}
          {selectedAlerts.length > 0 && (
            <Card>
              <div className="bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg p-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <span className="font-medium text-blue-900 dark:text-blue-100">
                      {selectedAlerts.length} alert{selectedAlerts.length !== 1 ? 's' : ''} selected
                    </span>
                    <button
                      onClick={() => setSelectedAlerts([])}
                      className="text-sm text-blue-600 dark:text-blue-400 hover:underline"
                    >
                      Clear Selection
                    </button>
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      value={bulkAction}
                      onChange={(e) => setBulkAction(e.target.value)}
                      className="case-filter-control w-full min-w-0"
                    >
                      <option value="">Choose Action...</option>
                      <option value="assign">Bulk Assign</option>
                      <option value="ignore">Mark as Ignored</option>
                      <option value="false-positive">Mark False Positive</option>
                      <option value="incident">Create Incident</option>
                    </select>
                    <button
                      onClick={executeBulkAction}
                      disabled={!bulkAction || loading}
                      className="case-toolbar-btn-primary disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-1.5"
                    >
                      {loading && <RefreshCw size={12} className="animate-spin" />}
                      Execute
                    </button>
                  </div>
                </div>
              </div>
            </Card>
          )}

          {/* Statistics Cards - Sticky */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3 sticky top-0 z-10 bg-white dark:bg-gray-900 py-2">
            <Card compact>
              <div className="flex items-center gap-2">
                <div className="p-1.5 bg-red-100 dark:bg-red-900/20 rounded-sm">
                  <AlertTriangle className="w-4 h-4 text-red-600 dark:text-red-400" />
                </div>
                <div>
                  <p className="text-xs text-gray-600 dark:text-gray-400">Unread Alerts</p>
                  <p className="text-xl font-bold text-gray-900 dark:text-white">{unreadCount || 0}</p>
                </div>
              </div>
            </Card>

            <Card compact>
              <div className="flex items-center gap-2">
                <div className="p-1.5 bg-blue-100 dark:bg-blue-900/20 rounded-sm">
                  <Clock className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                </div>
                <div>
                  <p className="text-xs text-gray-600 dark:text-gray-400">New Alerts</p>
                  <p className="text-xl font-bold text-gray-900 dark:text-white">
                    {alertStats.new_count}
                  </p>
                  <p className="text-xs text-gray-500 dark:text-gray-400">
                    {alertStats.total_count > 0 ? `${Math.round((alertStats.new_count / alertStats.total_count) * 100)}% of total` : ''}
                  </p>
                </div>
              </div>
            </Card>

            <Card compact>
              <div className="flex items-center gap-2">
                <div className="p-1.5 bg-yellow-100 dark:bg-yellow-900/20 rounded-sm">
                  <User className="w-4 h-4 text-yellow-600 dark:text-yellow-400" />
                </div>
                <div>
                  <p className="text-xs text-gray-600 dark:text-gray-400">Assigned</p>
                  <p className="text-xl font-bold text-gray-900 dark:text-white">
                    {assignedCardCount}
                  </p>
                  <p className="text-xs text-gray-500 dark:text-gray-400">
                    {alertStats.total_count > 0 ? `${Math.round((assignedCardCount / alertStats.total_count) * 100)}% of total` : ''}
                  </p>
                </div>
              </div>
            </Card>

            <Card compact>
              <div className="flex items-center gap-2">
                <div className="p-1.5 bg-red-100 dark:bg-red-900/20 rounded-sm">
                  <Shield className="w-4 h-4 text-red-600 dark:text-red-400" />
                </div>
                <div>
                  <p className="text-xs text-gray-600 dark:text-gray-400">Critical</p>
                  <p className="text-xl font-bold text-gray-900 dark:text-white">
                    {alertStats.critical_count}
                  </p>
                  <p className="text-xs text-gray-500 dark:text-gray-400">
                    {alertStats.total_count > 0 ? `${Math.round((alertStats.critical_count / alertStats.total_count) * 100)}% of total` : ''}
                  </p>
                </div>
              </div>
            </Card>
          </div>

          {/* Noise reduction summary */}
          <div className="mt-2 text-xs text-gray-600 dark:text-gray-400">
            Visible: <span className="font-medium text-gray-900 dark:text-gray-200">{alertStats.total_count}</span>
            {typeof alertStats.raw_total_count === 'number' && alertStats.raw_total_count > 0 && (
              <>
                {' '}• Raw: <span className="font-medium text-gray-900 dark:text-gray-200">{alertStats.raw_total_count}</span>
                {' '}• Suppressed: <span className="font-medium text-gray-900 dark:text-gray-200">{alertStats.noise_suppressed_count}</span>
                {' '}• Reduction: <span className="font-medium text-gray-900 dark:text-gray-200">{alertStats.noise_reduction_pct}%</span>
              </>
            )}
          </div>

          {showAssignedVsTriageHint && (
            <div className="rounded-md border border-amber-200/80 bg-amber-50/90 px-3 py-2 text-sm text-amber-950 dark:border-amber-800/60 dark:bg-amber-950/30 dark:text-amber-100/95">
              <span className="font-medium">Note:</span> Assigned includes incidents assigned to you; the table only lists
              alerts in the selected time window. Widen the time range if you expect older alerts.
            </div>
          )}

          {/* Filters and Search */}
          <Card compact>
            <div className="space-y-3">
              {/* Search Bar - Full Width */}
              <div className="col-span-full">
                <div className="flex items-center gap-2 mb-4">
                  <Search size={16} className="text-gray-400" />
                  <input
                    type="text"
                    placeholder="🔍 Search alerts by rule name, source IP, description..."
                    value={filters.search}
                    onChange={(e) => setFilters({...filters, search: e.target.value})}
                    className="case-filter-control w-full text-lg"
                  />
                </div>
              </div>

              {/* First Row - Basic Filters */}
              <div className="grid grid-cols-1 md:grid-cols-4 gap-2 items-center">

                <select
                  value={filters.status}
                  onChange={(e) => setFilters({...filters, status: e.target.value})}
                  className="case-filter-control w-full min-w-0"
                >
                  <option value="">All Status</option>
                  <option value="new">New</option>
                  <option value="assigned">Assigned</option>
                  <option value="investigating">Investigating</option>
                  <option value="resolved">Resolved</option>
                  <option value="ignored">Ignored</option>
                  <option value="false_positive">False Positive</option>
                </select>

                <select
                  value={filters.severity}
                  onChange={(e) => setFilters({...filters, severity: e.target.value})}
                  className="case-filter-control w-full min-w-0"
                >
                  <option value="">All Severity</option>
                  <option value="Critical">Critical</option>
                  <option value="High">High</option>
                  <option value="Medium">Medium</option>
                  <option value="Low">Low</option>
                </select>

                <select
                  value={filters.assigned_to}
                  onChange={(e) => setFilters({...filters, assigned_to: e.target.value})}
                  className="case-filter-control w-full min-w-0"
                >
                  <option value="">All Analysts</option>
                  {analystOptions.map(a => (
                    <option key={a.id} value={a.id}>
                      {getAnalystLabel(a)}
                    </option>
                  ))}
                </select>
              </div>

              {/* Second Row - Time Range + Noise controls */}
              <div className="flex flex-wrap gap-2 items-center border-t border-gray-200 dark:border-gray-700 pt-3">
                <div className="flex items-center gap-2">
                  <Clock size={14} className="text-gray-400" />
                  <span className="text-xs text-gray-600 dark:text-gray-400">Time Range:</span>
                </div>

                <select
                  value={filters.timeRange}
                  onChange={(e) => setFilters({...filters, timeRange: e.target.value})}
                  className="case-filter-control w-full min-w-0"
                >
                  <option value="1h">Last Hour</option>
                  <option value="6h">Last 6 Hours</option>
                  <option value="24h">Last 24 Hours</option>
                  <option value="7d">Last 7 Days</option>
                  <option value="30d">Last 30 Days</option>
                  <option value="custom">Custom Range</option>
                </select>

                <div className="ml-auto flex flex-wrap items-center gap-3">
                  <label className="flex items-center gap-2 text-xs text-gray-600 dark:text-gray-400 select-none">
                    <input
                      type="checkbox"
                      className="rounded border-gray-300 dark:border-gray-600"
                      checked={noiseControls.group}
                      onChange={(e) => setNoiseControls((p) => ({ ...p, group: e.target.checked }))}
                    />
                    Group repeats
                  </label>
                  <label className="flex items-center gap-2 text-xs text-gray-600 dark:text-gray-400 select-none">
                    <input
                      type="checkbox"
                      className="rounded border-gray-300 dark:border-gray-600"
                      checked={noiseControls.hideNoise}
                      onChange={(e) => setNoiseControls((p) => ({ ...p, hideNoise: e.target.checked }))}
                    />
                    Hide noise
                  </label>
                  <label className="flex items-center gap-2 text-xs text-gray-600 dark:text-gray-400 select-none">
                    <input
                      type="checkbox"
                      className="rounded border-gray-300 dark:border-gray-600"
                      checked={noiseControls.aggressive}
                      onChange={(e) => setNoiseControls((p) => ({ ...p, aggressive: e.target.checked }))}
                      disabled={!noiseControls.hideNoise}
                    />
                    Aggressive
                  </label>
                  <label className="flex items-center gap-2 text-xs text-gray-600 dark:text-gray-400 select-none">
                    <input
                      type="checkbox"
                      className="rounded border-gray-300 dark:border-gray-600"
                      checked={noiseControls.includeSuppressed}
                      onChange={(e) => setNoiseControls((p) => ({ ...p, includeSuppressed: e.target.checked }))}
                      disabled={!noiseControls.hideNoise}
                    />
                    Show suppressed
                  </label>
                  <label className="flex items-center gap-2 text-xs text-gray-600 dark:text-gray-400 select-none">
                    <input
                      type="checkbox"
                      className="rounded border-gray-300 dark:border-gray-600"
                      checked={String(filters.autoContained || '') === '1'}
                      onChange={(e) => setFilters((p) => ({ ...p, autoContained: e.target.checked ? '1' : '' }))}
                    />
                    Auto-contained only
                  </label>
                </div>
              </div>
            </Card>
          }

                {filters.timeRange === 'custom' && (
                  <>
                    <input
                      type="datetime-local"
                      value={filters.dateFrom}
                      onChange={(e) => setFilters({...filters, dateFrom: e.target.value})}
                      className="case-filter-control w-full min-w-0"
                      placeholder="From"
                    />
                    <input
                      type="datetime-local"
                      value={filters.dateTo}
                      onChange={(e) => setFilters({...filters, dateTo: e.target.value})}
                      className="case-filter-control w-full min-w-0"
                      placeholder="To"
                    />
                  </>
                )}

                <button
                  onClick={() => setFilters({
                    status: '',
                    severity: '',
                    assigned_to: '',
                    search: '',
                    timeRange: '24h',
                    dateFrom: '',
                    dateTo: '',
                    sourceIp: '',
                    destIp: '',
                    ruleId: '',
                    mitreId: '',
                    iocSearch: ''
                  })}
                  className="case-toolbar-btn"
                >
                  Clear Filters
                </button>

                <button
                  onClick={() => setShowAdvancedFilters(!showAdvancedFilters)}
                  className="case-toolbar-btn"
                >
                  {showAdvancedFilters ? 'Hide' : 'Show'} Advanced
                </button>
                {!showAdvancedFilters && hiddenAdvancedFilterCount > 0 && (
                  <span className="text-[11px] text-amber-600 dark:text-amber-300">
                    {hiddenAdvancedFilterCount} advanced filter(s) active
                  </span>
                )}
              </div>

              {/* Third Row - Advanced Filters */}
              {showAdvancedFilters && (
                <div className="flex flex-wrap gap-2 items-center border-t border-gray-200 dark:border-gray-700 pt-3">
                  <div className="flex items-center gap-2">
                    <Shield size={14} className="text-gray-400" />
                    <span className="text-xs text-gray-600 dark:text-gray-400">Advanced:</span>
                  </div>

                  <input
                    type="text"
                    placeholder="Source IP (e.g., 192.168.1.100)"
                    value={filters.sourceIp}
                    onChange={(e) => setFilters({...filters, sourceIp: e.target.value})}
                    className="case-filter-control w-full min-w-0"
                  />

                  <input
                    type="text"
                    placeholder="Destination IP"
                    value={filters.destIp}
                    onChange={(e) => setFilters({...filters, destIp: e.target.value})}
                    className="case-filter-control w-full min-w-0"
                  />

                  <input
                    type="text"
                    placeholder="Rule ID (e.g., 5716)"
                    value={filters.ruleId}
                    onChange={(e) => setFilters({...filters, ruleId: e.target.value})}
                    className="case-filter-control w-full min-w-0"
                  />

                  <input
                    type="text"
                    placeholder="MITRE ID (e.g., T1078)"
                    value={filters.mitreId}
                    onChange={(e) => setFilters({...filters, mitreId: e.target.value})}
                    className="case-filter-control w-full min-w-0"
                  />

                  <input
                    type="text"
                    placeholder="IOC Search (IP, hash, domain)"
                    value={filters.iocSearch}
                    onChange={(e) => setFilters({...filters, iocSearch: e.target.value})}
                    className="case-filter-control w-full min-w-0"
                  />
                </div>
              )}
            </div>
          </Card>
          )}
        </>
      )}
      
      {activeTab === 'incidents' && (
          <Card>
            <div className="space-y-4">
              {/* Select All Header */}
              {alerts.length > 0 && (
                <div className="flex items-center gap-3 pb-3 border-b border-gray-200 dark:border-gray-700">
                  <input
                    type="checkbox"
                    checked={selectedAlerts.length === alerts.length && alerts.length > 0}
                    onChange={selectAllAlerts}
                    className="rounded border-gray-300 dark:border-gray-600"
                  />
                  <span className="text-sm text-gray-600 dark:text-gray-400">
                    Select All ({alerts.length} alerts)
                  </span>
                </div>
              )}

              {alerts.length === 0 ? (
                <div className="text-center py-8">
                  <AlertTriangle size={48} className="mx-auto text-gray-400 mb-4" />
                  <p className="text-gray-600 dark:text-gray-400">No alerts found</p>
                  {filters.timeRange === '24h' && (
                    <p className="mt-2 text-sm text-gray-500 dark:text-gray-500">
                      Try Last 7 days or a custom range if alerts may be older than 24 hours.
                    </p>
                  )}
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm dense-table">
                    <thead>
                      <tr className="border-b border-gray-200 dark:border-gray-700">
                        <th className="text-left py-2 px-2 w-8">
                          <input
                            type="checkbox"
                            onChange={(e) => {
                              if (e.target.checked) {
                                setSelectedAlerts(alerts.map(a => a.alert_id));
                              } else {
                                setSelectedAlerts([]);
                              }
                            }}
                            className="rounded border-gray-300 dark:border-gray-600"
                          />
                        </th>
                        <th className="text-left py-2 px-2 font-medium text-gray-700 dark:text-gray-300">Severity</th>
                        <th className="text-left py-2 px-2 font-medium text-gray-700 dark:text-gray-300">Rule Name</th>
                        <th className="text-left py-2 px-2 font-medium text-gray-700 dark:text-gray-300">Source IP</th>
                        <th className="text-left py-2 px-2 font-medium text-gray-700 dark:text-gray-300">Target</th>
                        <th className="text-left py-2 px-2 font-medium text-gray-700 dark:text-gray-300">Level</th>
                        <th className="text-left py-2 px-2 font-medium text-gray-700 dark:text-gray-300">Risk</th>
                        <th className="text-left py-2 px-2 font-medium text-gray-700 dark:text-gray-300">Time</th>
                        <th className="text-left py-2 px-2 font-medium text-gray-700 dark:text-gray-300">Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {alerts.map((alert) => (
                        <tr 
                          key={alert.alert_id} 
                          className={`border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50 transition-colors ${
                            selectedAlerts.includes(alert.alert_id) ? 'bg-blue-50 dark:bg-blue-900/20' : ''
                          } ${selectedRowIndex === alerts.findIndex(a => a.alert_id === alert.alert_id) ? 'ring-1 ring-blue-500/60' : ''}`}
                          onDoubleClick={() => navigate(`/alerts/${alert.alert_id}`)}
                        >
                          <td className="py-2 px-2">
                            <input
                              type="checkbox"
                              checked={selectedAlerts.includes(alert.alert_id)}
                              onChange={() => toggleAlertSelection(alert.alert_id)}
                              className="rounded border-gray-300 dark:border-gray-600"
                            />
                          </td>
                          <td className="py-2 px-2"><SeverityBadge severity={alert.severity} size="sm" /></td>
                          <td className="py-2 px-2">
                            <div className="max-w-xs">
                              <div className="font-medium text-gray-900 dark:text-white truncate">
                                {alert.rule_name}
                              </div>
                              <div className="text-xs text-gray-500 dark:text-gray-400 truncate">
                                {alert.alert_id}
                              </div>
                              <div className="text-[10px] text-gray-400 dark:text-gray-500 flex items-center gap-2">
                                <span>Owner: {resolveAnalystDisplay(alert.assigned_to)}</span>
                                <StatusBadge status={alert.status || 'new'} size="sm" />
                                {alert.linked_incident_id && (
                                  <button
                                    onClick={(e) => { e.stopPropagation(); navigate(`/incidents/${alert.linked_incident_id}`); }}
                                    className="text-blue-500 hover:text-blue-700 underline text-[10px]"
                                    title="View linked incident"
                                  >
                                    {alert.linked_incident_id}
                                  </button>
                                )}
                              </div>
                            </div>
                          </td>
                          <td className="py-2 px-2">
                            <span className="font-mono text-xs text-gray-900 dark:text-white">
                              {alert.source_ip || '-'}
                            </span>
                          </td>
                          <td className="py-2 px-2">
                            <span className="text-xs text-gray-900 dark:text-white">
                              {alert.target_host || '-'}
                            </span>
                          </td>
                          <td className="py-2 px-2">
                            <span className="text-xs text-gray-900 dark:text-white">
                              {alert.rule_level || '-'}
                            </span>
                          </td>
                          <td className="py-2 px-2">
                            <AlertRiskScore alert={alert} />
                          </td>
                          <td className="py-2 px-2">
                            <span className="text-xs text-gray-500 dark:text-gray-400">
                              {formatDate(alert.timestamp)}
                            </span>
                          </td>
                          <td className="py-2 px-2">
                            <div className="flex items-center gap-1">
                              <button
                                onClick={() => navigate(`/alerts/${alert.alert_id}`)}
                                className="case-inline-action-primary"
                                title="Investigate"
                              >
                                <Eye size={12} />
                              </button>
                              <QuickActionButtons
                                alert={alert}
                              />
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </Card>

          {/* Pagination - Always show for debugging */}
          <Card>
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600 dark:text-gray-400">
                  Showing {((pagination.page - 1) * pagination.page_size) + 1} to {Math.min(pagination.page * pagination.page_size, pagination.total_count)} of {pagination.total_count} alerts
                  {loading && <span className="ml-2 text-blue-600">• Processing...</span>}
                </span>
                <div className="flex gap-2 items-center">
                  <button
                    onClick={() => {
                      console.log('First button clicked, loading:', loading, 'page:', pagination.page);
                      setPagination({...pagination, page: 1});
                      // Immediate fetch to avoid race condition
                      setTimeout(() => fetchAlerts(0, false), 100);
                    }}
                    disabled={pagination.page === 1 || loading}
                    className="case-toolbar-btn disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    First
                  </button>
                  <button
                    onClick={() => {
                      console.log('Previous button clicked, loading:', loading, 'page:', pagination.page);
                      const newPage = Math.max(1, pagination.page - 1);
                      setPagination({...pagination, page: newPage});
                      // Immediate fetch to avoid race condition
                      setTimeout(() => fetchAlerts(0, false), 100);
                    }}
                    disabled={pagination.page === 1 || loading}
                    className="case-toolbar-btn disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    Previous
                  </button>
                  <span className="case-connection-pill bg-blue-100 dark:bg-blue-900 text-blue-800 dark:text-blue-200 border-blue-200 dark:border-blue-800">
                    Page {pagination.page} of {pagination.total_pages}
                  </span>
                  
                  {/* Quick page jump */}
                  <div className="flex items-center gap-1">
                    <span className="text-xs text-gray-500">Go to:</span>
                    <input
                      type="number"
                      min="1"
                      max={pagination.total_pages}
                      value={pagination.page}
                      onChange={(e) => {
                        const page = parseInt(e.target.value);
                        if (page >= 1 && page <= pagination.total_pages) {
                          setPagination({...pagination, page});
                        }
                      }}
                      className="w-16 case-filter-control"
                      disabled={loading}
                    />
                  </div>
                  <button
                    onClick={() => {
                      console.log('Next button clicked, loading:', loading, 'page:', pagination.page);
                      const newPage = Math.min(pagination.total_pages, pagination.page + 1);
                      setPagination({...pagination, page: newPage});
                      // Immediate fetch to avoid race condition
                      setTimeout(() => fetchAlerts(0, false), 100);
                    }}
                    disabled={pagination.page === pagination.total_pages || loading}
                    className="case-toolbar-btn disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    Next
                  </button>
                  <button
                    onClick={() => {
                      console.log('Last button clicked, loading:', loading, 'page:', pagination.page);
                      setPagination({...pagination, page: pagination.total_pages});
                      // Immediate fetch to avoid race condition
                      setTimeout(() => fetchAlerts(0, false), 100);
                    }}
                    disabled={pagination.page === pagination.total_pages || loading}
                    className="case-toolbar-btn disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    Last
                  </button>
                </div>
              </div>
            </Card>

        </>
      )}

      {activeTab === 'incidents' && (
        <>
          {/* Incidents Tab Content */}
          <Card>
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Active Incidents</h2>
              <span className="text-sm text-gray-500 dark:text-gray-400">
                Created from Alert Triage
              </span>
            </div>
            
            {incidentsLoading ? (
              <div className="flex items-center justify-center py-8">
                <LoadingSpinner size="lg" />
              </div>
            ) : recentIncidents.length === 0 ? (
              <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                <AlertTriangle size={48} className="mx-auto mb-4" />
                <p>No incidents created yet.</p>
                <p className="text-sm mt-2">Switch to Alert Triage tab to promote alerts to incidents.</p>
              </div>
            ) : (
              <div className="space-y-4">
                {recentIncidents.map((incident) => (
                  <div key={incident.incident_id} className="border border-gray-200 dark:border-gray-700 rounded-lg p-4 hover:border-blue-300 dark:hover:border-blue-600 transition-colors">
                    <div className="flex items-center justify-between mb-3">
                      <div className="flex items-center gap-3">
                        <div className="flex items-center gap-2">
                          <SeverityBadge severity={incident.severity} />
                          <Badge className="bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200">
                            {incident.status}
                          </Badge>
                          <span className="font-mono text-sm text-blue-600 dark:text-blue-400">
                            {incident.incident_id}
                          </span>
                        </div>
                      </div>
                      <span className="text-sm text-gray-500 dark:text-gray-400">
                        {formatDate(incident.created_at)}
                      </span>
                    </div>

                    <div className="mb-4">
                      <h3 className="font-semibold text-gray-900 dark:text-white mb-2">{incident.title}</h3>
                      <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">{incident.description || 'No description available'}</p>
                      
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                        <div>
                          <span className="text-gray-500 dark:text-gray-400">Assigned To:</span>
                          <p className="text-gray-900 dark:text-white">{incident.assigned_to || 'Unassigned'}</p>
                        </div>
                        <div>
                          <span className="text-gray-500 dark:text-gray-400">Alert Count:</span>
                          <p className="text-gray-900 dark:text-white">{incident.alert_count || 1}</p>
                        </div>
                        <div>
                          <span className="text-gray-500 dark:text-gray-400">Risk Score:</span>
                          <p className="text-gray-900 dark:text-white">{incident.risk_score || 'N/A'}</p>
                        </div>
                        <div>
                          <span className="text-gray-500 dark:text-gray-400">Attack Type:</span>
                          <p className="text-gray-900 dark:text-white">{incident.attack_type || 'Unknown'}</p>
                        </div>
                        <div>
                          <span className="text-gray-500 dark:text-gray-400">Source IPs:</span>
                          <p className="text-gray-900 dark:text-white font-mono text-xs">{incident.source_ips || 'N/A'}</p>
                        </div>
                        <div>
                          <span className="text-gray-500 dark:text-gray-400">Target Hosts:</span>
                          <p className="text-gray-900 dark:text-white">{incident.target_hosts || 'N/A'}</p>
                        </div>
                        <div>
                          <span className="text-gray-500 dark:text-gray-400">Threat Intel:</span>
                          <div className="text-gray-900 dark:text-white">
                            {incident.enhanced_risk_score ? (
                              <div className="space-y-1">
                                <Badge className="bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200">
                                  Enhanced Risk: {incident.enhanced_risk_score}
                                </Badge>
                                {incident.threat_intel_sources && (
                                  <div className="text-xs text-gray-500">
                                    Sources: {incident.threat_intel_sources}
                                  </div>
                                )}
                                {incident.malicious_indicators && (
                                  <div className="text-xs text-red-600 dark:text-red-400">
                                    ⚠️ Malicious indicators detected
                                  </div>
                                )}
                              </div>
                            ) : (
                              <span className="text-gray-500">No threat intel data</span>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>

                    <div className="flex gap-2">
                      <button 
                        onClick={() => navigate(`/incidents/${incident.incident_id}`)}
                        className="case-toolbar-btn-primary"
                      >
                        View Details
                      </button>
                      <select
                        onChange={(e) => updateIncidentStatus(incident.incident_id, e.target.value)}
                        className="case-filter-control h-7"
                        defaultValue=""
                      >
                        <option value="">Update Status...</option>
                        <option value="New">New</option>
                        <option value="Investigating">Investigating</option>
                        <option value="Containment">Containment</option>
                        <option value="Resolved">Resolved</option>
                        <option value="Closed">Closed</option>
                      </select>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </>
      )}

      {/* Grouped Alerts Tab */}
      {activeTab === 'grouped' && (
        <AlertGroups 
          timeRange={filters.timeRange}
          filters={{
            status: filters.status,
            severity: filters.severity,
            assigned_to: filters.assigned_to,
            search: filters.search,
            sourceIp: filters.sourceIp,
            destIp: filters.destIp,
            ruleId: filters.ruleId,
            mitreId: filters.mitreId,
            iocSearch: filters.iocSearch,
            autoContained: filters.autoContained
          }}
        />
      )}

      {/* Performance Metrics Tab */}
      {activeTab === 'metrics' && (
        <TriageMetrics timeRange={filters.timeRange} />
      )}

      {/* ThreatMap Tab */}
      {activeTab === 'threatmap' && (
        <ThreatMap timeRange={filters.timeRange} />
      )}

      {/* Bulk Assign Modal */}
      {showBulkAssign && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
          <div className="bg-white dark:bg-gray-800 rounded-sm p-4 w-full max-w-md border border-gray-200 dark:border-gray-700 shadow-xl">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Bulk Assign Alerts
            </h3>
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
              Assign {selectedAlerts.length} selected alerts to an analyst
            </p>
            <div className="space-y-3">
              {analystOptions.map(a => (
                <button
                  key={a.id}
                  onClick={async () => {
                    // Handle bulk assignment via existing backend endpoint
                    for (const alertId of selectedAlerts) {
                      try {
                        await fetch(`${API_BASE_URL}/api/alerts/${alertId}/assign`, {
                          method: 'POST',
                          headers: { 'Content-Type': 'application/json' },
                          body: JSON.stringify({ analyst: a.id, reason: 'Bulk assignment' })
                        });
                      } catch (error) {
                        console.error(`Failed to assign ${alertId}:`, error);
                      }
                    }
                    setShowBulkAssign(false);
                    setSelectedAlerts([]);
                    setBulkAction('');
                    // Refresh alerts after assignment
                    fetchAlerts();
                  }}
                  className="block w-full text-left case-toolbar-btn"
                >
                  {getAnalystLabel(a)}
                </button>
              ))}
            </div>
            <div className="flex gap-3 mt-6">
              <button
                onClick={() => setShowBulkAssign(false)}
                className="flex-1 case-toolbar-btn justify-center min-h-[32px]"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      <ConfirmModal
        open={confirmState.open}
        title="Confirm Action"
        message={confirmState.message}
        confirmLabel="Confirm"
        cancelLabel="Cancel"
        onCancel={() => setConfirmState({ open: false, message: '', onConfirm: null })}
        onConfirm={() => {
          const fn = confirmState.onConfirm;
          setConfirmState({ open: false, message: '', onConfirm: null });
          fn && fn();
        }}
      />
      {promptState.open && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50" role="dialog" aria-modal="true">
          <div className="bg-white dark:bg-gray-800 rounded-sm p-4 w-full max-w-md border border-gray-200 dark:border-gray-700 shadow-xl">
            <h3 className="text-base font-semibold text-gray-900 dark:text-white mb-1.5">{promptState.title}</h3>
            <input
              value={promptState.value}
              onChange={(e) => setPromptState(prev => ({ ...prev, value: e.target.value }))}
              placeholder={promptState.placeholder}
              className="w-full case-filter-control mb-3 h-8"
            />
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setPromptState({ open: false, title: '', value: '', onSubmit: null, placeholder: '' })}
                className="case-toolbar-btn flex-1 justify-center min-h-[32px]"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => {
                  const fn = promptState.onSubmit;
                  const value = promptState.value.trim();
                  setPromptState({ open: false, title: '', value: '', onSubmit: null, placeholder: '' });
                  fn && fn(value);
                }}
                className="case-toolbar-btn-primary flex-1 justify-center min-h-[32px]"
              >
                Continue
              </button>
            </div>
          </div>
        </div>
      )}
      <ToastStack toast={toast} />
      {pendingUndo && (
        <div className="fixed bottom-16 right-4 z-50">
          <div className="px-4 py-3 rounded-lg shadow-lg text-sm bg-amber-600 text-white flex items-center gap-3">
            <span>{pendingUndo.label}</span>
            <button
              onClick={() => {
                clearTimeout(pendingUndo.timer);
                setPendingUndo(null);
                showToast('Action canceled', 'info');
              }}
              className="px-2 py-1 bg-white/20 hover:bg-white/30 rounded"
            >
              Undo
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default Alerts;

// Alert Risk Score Component
// Uses backend-provided risk_score / risk_band so analysts and AI see the same value.
const AlertRiskScore = ({ alert }) => {
  const score = typeof alert.risk_score === 'number'
    ? alert.risk_score
    : (alert.rule_level || 0) * 4;

  const band = alert.risk_band || (
    score >= 80 ? 'Critical' :
    score >= 60 ? 'High' :
    score >= 30 ? 'Medium' :
    'Low'
  );

  const getRiskColor = (b) => {
    switch ((b || '').toLowerCase()) {
      case 'critical':
        return 'text-red-600 bg-red-100 dark:bg-red-900 dark:text-red-200';
      case 'high':
        return 'text-orange-600 bg-orange-100 dark:bg-orange-900 dark:text-orange-200';
      case 'medium':
        return 'text-yellow-600 bg-yellow-100 dark:bg-yellow-900 dark:text-yellow-200';
      default:
        return 'text-green-600 bg-green-100 dark:bg-green-900 dark:text-green-200';
    }
  };

  return (
    <div className="flex items-center gap-1">
      <div className={`px-1.5 py-0.5 rounded text-xs font-medium ${getRiskColor(band)}`}>
        {score}
      </div>
      <span className="text-[10px] uppercase tracking-wide text-gray-500 dark:text-gray-400">
        {band}
      </span>
      {alert.threat_intel_match && (
        <div className="w-2 h-2 bg-red-500 rounded-full" title="Threat Intel Match"></div>
      )}
      {alert.repeat_source && (
        <div className="w-2 h-2 bg-orange-500 rounded-full" title="Repeat Source"></div>
      )}
    </div>
  );
};

// Quick Action Buttons Component - Simplified for triage page
const QuickActionButtons = ({ alert }) => {
  return (
    <button
      onClick={() => window.open(`/alerts/${alert.alert_id}`, '_blank')}
      className="case-inline-action-primary"
      title="View alert details"
    >
      <Eye size={12} />
      View
    </button>
  );
};