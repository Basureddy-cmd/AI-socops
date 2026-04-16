import React, { useState, useEffect } from 'react';
import { API_BASE_URL } from '../config/api';
import { useNavigate } from 'react-router-dom';
import Card from '../components/Card';
import Badge from '../components/Badge';
import LoadingSpinner from '../components/LoadingSpinner';
import { SeverityBadge, StatusBadge, WorkspaceHeader, getSeverityTone } from '../components/CaseUiPrimitives';

const Incidents = () => {
  const navigate = useNavigate();
  const [incidents, setIncidents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [staleData, setStaleData] = useState(false);
  const [aiAnalysis, setAiAnalysis] = useState({});
  const [aiLoading, setAiLoading] = useState(null); // incident_id being analyzed
  const [filters, setFilters] = useState({
    status: 'active', // active, all, resolved, closed
    severity: 'all',
    priority: 'all',
    search: ''
  });
  const [pagination, setPagination] = useState({
    page: 1,
    pageSize: 20,
    totalCount: 0,
    totalPages: 0
  });

  const activeCount = incidents.filter(i => ['New', 'Investigating', 'Containment'].includes(i.status)).length;
  const criticalCount = incidents.filter(i => i.severity === 'Critical').length;
  const breachedCount = incidents.filter(i => i?.sla?.status === 'breached').length;

  useEffect(() => {
    fetchIncidents();
  }, [filters, pagination.page]);

  // Backend-driven refresh (from Header button) without full page reload.
  useEffect(() => {
    const onBackendRefreshed = () => {
      fetchIncidents(false);
    };
    window.addEventListener('app:backend-refreshed', onBackendRefreshed);
    return () => window.removeEventListener('app:backend-refreshed', onBackendRefreshed);
  }, [filters, pagination.page]);

  const fetchIncidents = async (showLoader = true) => {
    try {
      if (showLoader) setLoading(true);
      setError(null);

      // Build query parameters
      const params = new URLSearchParams({
        page: pagination.page,
        page_size: pagination.pageSize
      });

      // Add filters
      if (filters.status === 'active') {
        // Active incidents endpoint (New / Investigating / Containment)
        const response = await fetch(`${API_BASE_URL}/api/incidents/active?${params}`);
        const data = await response.json().catch(() => ({}));
        
        if (data.success) {
          setIncidents(data.incidents);
          setPagination(prev => ({
            ...prev,
            totalCount: data.pagination.total_count,
            totalPages: data.pagination.total_pages
          }));
          setStaleData(false);
        } else {
          setStaleData(true);
          setError(data.error || 'Failed to load incidents');
        }
      } else {
        // Search endpoint with filters
        if (filters.severity !== 'all') params.append('severity', filters.severity);
        if (filters.priority !== 'all') params.append('priority', filters.priority);
        if (filters.status !== 'all') params.append('status', filters.status);
        if (filters.search.trim()) params.append('search', filters.search.trim());

        const response = await fetch(`${API_BASE_URL}/api/incidents/search?${params}`);
        const data = await response.json().catch(() => ({}));
        
        if (data.success) {
          setIncidents(data.incidents);
          setPagination(prev => ({
            ...prev,
            totalCount: data.pagination.total_count,
            totalPages: data.pagination.total_pages
          }));
          setStaleData(false);
        } else {
          setStaleData(true);
          setError(data.error || 'Failed to load incidents');
        }
      }
    } catch (err) {
      console.error('Error fetching incidents:', err);
      setStaleData(true);
      setError('Failed to load incidents');
    } finally {
      if (showLoader) setLoading(false);
    }
  };

  const getRiskColor = (riskScore) => {
    if (riskScore >= 80) return 'text-red-600 dark:text-red-400';
    if (riskScore >= 60) return 'text-orange-600 dark:text-orange-400';
    if (riskScore >= 40) return 'text-yellow-600 dark:text-yellow-400';
    return 'text-green-600 dark:text-green-400';
  };

  const getAttackTypeColor = (attackType) => {
    if (!attackType) return 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-200';
    const key = String(attackType).toLowerCase();
    if (key.includes('ssh') || key.includes('brute')) {
      return 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900 dark:text-indigo-200';
    }
    if (key.includes('web')) {
      return 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900 dark:text-emerald-200';
    }
    if (key.includes('windows') || key.includes('auth')) {
      return 'bg-sky-100 text-sky-800 dark:bg-sky-900 dark:text-sky-200';
    }
    if (key.includes('malware') || key.includes('ransom')) {
      return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200';
    }
    if (key.includes('privilege') || key.includes('escalation')) {
      return 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200';
    }
    return 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-200';
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    const date = new Date(dateString);
    return date.toLocaleString();
  };

  const handleIncidentClick = (incidentId) => {
    navigate(`/incidents/${incidentId}`);
  };

  const handleAiAnalyze = async (e, incidentId) => {
    e.stopPropagation(); // Don't navigate to detail
    setAiLoading(incidentId);
    setAiAnalysis(prev => ({ ...prev, [incidentId]: '' }));
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      });
      const data = await response.json();
      setAiAnalysis(prev => ({
        ...prev,
        [incidentId]: data.success ? data.analysis : 'AI analysis failed'
      }));
    } catch (err) {
      setAiAnalysis(prev => ({ ...prev, [incidentId]: 'AI service unavailable' }));
    } finally {
      setAiLoading(null);
    }
  };

  if (loading && incidents.length === 0) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {staleData && (
        <Card compact bodyClassName="border border-amber-300 dark:border-amber-700">
          <p className="text-xs text-amber-700 dark:text-amber-300">
            Backend reconnecting. Showing last available incidents snapshot.
          </p>
        </Card>
      )}
      <WorkspaceHeader
        title="Case Management"
        subtitle="TheHive-style queue for triage, ownership, and response"
        right={(
          <>
            <Badge className="bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200" size="sm">Active: {activeCount}</Badge>
            <Badge className="bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200" size="sm">Critical: {criticalCount}</Badge>
            <Badge className="bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200" size="sm">SLA Breached: {breachedCount}</Badge>
          </>
        )}
      />

      {/* Filters */}
      <Card>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          {/* Status Filter */}
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Status
            </label>
            <select
              value={filters.status}
              onChange={(e) => setFilters({ ...filters, status: e.target.value })}
              className="w-full case-filter-control"
            >
              <option value="active">Active (New / Investigating / Containment)</option>
              <option value="all">All Incidents</option>
              <option value="New">New</option>
              <option value="Investigating">Investigating</option>
              <option value="Containment">Containment</option>
              <option value="Resolved">Resolved</option>
              <option value="Closed">Closed</option>
              <option value="FalsePositive">False Positive</option>
            </select>
          </div>

          {/* Severity Filter */}
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Severity
            </label>
            <select
              value={filters.severity}
              onChange={(e) => setFilters({ ...filters, severity: e.target.value })}
              className="w-full case-filter-control"
            >
              <option value="all">All Severities</option>
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>
          </div>

          {/* Priority Filter */}
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Priority
            </label>
            <select
              value={filters.priority}
              onChange={(e) => setFilters({ ...filters, priority: e.target.value })}
              className="w-full case-filter-control"
            >
              <option value="all">All Priorities</option>
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>
          </div>

          {/* Search */}
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Search
            </label>
            <input
              type="text"
              value={filters.search}
              onChange={(e) => setFilters({ ...filters, search: e.target.value })}
              placeholder="Search incidents..."
              className="w-full case-filter-control placeholder-gray-400"
            />
          </div>
        </div>
        <div className="mt-4 flex justify-end">
          <button
            onClick={() => setFilters({ status: 'active', severity: 'all', priority: 'all', search: '' })}
            className="case-toolbar-btn"
          >
            Reset Filters
          </button>
        </div>
      </Card>

      {/* Error Message */}
      {error && (
        <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-4">
          <p className="text-red-800 dark:text-red-200">{error}</p>
        </div>
      )}

      {/* Incidents List */}
      <Card>
        <div className="space-y-4">
          {/* Header */}
          <div className="flex justify-between items-center pb-4 border-b border-gray-200 dark:border-gray-700">
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white">
              Incidents ({pagination.totalCount})
            </h2>
          </div>

          {/* Incidents Table */}
          {incidents.length === 0 ? (
            <div className="text-center py-12">
              <p className="text-gray-500 dark:text-gray-400">No incidents found</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full dense-table">
                <thead className="bg-gray-50 dark:bg-gray-800">
                  <tr>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      Incident ID
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      Title
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      Severity
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      Priority
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      Status
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      Assigned To
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      Pattern
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      Risk Score
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      TLP/PAP
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      SLA
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      Alerts
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      Created
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      AI
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white dark:bg-gray-900 divide-y divide-gray-200 dark:divide-gray-700">
                  {incidents.map((incident) => (
                    <React.Fragment key={incident.incident_id}>
                      <tr
                        onClick={() => handleIncidentClick(incident.incident_id)}
                        className="hover:bg-gray-50 dark:hover:bg-gray-800 cursor-pointer transition-colors"
                      >
                        <td className="px-4 py-4 whitespace-nowrap">
                          <span className="text-sm font-medium text-blue-600 dark:text-blue-400">
                            {incident.incident_id}
                          </span>
                        </td>
                        <td className="px-4 py-4">
                          <div className="text-sm text-gray-900 dark:text-white font-medium">
                            {incident.title}
                          </div>
                          <div className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                            {incident.attack_type}
                          </div>
                        </td>
                        <td className="px-4 py-4 whitespace-nowrap">
                          <SeverityBadge severity={incident.severity} />
                        </td>
                        <td className="px-4 py-4 whitespace-nowrap">
                          <Badge className={getSeverityTone(incident.priority)}>{incident.priority}</Badge>
                        </td>
                        <td className="px-4 py-4 whitespace-nowrap">
                          <div className="flex items-center gap-2">
                            <StatusBadge status={incident.status} />
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                handleIncidentClick(incident.incident_id);
                              }}
                              className="text-xs text-blue-600 hover:text-blue-800 dark:text-blue-400 dark:hover:text-blue-300"
                              title="View details & update status"
                            >
                              Edit
                            </button>
                          </div>
                        </td>
                        <td className="px-4 py-4 whitespace-nowrap text-sm text-gray-700 dark:text-gray-300">
                          {incident.assigned_to || 'Unassigned'}
                        </td>
                        <td className="px-4 py-4 whitespace-nowrap">
                          <Badge className={getAttackTypeColor(incident.attack_type)}>
                            {incident.attack_type || 'N/A'}
                          </Badge>
                        </td>
                        <td className="px-4 py-4 whitespace-nowrap">
                          <span className={`text-sm font-semibold ${getRiskColor(incident.risk_score)}`}>
                            {incident.risk_score}
                          </span>
                        </td>
                        <td className="px-4 py-4 whitespace-nowrap text-sm text-gray-700 dark:text-gray-300">
                          {(incident.classification?.tlp || 'AMBER')}/{(incident.classification?.pap || 'AMBER')}
                        </td>
                        <td className="px-4 py-4 whitespace-nowrap">
                          <Badge className={incident?.sla?.status === 'breached'
                            ? 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200'
                            : 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200'}>
                            {incident?.sla?.status || 'unknown'}
                          </Badge>
                        </td>
                        <td className="px-4 py-4 whitespace-nowrap">
                          <span className="text-sm text-gray-900 dark:text-white">
                            {incident.alert_count}
                          </span>
                        </td>
                        <td className="px-4 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-400">
                          {formatDate(incident.created_at)}
                        </td>
                        <td className="px-4 py-4 whitespace-nowrap">
                          <button
                            onClick={(e) => handleAiAnalyze(e, incident.incident_id)}
                            disabled={aiLoading === incident.incident_id}
                            className="case-toolbar-btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
                          >
                            {aiLoading === incident.incident_id ? '⟳' : '🧠'}
                          </button>
                        </td>
                      </tr>
                      {aiAnalysis[incident.incident_id] && (
                        <tr>
                          <td colSpan="13" className="px-4 py-3 bg-purple-50 dark:bg-purple-900/20 border-b border-purple-200 dark:border-purple-700">
                            <div className="flex items-start justify-between">
                              <div className="flex-1">
                                <p className="text-xs font-semibold text-purple-700 dark:text-purple-300 mb-1">🧠 AI Analysis</p>
                                <pre className="text-xs text-purple-900 dark:text-purple-100 whitespace-pre-wrap font-sans">
                                  {aiAnalysis[incident.incident_id]}
                                </pre>
                              </div>
                              <button
                                onClick={() => setAiAnalysis(prev => { const n = {...prev}; delete n[incident.incident_id]; return n; })}
                                className="ml-3 text-purple-400 hover:text-purple-600 text-xs"
                              >✕</button>
                            </div>
                          </td>
                        </tr>
                      )}
                    </React.Fragment>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Pagination */}
          {pagination.totalPages > 1 && (
            <div className="flex justify-between items-center pt-4 border-t border-gray-200 dark:border-gray-700">
              <div className="text-sm text-gray-700 dark:text-gray-300">
                Showing page {pagination.page} of {pagination.totalPages}
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => setPagination(prev => ({ ...prev, page: prev.page - 1 }))}
                  disabled={pagination.page === 1}
                  className="case-toolbar-btn disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Previous
                </button>
                <button
                  onClick={() => setPagination(prev => ({ ...prev, page: prev.page + 1 }))}
                  disabled={pagination.page === pagination.totalPages}
                  className="case-toolbar-btn disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </div>
      </Card>
    </div>
  );
};

export default Incidents;
