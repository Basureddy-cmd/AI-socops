import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { API_BASE_URL } from '../config/api';
import { 
  ArrowLeft, 
  AlertTriangle, 
  Shield, 
  Server, 
  Globe, 
  ExternalLink, 
  Hash, 
  Database, 
  Mail,
  FileText,
  Clock,
  User,
  CheckCircle,
  XCircle,
  ArrowRight
} from 'lucide-react';
import Card from '../components/Card';
import Badge from '../components/Badge';
import LoadingSpinner from '../components/LoadingSpinner';
import IOCSection from '../components/IOCSection';
import { getCurrentAnalyst } from '../utils/currentAnalyst';
import { ConfirmModal, ToastStack } from '../components/InlineDialogs';
import { SeverityBadge, WorkspaceHeader } from '../components/CaseUiPrimitives';

const AlertDetail = () => {
  const { alertId } = useParams();
  const navigate = useNavigate();
  const [alert, setAlert] = useState(null);
  const [loading, setLoading] = useState(true);
  const [staleData, setStaleData] = useState(false);
  const [showCreateIncident, setShowCreateIncident] = useState(false);
  const [incidentTitle, setIncidentTitle] = useState('');
  const [incidentDescription, setIncidentDescription] = useState('');
  const currentAnalyst = getCurrentAnalyst();
  const [toast, setToast] = useState(null);
  const [fpConfirmOpen, setFpConfirmOpen] = useState(false);

  const showToast = (message, type = 'success') => {
    setToast({ message, type });
    window.setTimeout(() => setToast(null), 4000);
  };

  const [ignoreConfirmOpen, setIgnoreConfirmOpen] = useState(false);

  useEffect(() => {
    fetchAlertDetails();
  }, [alertId]);

  // Backend-driven refresh (from Header button) without full page reload.
  useEffect(() => {
    const onBackendRefreshed = () => {
      fetchAlertDetails();
    };
    window.addEventListener('app:backend-refreshed', onBackendRefreshed);
    return () => window.removeEventListener('app:backend-refreshed', onBackendRefreshed);
  }, [alertId]);

  useEffect(() => {
    const handler = (e) => {
      if (e.defaultPrevented) return;
      const tag = (e.target?.tagName || '').toLowerCase();
      if (tag === 'input' || tag === 'textarea' || tag === 'select') return;

      if (e.key.toLowerCase() === 'i') {
        setShowCreateIncident(true);
      } else if (e.key.toLowerCase() === 'f') {
        setFpConfirmOpen(true);
      }
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [alertId, alert]);

  const fetchAlertDetails = async () => {
    setLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alertId}`);
      const data = await response.json();
      
      if (data.success) {
        setAlert(data);
        setStaleData(false);
        setIncidentTitle(`Security Incident: ${data.alert.rule_name}`);
        setIncidentDescription(`Investigation required for ${data.alert.rule_name} detected on ${data.alert.target_host}`);
      } else if (response.status === 410 && data.processed) {
        // Alert has been processed
        setAlert({
          processed: true,
          processedInfo: data.processed_info,
          alertId: alertId
        });
      } else {
        console.error('Alert not found:', data);
        setStaleData(true);
      }
    } catch (error) {
      console.error('Error fetching alert details:', error);
      setStaleData(true);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateIncident = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alertId}/promote`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: incidentTitle,
          description: incidentDescription,
          analyst: currentAnalyst
        })
      });

      if (response.ok) {
        const data = await response.json();
        showToast(`Incident ${data.incident_id} created. Opening incident workspace…`, 'success');
        window.setTimeout(() => navigate(`/incidents/${data.incident_id}`), 500);
      }
    } catch (error) {
      console.error('Error creating incident:', error);
    }
  };

  // Assign alert directly to the logged-in analyst (TheHive-style triage action).
  const runAssignToMe = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alertId}/assign`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          analyst: currentAnalyst,
          reason: 'Assigned from alert view',
        }),
      });
      const data = await response.json().catch(() => ({}));
      if (response.ok && (data.success ?? true)) {
        showToast(data.message || 'Alert assigned to you. Use Promote to Incident to create incident.');
        fetchAlertDetails();
      } else {
        showToast(data.error || data.message || 'Assignment failed', 'error');
      }
    } catch (err) {
      console.error('Assign to me error:', err);
      showToast('Assignment failed', 'error');
    }
  };

  // Ignore alert (mark as not actionable in the triage queue).
  const runMarkIgnore = async () => {
    setIgnoreConfirmOpen(false);
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alertId}/ignore`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          analyst: currentAnalyst,
          reason: 'Ignored from alert view',
        }),
      });
      const data = await response.json().catch(() => ({}));
      if (response.ok) {
        showToast(data.message || 'Alert ignored', 'success');
        window.setTimeout(() => navigate('/alerts'), 500);
      } else {
        showToast(data.error || data.message || 'Failed to ignore', 'error');
      }
    } catch (err) {
      console.error('Ignore alert error:', err);
      showToast('Failed to ignore', 'error');
    }
  };

  const runMarkFalsePositive = async () => {
    setFpConfirmOpen(false);
    try {
      console.log('Marking false positive for alert:', alertId);
      
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alertId}/false-positive`, {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json',
          'Accept': 'application/json'
        },
        body: JSON.stringify({
          analyst: currentAnalyst,
          reason: 'Marked as false positive during investigation',
          learn_pattern: true
        }),
      });

      const data = await response.json().catch(() => ({}));
      
      if (response.ok && data.success) {
        const extra = data.pattern_learned ? ' Pattern learned for future suppression.' : '';
        showToast(`False positive recorded.${extra} Pattern: ${data.pattern_id || 'N/A'}`, 'success');
        window.setTimeout(() => navigate('/alerts'), 500);
      } else {
        showToast(data.error || data.message || 'Failed to mark as false positive', 'error');
      }
    } catch (error) {
      console.error('False positive network error:', error);
      showToast(error.message || 'Network error', 'error');
    }
  };

  const getSeverityColor = (severity) => {
    switch (severity?.toLowerCase()) {
      case 'critical': return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200';
      case 'high': return 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200';
      case 'medium': return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200';
      case 'low': return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200';
      default: return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
    }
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

  if (!alert) {
    return (
      <div className="text-center py-8">
        <AlertTriangle size={48} className="mx-auto text-gray-400 mb-4" />
        <p className="text-gray-600 dark:text-gray-400">Alert not found</p>
        <button
          onClick={() => navigate('/alerts')}
          className="mt-4 case-toolbar-btn-primary"
        >
          Return to Alerts
        </button>
      </div>
    );
  }

  // Handle processed alerts
  if (alert.processed) {
    return (
      <div className="space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <button
              onClick={() => navigate('/alerts')}
              className="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition-colors"
            >
              <ArrowLeft size={20} />
            </button>
            <div>
              <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Alert Processed</h1>
              <p className="text-gray-600 dark:text-gray-400">
                Alert ID: {alert.alertId}
              </p>
            </div>
          </div>
        </div>

        {/* Processed Alert Info */}
        <Card>
          <div className="text-center py-8">
            <CheckCircle size={64} className="mx-auto text-green-500 mb-4" />
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
              Alert Has Been Processed
            </h2>
            <p className="text-gray-600 dark:text-gray-400 mb-4">
              {alert.processedInfo?.message}
            </p>
            
            <div className="bg-green-50 dark:bg-green-900/20 p-4 rounded-lg border border-green-200 dark:border-green-800 max-w-md mx-auto">
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="font-medium text-green-700 dark:text-green-300">Action:</span>
                  <span className="text-green-900 dark:text-green-100 capitalize">
                    {alert.processedInfo?.action?.replace('_', ' ')}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="font-medium text-green-700 dark:text-green-300">Processed by:</span>
                  <span className="text-green-900 dark:text-green-100">
                    {alert.processedInfo?.processed_by}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="font-medium text-green-700 dark:text-green-300">Processed at:</span>
                  <span className="text-green-900 dark:text-green-100">
                    {alert.processedInfo?.processed_at ? 
                      new Date(alert.processedInfo.processed_at).toLocaleString() : 
                      'Unknown'
                    }
                  </span>
                </div>
              </div>
            </div>

            <div className="mt-6 flex gap-3 justify-center">
              <button
                onClick={() => navigate('/alerts')}
                className="case-toolbar-btn-primary"
              >
                Return to Alert Triage
              </button>
              {alert.processedInfo?.action === 'promoted_to_incident' && (
                <button
                  onClick={() => navigate('/incidents')}
                  className="case-toolbar-btn-success"
                >
                  View Incidents
                </button>
              )}
            </div>
          </div>
        </Card>
      </div>
    );
  }

  const alertRawLog = alert?.alert?.full_log
    || alert?.alert?.raw_log
    || JSON.stringify(alert?.alert?.data || {}, null, 2)
    || JSON.stringify(alert?.alert || {}, null, 2)
    || 'Raw log not available for this alert.';

  return (
    <div className="space-y-4">
      {staleData && (
        <Card compact bodyClassName="border border-amber-300 dark:border-amber-700">
          <p className="text-xs text-amber-700 dark:text-amber-300">
            Backend reconnecting. Showing last available alert snapshot.
          </p>
        </Card>
      )}
      <WorkspaceHeader
        title={`Alert - ${alert.alert.alert_id}`}
        subtitle="TheHive-style analyst view (triage actions)"
        right={(
          <>
            <button onClick={() => navigate('/alerts')} className="case-toolbar-btn">Back</button>
            {!alert.alert.incident_id && (
              <button onClick={() => setShowCreateIncident(true)} className="case-toolbar-btn-success"><ArrowRight size={14} />Promote to Incident</button>
            )}
            <button onClick={() => runAssignToMe()} className="case-toolbar-btn-primary">
              <User size={14} />
              Assign to me
            </button>
            <button onClick={() => setFpConfirmOpen(true)} className="case-toolbar-btn-warning"><XCircle size={16} />Mark False Positive</button>
            <button onClick={() => setIgnoreConfirmOpen(true)} className="case-toolbar-btn-neutral">
              <XCircle size={16} />Ignore
            </button>
          </>
        )}
      />
      <div className="text-xs text-gray-500 dark:text-gray-400 -mt-3">
        Shortcuts: <span className="font-medium">I</span> Promote • <span className="font-medium">F</span> False Positive
      </div>

      {/* Alert Overview */}
      <Card compact>
        <div className="flex items-start justify-between mb-2">
          <div>
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-1">
              {alert.alert.rule_name}
            </h2>
            {alert.alert.rule?.id && (
              <p className="text-xs text-gray-500 dark:text-gray-400 mb-1 font-mono">
                Rule ID: {alert.alert.rule.id}
              </p>
            )}
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">
              {alert.alert.description}
            </p>
            <div className="flex items-center gap-3">
              <SeverityBadge severity={alert.alert.severity} />
              {alert?.alert?.active_response_status?.action && (
                <span
                  className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium border ${
                    alert.alert.active_response_status.action === 'blocked'
                      ? 'border-red-300 bg-red-50 text-red-800 dark:border-red-800/60 dark:bg-red-950/30 dark:text-red-200'
                      : alert.alert.active_response_status.action === 'unblocked'
                      ? 'border-emerald-300 bg-emerald-50 text-emerald-800 dark:border-emerald-800/60 dark:bg-emerald-950/30 dark:text-emerald-200'
                      : 'border-gray-300 bg-gray-50 text-gray-700 dark:border-gray-700 dark:bg-gray-900/30 dark:text-gray-200'
                  }`}
                  title={[
                    alert.alert.active_response_status.tool ? `tool: ${alert.alert.active_response_status.tool}` : null,
                    alert.alert.active_response_status.timestamp ? `time: ${alert.alert.active_response_status.timestamp}` : null,
                    alert.alert.active_response_status.source_ip ? `ip: ${alert.alert.active_response_status.source_ip}` : null,
                  ].filter(Boolean).join(' • ')}
                >
                  {alert.alert.active_response_status.action === 'blocked'
                    ? 'Host blocked'
                    : alert.alert.active_response_status.action === 'unblocked'
                    ? 'Src unblocked'
                    : 'Active response'}
                </span>
              )}
              <span className="text-xs text-gray-500 dark:text-gray-400">
                <Clock size={14} className="inline mr-1" />
                {formatDate(alert.alert.timestamp)}
              </span>
            </div>
          </div>
        </div>

        {alert.alert.incident_id && (
          <div className="mb-3 text-xs text-blue-700 dark:text-blue-300">
            Linked incident: {alert.alert.incident_id}
          </div>
        )}

        {/* Alert Details Grid */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-3">
          <div>
            <span className="text-xs text-gray-500 dark:text-gray-400">Rule ID</span>
            <p className="font-mono text-sm text-gray-900 dark:text-white">{alert.alert.rule_id}</p>
          </div>
          <div>
            <span className="text-xs text-gray-500 dark:text-gray-400">Rule Level</span>
            <p className="text-sm text-gray-900 dark:text-white">{alert.alert.rule_level}</p>
          </div>
          <div>
            <span className="text-xs text-gray-500 dark:text-gray-400">Source IP</span>
            <p className="font-mono text-sm text-gray-900 dark:text-white">{alert.alert.source_ip || 'N/A'}</p>
          </div>
          <div>
            <span className="text-xs text-gray-500 dark:text-gray-400">Target Host</span>
            <p className="text-sm text-gray-900 dark:text-white">{alert.alert.target_host || 'N/A'}</p>
          </div>
          <div>
            <span className="text-xs text-gray-500 dark:text-gray-400">Agent ID</span>
            <p className="font-mono text-sm text-gray-900 dark:text-white">{alert.alert.agent_id || 'N/A'}</p>
          </div>
          <div>
            <span className="text-xs text-gray-500 dark:text-gray-400">Location</span>
            <p className="text-sm text-gray-900 dark:text-white">{alert.alert.location || 'N/A'}</p>
          </div>
          <div>
            <span className="text-xs text-gray-500 dark:text-gray-400">Decoder</span>
            <p className="text-sm text-gray-900 dark:text-white">{alert.alert.decoder || 'N/A'}</p>
          </div>
          <div>
            <span className="text-xs text-gray-500 dark:text-gray-400">Rule Groups</span>
            <div className="flex flex-wrap gap-1 mt-1">
              {alert.alert.rule_groups?.map((group, idx) => (
                <Badge key={idx} variant="outline" size="sm">{group}</Badge>
              ))}
            </div>
          </div>
        </div>

        {/* MITRE ATT&CK Information */}
        {(alert.alert.mitre_tactics?.length > 0 || alert.alert.mitre_techniques?.length > 0) && (
          <div className="border-t border-gray-200 dark:border-gray-700 pt-2">
            <h3 className="font-semibold text-gray-900 dark:text-white mb-3 flex items-center gap-2">
              <Shield size={16} />
              MITRE ATT&CK Mapping
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {alert.alert.mitre_tactics?.length > 0 && (
                <div>
                  <span className="text-sm font-medium text-gray-700 dark:text-gray-300">Tactics</span>
                  <div className="flex flex-wrap gap-1 mt-1">
                    {alert.alert.mitre_tactics.map((tactic, idx) => (
                      <Badge key={idx} className="bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200">
                        {tactic}
                      </Badge>
                    ))}
                  </div>
                </div>
              )}
              {alert.alert.mitre_techniques?.length > 0 && (
                <div>
                  <span className="text-sm font-medium text-gray-700 dark:text-gray-300">Techniques</span>
                  <div className="flex flex-wrap gap-1 mt-1">
                    {alert.alert.mitre_techniques.map((technique, idx) => (
                      <Badge key={idx} className="bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200">
                        {technique}
                      </Badge>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </Card>

      {/* Enhanced IOC Section */}
      <IOCSection
        compact
        alert={alert.alert} 
        onPivotSearch={(type, value) => {
          // Navigate to alerts page with IOC filter
          navigate(`/alerts?${type}=${encodeURIComponent(value)}`);
        }}
      />

      <Card compact>
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold text-gray-900 dark:text-white">Evidence (Raw Log + Normalized)</h3>
        </div>
        <div className="mt-3 space-y-3">
          <div>
            <h4 className="text-sm font-medium text-gray-800 dark:text-gray-200 mb-2">Raw Log Data</h4>
            <div className="bg-gray-100 dark:bg-gray-900 p-3 rounded-sm">
              {alertRawLog && alertRawLog !== 'Raw log not available for this alert.' ? (
                <pre className="text-xs overflow-x-auto text-gray-800 dark:text-gray-200 whitespace-pre-wrap">
                  {alertRawLog}
                </pre>
              ) : (
                <div className="text-xs text-gray-500 dark:text-gray-400">
                  <p>Raw log not available. Showing alert structure instead:</p>
                  <pre className="mt-2 text-xs overflow-x-auto whitespace-pre-wrap">
                    {JSON.stringify(alert?.alert || {}, null, 2)}
                  </pre>
                </div>
              )}
            </div>
          </div>
          {alert.alert.data && Object.keys(alert.alert.data).length > 0 && (
            <div className="bg-blue-50 dark:bg-blue-900/20 p-3 rounded-sm">
              <h4 className="text-sm font-medium text-blue-900 dark:text-blue-100 mb-2">Alert Data Fields</h4>
              <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                {Object.entries(alert.alert.data).map(([key, value]) => (
                  <div key={key}>
                    <span className="text-xs font-medium text-blue-700 dark:text-blue-300">{key}:</span>
                    <p className="text-blue-900 dark:text-blue-100 font-mono text-xs">
                      {value !== null && value !== undefined && value !== '' ? String(value) : <span className="text-gray-400">N/A</span>}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </Card>

      {/* Create Incident Modal */}
      {showCreateIncident && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
          <div className="bg-white dark:bg-gray-800 rounded-sm p-4 w-full max-w-lg border border-gray-200 dark:border-gray-700 shadow-xl">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Create Security Incident
            </h3>
            
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Incident Title
                </label>
                <input
                  type="text"
                  value={incidentTitle}
                  onChange={(e) => setIncidentTitle(e.target.value)}
                  className="w-full case-filter-control h-8"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Description
                </label>
                <textarea
                  value={incidentDescription}
                  onChange={(e) => setIncidentDescription(e.target.value)}
                  rows={3}
                  className="w-full case-filter-control h-auto py-2"
                />
              </div>
            </div>
            
            <div className="flex gap-3 mt-6">
              <button
                onClick={handleCreateIncident}
                className="flex-1 case-toolbar-btn-success"
              >
                Promote to Incident
              </button>
              <button
                onClick={() => setShowCreateIncident(false)}
                className="flex-1 case-toolbar-btn justify-center min-h-[32px]"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
      <ConfirmModal
        open={fpConfirmOpen}
        title="Mark as false positive"
        message="This alert will be marked processed and may leave the triage queue. Continue?"
        confirmLabel="Mark false positive"
        cancelLabel="Cancel"
        danger
        onCancel={() => setFpConfirmOpen(false)}
        onConfirm={runMarkFalsePositive}
      />
      <ConfirmModal
        open={ignoreConfirmOpen}
        title="Ignore alert"
        message="This alert will be ignored and marked as not actionable."
        confirmLabel="Ignore"
        cancelLabel="Cancel"
        danger
        onCancel={() => setIgnoreConfirmOpen(false)}
        onConfirm={runMarkIgnore}
      />
      <ToastStack toast={toast} />
    </div>
  );
};

export default AlertDetail;