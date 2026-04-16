import { API_BASE_URL } from '../config/api';
import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, User, Clock, AlertTriangle, FileText, Play, Shield, Server, Globe, ExternalLink, Hash, Cpu, Database, Mail } from 'lucide-react';
import Card from '../components/Card';
import Badge from '../components/Badge';
import LoadingSpinner from '../components/LoadingSpinner';
import IOCSection from '../components/IOCSection';
import { getCurrentAnalyst } from '../utils/currentAnalyst';
import { ConfirmModal, ToastStack } from '../components/InlineDialogs';
import { SeverityBadge, StatusBadge, WorkspaceHeader } from '../components/CaseUiPrimitives';

// Utility function for date formatting
const formatDate = (dateString) => {
  if (!dateString) return 'N/A';
  try {
    const date = new Date(dateString);
    return date.toLocaleString();
  } catch (error) {
    return 'Invalid Date';
  }
};

const IncidentDetail = () => {
  const { incidentId } = useParams();
  const navigate = useNavigate();
  const [incident, setIncident] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [campaign, setCampaign] = useState(null);
  const [playbooks, setPlaybooks] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState('details');
  const [alertDetails, setAlertDetails] = useState({});
  const [threatIntel, setThreatIntel] = useState({});
  const [hostContext, setHostContext] = useState({});
  const [attackTimeline, setAttackTimeline] = useState([]);
  const [aiAnalysis, setAiAnalysis] = useState(null);
  const [aiLoading, setAiLoading] = useState(false);
  const [expandedAlert, setExpandedAlert] = useState(null);
  const [selectedPlaybook, setSelectedPlaybook] = useState(null);
  const [analysts, setAnalysts] = useState([]);
  const [tlp, setTlp] = useState('AMBER');
  const [pap, setPap] = useState('AMBER');
  const currentAnalyst = getCurrentAnalyst();
  const [toast, setToast] = useState(null);
  const [staleData, setStaleData] = useState(false);
  const [incidentFpOpen, setIncidentFpOpen] = useState(false);
  const [statusChangeModal, setStatusChangeModal] = useState({ open: false, targetStatus: '', reason: '' });

  const showToast = (message, type = 'success') => {
    setToast({ message, type });
    window.setTimeout(() => setToast(null), 4000);
  };

  // Form states
  const [assignTo, setAssignTo] = useState('');
  const [newNote, setNewNote] = useState('');
  const [newTag, setNewTag] = useState('');
  const [newTask, setNewTask] = useState('');
  const [tasks, setTasks] = useState([]);
  useEffect(() => {
    fetchIncidentDetails();
    fetchPlaybooks();
    fetchAlerts();
    fetchAttackTimeline();
    fetchAnalysts();
    fetchTasks();
  }, [incidentId]);

  // Backend-driven refresh (from Header button) without full page reload.
  useEffect(() => {
    const onBackendRefreshed = () => {
      fetchIncidentDetails(false);
      fetchPlaybooks();
      fetchAlerts();
      fetchAttackTimeline();
      fetchAnalysts();
    };
    window.addEventListener('app:backend-refreshed', onBackendRefreshed);
    return () => window.removeEventListener('app:backend-refreshed', onBackendRefreshed);
  }, [incidentId]);

  // Run threat intel and host context only after incident is loaded
  useEffect(() => {
    if (incident) {
      fetchThreatIntelligence();
    }
  }, [incident]);

  const fetchIncidentDetails = async (showLoader = true) => {
    try {
      if (showLoader) setLoading(true);
      setError(null);
      const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}`);
      const data = await response.json();

      if (!response.ok || !data?.success) {
        // Keep last good snapshot to avoid "page refresh" feel during backend restarts.
        setStaleData(true);
        setError(data?.error || `Failed to load incident (${response.status})`);
        return;
      }

      if (data.success) {
        setIncident(data.incident);
        // Backend includes timeline inside incident payload.
        setTimeline(data.incident?.timeline || data.timeline || []);
        setStaleData(false);
        setTlp(data.incident?.classification?.tlp || 'AMBER');
        setPap(data.incident?.classification?.pap || 'AMBER');
        
        // Fetch campaign data if available
        if (data.incident.attack_fingerprint) {
          fetchCampaignData(data.incident.attack_fingerprint);
        }
      }
    } catch (err) {
      console.error('Error fetching incident:', err);
      setStaleData(true);
      setError('Failed to load incident details');
    } finally {
      if (showLoader) setLoading(false);
    }
  };

  const fetchCampaignData = async (fingerprint) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/campaigns/${fingerprint}`);
      const data = await response.json();
      if (data.success) {
        setCampaign(data.campaign);
      }
    } catch (err) {
      console.error('Error fetching campaign:', err);
    }
  };

  const fetchPlaybooks = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/playbooks`);
      if (!response.ok) {
        setPlaybooks([]);
        return;
      }
      const data = await response.json();
      if (data.success) {
        setPlaybooks(data.playbooks || []);
      } else {
        setPlaybooks([]);
      }
    } catch (err) {
      console.error('Error fetching playbooks:', err);
      setPlaybooks([]);
    }
  };

  const fetchAlerts = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/incident/${incidentId}`);
      if (!response.ok) {
        setStaleData(true);
        return;
      }
      const data = await response.json();
      if (data.success) {
        setAlerts(data.alerts || []);
        setStaleData(false);
      } else {
        setStaleData(true);
      }
    } catch (err) {
      console.error('Error fetching alerts:', err);
      setStaleData(true);
    }
  };

  const fetchAnalysts = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/analyst-workload/analysts`);
      const data = await response.json();
      if (data.success) {
        setAnalysts(data.analysts || []);
      } else {
        setAnalysts([]);
      }
    } catch (err) {
      console.error('Error fetching analysts:', err);
      setAnalysts([]);
    }
  };

  const fallbackAnalysts = [
    { id: 'analyst1', name: 'Nanda kumar', email: 'nanda.kumar@fidelistech.com', level: 'L1' },
    { id: 'analyst2', name: 'Chetan Naik', email: 'chetan.n@fidelistech.com', level: 'L2' },
    { id: 'analyst3', name: 'Basavara Halli', email: 'basavaraj.h@fidelistech.com', level: 'L3' },
  ];

  const analystOptions = (analysts && analysts.length > 0) ? analysts : fallbackAnalysts;
  const extractIpsFromText = (text) => {
    if (!text) return [];
    const matches = String(text).match(/\b(?:\d{1,3}\.){3}\d{1,3}\b/g) || [];
    return [...new Set(matches)];
  };
  const sourceIps = Array.from(new Set((alerts || []).flatMap((a) => {
    if (a?.source_ip) return [a.source_ip];
    return extractIpsFromText(a?.raw_log || '');
  }).filter(Boolean)));
  const destinationIps = Array.from(new Set((alerts || []).map((a) => a.destination_ip).filter(Boolean)));
  const targetHosts = Array.from(new Set((alerts || []).map((a) => a.target_host).filter(Boolean)));
  const aiNotes = ((incident?.notes || []).filter((n) =>
    String(n.note || '').toLowerCase().includes('[ai analysis]')
  ));

  const iocSnapshot = (() => {
    const t = Array.isArray(timeline) ? timeline : [];
    const snap = [...t].reverse().find((e) => e?.event_type === 'ioc_intel_snapshot' && e?.details?.ioc_results);
    return snap || null;
  })();

  const incidentThreatIntel = iocSnapshot?.details?.ioc_results || null;
  const selectedExpandedAlert = (alerts || []).find((a) => a.alert_id === expandedAlert) || null;
  const selectedExpandedAlertLog = selectedExpandedAlert?.raw_log
    || selectedExpandedAlert?.full_log
    || selectedExpandedAlert?.description
    || 'Raw log not available for this alert.';
  const attackEvents = (attackTimeline && attackTimeline.length > 0)
    ? attackTimeline
    : (alerts || []).map((a) => ({
        event_type: a.rule_name || 'alert_event',
        description: a.rule_name || 'Alert event',
        actor: a.assigned_to || 'system',
        timestamp: a.timestamp,
        details: { source_ip: a.source_ip, target_host: a.target_host, severity: a.severity },
      }));

  const allowedStatusTransitions = {
    New: ['Investigating', 'FalsePositive'],
    Investigating: ['Containment', 'FalsePositive'],
    Containment: ['Resolved', 'FalsePositive'],
    Resolved: ['Closed'],
    FalsePositive: ['Closed'],
    Closed: [],
  };
  const visibleStatusTargets = [incident?.status, ...(allowedStatusTransitions[incident?.status] || [])].filter(Boolean);

  const handleAssign = async () => {
    if (!assignTo.trim()) return;
    
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/assign`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ analyst: assignTo })
      });
      
      if (response.ok) {
        setAssignTo('');
        fetchIncidentDetails();
      }
    } catch (err) {
      console.error('Error assigning incident:', err);
    }
  };

  const handleStatusChange = async (newStatus, reason = '') => {
    if (incident?.status === 'New' && newStatus === 'Investigating' && !String(incident?.assigned_to || '').trim()) {
      showToast('Assign a lead first before moving to Investigating', 'error');
      return;
    }
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/status`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: newStatus, analyst: currentAnalyst, reason })
      });

      if (response.ok) {
        fetchIncidentDetails();
        showToast(`Status updated to ${newStatus}`);
      } else {
        const data = await response.json().catch(() => ({}));
        showToast(data?.error || data?.message || 'Failed to update status', 'error');
      }
    } catch (err) {
      console.error('Error updating status:', err);
      showToast('Failed to update status', 'error');
    }
  };

  const openStatusChangeModal = (targetStatus) => {
    setStatusChangeModal({ open: true, targetStatus, reason: '' });
  };

  const submitStatusChange = async () => {
    const mustReason = ['Containment', 'Resolved', 'Closed'].includes(statusChangeModal.targetStatus);
    const reason = (statusChangeModal.reason || '').trim();
    if (mustReason && !reason) {
      showToast(`Reason is required for ${statusChangeModal.targetStatus}`, 'error');
      return;
    }
    const target = statusChangeModal.targetStatus;
    setStatusChangeModal({ open: false, targetStatus: '', reason: '' });
    await handleStatusChange(target, reason);
  };

  const fetchTasks = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/tasks`);
      if (!response.ok) {
        setTasks([]);
        return;
      }
      const data = await response.json();
      if (data.success) {
        setTasks(data.tasks || []);
      } else {
        setTasks([]);
      }
    } catch (err) {
      console.error('Error fetching tasks:', err);
      setTasks([]);
    }
  };

  const handleAddTask = async () => {
    if (!newTask.trim()) return;
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/tasks`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: newTask,
          owner: incident?.assigned_to || null,
          analyst: currentAnalyst
        })
      });
      if (response.ok) {
        setNewTask('');
        fetchTasks();
      }
    } catch (err) {
      console.error('Error adding task:', err);
    }
  };

  const handleUpdateTaskStatus = async (taskId, status) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/tasks/${taskId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status, analyst: currentAnalyst })
      });
      if (response.ok) fetchTasks();
    } catch (err) {
      console.error('Error updating task:', err);
    }
  };

  const handleSaveClassification = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/classification`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tlp, pap, analyst: currentAnalyst })
      });
      if (response.ok) fetchIncidentDetails();
    } catch (err) {
      console.error('Error updating classification:', err);
    }
  };

  // New SOC Investigation Functions
  const fetchThreatIntelligence = async () => {
    try {
      if (!sourceIps.length) return;
      const threatData = {};
      
      for (const ip of sourceIps) {
        const response = await fetch(`${API_BASE_URL}/api/threat-intelligence/${encodeURIComponent(ip.trim())}?type=ip&priority=high`);
        if (response.ok) {
          const data = await response.json();
          threatData[ip.trim()] = data?.data || data;
        }
      }
      
      setThreatIntel(threatData);
    } catch (err) {
      console.error('Error fetching threat intelligence:', err);
    }
  };

  const fetchAttackTimeline = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/attack-timeline`);
      if (!response.ok) {
        setAttackTimeline([]);
        return;
      }
      const data = await response.json();
      if (data.success) {
        setAttackTimeline(data.timeline || []);
      } else {
        setAttackTimeline([]);
      }
    } catch (err) {
      console.error('Error fetching attack timeline:', err);
      setAttackTimeline([]);
    }
  };

  const fetchAlertDetails = async (alertId) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alertId}/details`);
      if (response.ok) {
        const data = await response.json();
        setAlertDetails(prev => ({
          ...prev,
          [alertId]: data
        }));
      }
    } catch (err) {
      console.error('Error fetching alert details:', err);
    }
  };

  const handleResponseAction = async (action, target) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/response`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action, target })
      });
      
      if (response.ok) {
        const result = await response.json();
        showToast(`Response action "${action}": ${result.message}`, 'success');
        fetchIncidentDetails(); // Refresh incident data
      }
    } catch (err) {
      console.error('Error executing response action:', err);
      showToast('Failed to execute response action', 'error');
    }
  };

  const handleAiAnalysis = async () => {
    setAiLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      });
      const data = await response.json();
      if (data.success) {
        setAiAnalysis(data.analysis);
        // Refresh incident details to get the new timeline entry
        fetchIncidentDetails();
      } else {
        setAiAnalysis('AI analysis failed');
      }
    } catch (err) {
      console.error('Error performing AI analysis:', err);
      setAiAnalysis('AI service unavailable');
    } finally {
      setAiLoading(false);
    }
  };

  const handleAddNote = async () => {
    if (!newNote.trim()) return;
    
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/notes`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ note: newNote, analyst: currentAnalyst })
      });
      
      if (response.ok) {
        setNewNote('');
        fetchIncidentDetails();
      }
    } catch (err) {
      console.error('Error adding note:', err);
    }
  };

  const handleAddTag = async () => {
    if (!newTag.trim()) return;
    
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/tags`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tag: newTag })
      });
      
      if (response.ok) {
        setNewTag('');
        fetchIncidentDetails();
      }
    } catch (err) {
      console.error('Error adding tag:', err);
    }
  };

  const handleExecutePlaybook = async (playbookId) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/playbooks/execute`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ playbook_id: playbookId })
      });
      
      if (response.ok) {
        fetchIncidentDetails();
        setSelectedPlaybook(null);
      }
    } catch (err) {
      console.error('Error executing playbook:', err);
    }
  };

  const handleEscalate = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/escalate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: 'Manual escalation from UI', analyst: currentAnalyst })
      });
      
      if (response.ok) {
        fetchIncidentDetails();
      }
    } catch (err) {
      console.error('Error escalating incident:', err);
    }
  };

  const runIncidentMarkFalsePositive = async () => {
    setIncidentFpOpen(false);
    try {
      const response = await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/mark-false-positive`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: 'Marked from UI', analyst: currentAnalyst })
      });
      
      if (response.ok) {
        showToast('Incident marked as false positive', 'success');
        fetchIncidentDetails();
      } else {
        showToast('Could not mark incident as false positive', 'error');
      }
    } catch (err) {
      console.error('Error marking false positive:', err);
      showToast('Error marking false positive', 'error');
    }
  };

  // Individual Alert Management Functions
  const handleAssignAlert = async (alertId, analyst) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alertId}/assign`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          analyst: analyst,
          reason: 'Assigned from incident investigation'
        })
      });
      
      if (response.ok) {
        fetchAlerts(); // Refresh alerts
        showToast(`Alert ${alertId} assigned to ${analyst}`, 'success');
      }
    } catch (err) {
      console.error('Error assigning alert:', err);
      showToast('Failed to assign alert', 'error');
    }
  };

  const handleUpdateAlertStatus = async (alertId, status) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alertId}/status`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          status: status,
          analyst: currentAnalyst,
          notes: `Status updated to ${status} from incident investigation`
        })
      });
      
      if (response.ok) {
        fetchAlerts(); // Refresh alerts
        showToast(`Alert ${alertId} status: ${status}`, 'success');
      }
    } catch (err) {
      console.error('Error updating alert status:', err);
      showToast('Failed to update alert status', 'error');
    }
  };

  const handleAddAlertNote = async (alertId, note) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alertId}/notes`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          analyst: currentAnalyst,
          note: note,
          note_type: 'investigation'
        })
      });
      
      if (response.ok) {
        showToast('Investigation note added', 'success');
      }
    } catch (err) {
      console.error('Error adding alert note:', err);
      showToast('Failed to add investigation note', 'error');
    }
  };

  const getSeverityColor = (severity) => {
    const colors = {
      Critical: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200',
      High: 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200',
      Medium: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200',
      Low: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200'
    };
    return colors[severity] || 'bg-gray-100 text-gray-800';
  };

  const getStatusColor = (status) => {
    const colors = {
      New: 'bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200',
      Investigating: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200',
      Containment: 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200',
      Resolved: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
      FalsePositive: 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-200',
      Closed: 'bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400'
    };
    return colors[status] || 'bg-gray-100 text-gray-800';
  };

  const getIncidentStatusActionClass = (status) => {
    switch (status) {
      case 'New':
        return 'case-toolbar-btn-purple';
      case 'Investigating':
        return 'case-toolbar-btn-primary';
      case 'Containment':
        return 'case-toolbar-btn-warning';
      case 'Resolved':
        return 'case-toolbar-btn-success';
      case 'Closed':
        return 'case-toolbar-btn-neutral';
      default:
        return 'case-toolbar-btn-primary';
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner />
      </div>
    );
  }

  if (error || !incident) {
    return (
      <div className="space-y-6">
        <button
          onClick={() => navigate('/incidents')}
          className="flex items-center gap-2 text-blue-600 dark:text-blue-400 hover:underline"
        >
          <ArrowLeft size={20} />
          Back to Incidents
        </button>
        <Card>
          <div className="text-center py-12">
            <p className="text-red-600 dark:text-red-400">{error || 'Incident not found'}</p>
          </div>
        </Card>
      </div>
    );
  }

  const tabLabels = {
    details: 'Case Overview',
    alerts: 'Alert Evidence',
    timeline: 'Timeline',
    ai: 'AI Analysis',
    playbooks: 'Playbooks',
    campaign: 'Campaign',
  };

  return (
    <div className="space-y-6">
      {staleData && (
        <Card compact bodyClassName="border border-amber-300 dark:border-amber-700">
          <p className="text-xs text-amber-700 dark:text-amber-300">
            Backend reconnecting. Showing last available incident snapshot.
          </p>
        </Card>
      )}
      <WorkspaceHeader
        title={`${incident.incident_id} - ${incident.title}`}
        subtitle="Case workspace aligned to TheHive 4 flow"
        right={(
          <>
            <Badge className="bg-indigo-100 text-indigo-800 dark:bg-indigo-900 dark:text-indigo-200" size="sm">
              Assigned: {incident.assigned_to || 'Unassigned'}
            </Badge>
            <button onClick={() => navigate('/incidents')} className="case-toolbar-btn">Back</button>
            <button onClick={handleEscalate} className="case-toolbar-btn-warning">Escalate</button>
            <button onClick={() => setIncidentFpOpen(true)} className="case-toolbar-btn-neutral">Mark False Positive</button>
          </>
        )}
      />

      <Card compact>
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1.7fr)_minmax(280px,1fr)]">
          <div>
            <p className="text-xs uppercase tracking-[0.2em] text-gray-500 dark:text-gray-400">Case Summary</p>
            <h3 className="mt-1 text-lg font-semibold text-gray-900 dark:text-white">
              {incident.attack_type?.replaceAll('_', ' ') || 'Correlated incident'} across {targetHosts.length || 1} target scope
            </h3>
            <p className="mt-1 text-sm text-gray-600 dark:text-gray-400">
              Use this page as the case board for investigation ownership, evidence review, workflow progression, and AI-assisted analysis.
            </p>
          </div>
          <div className="grid grid-cols-2 gap-2 text-sm">
            <div className="rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 dark:border-gray-700 dark:bg-gray-800/80">
              <p className="text-xs text-gray-500 dark:text-gray-400">Lead Investigator</p>
              <p className="mt-1 font-semibold text-gray-900 dark:text-white">{incident.assigned_to || 'Unassigned'}</p>
            </div>
            <div className="rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 dark:border-gray-700 dark:bg-gray-800/80">
              <p className="text-xs text-gray-500 dark:text-gray-400">Workflow Step</p>
              <p className="mt-1 font-semibold text-gray-900 dark:text-white">{incident.status}</p>
            </div>
            <div className="rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 dark:border-gray-700 dark:bg-gray-800/80">
              <p className="text-xs text-gray-500 dark:text-gray-400">Confidence</p>
              <p className="mt-1 font-semibold text-gray-900 dark:text-white">{incident.confidence_score}%</p>
            </div>
            <div className="rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 dark:border-gray-700 dark:bg-gray-800/80">
              <p className="text-xs text-gray-500 dark:text-gray-400">Alert Window</p>
              <p className="mt-1 font-semibold text-gray-900 dark:text-white">{incident.alert_count} linked alerts</p>
            </div>
          </div>
        </div>
      </Card>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-7 gap-4">
        <Card>
          <div className="text-center">
            <p className="text-sm text-gray-600 dark:text-gray-400">Severity</p>
            <div className="mt-2"><SeverityBadge severity={incident.severity} /></div>
          </div>
        </Card>
        <Card>
          <div className="text-center">
            <p className="text-sm text-gray-600 dark:text-gray-400">Priority</p>
            <Badge className={`mt-2 ${getSeverityColor(incident.priority)}`}>
              {incident.priority}
            </Badge>
          </div>
        </Card>
        <Card>
          <div className="text-center">
            <p className="text-sm text-gray-600 dark:text-gray-400">Status</p>
            <div className="mt-2"><StatusBadge status={incident.status} /></div>
          </div>
        </Card>
        <Card>
          <div className="text-center">
            <p className="text-sm text-gray-600 dark:text-gray-400">Risk Score</p>
            <p className="text-2xl font-bold text-red-600 dark:text-red-400 mt-2">
              {incident.risk_score}
            </p>
          </div>
        </Card>
        <Card>
          <div className="text-center">
            <p className="text-sm text-gray-600 dark:text-gray-400">Alerts</p>
            <p className="text-2xl font-bold text-gray-900 dark:text-white mt-2">
              {incident.alert_count}
            </p>
          </div>
        </Card>
        <Card>
          <div className="text-center">
            <p className="text-sm text-gray-600 dark:text-gray-400">TLP/PAP</p>
            <p className="text-lg font-bold text-gray-900 dark:text-white mt-2">
              {(incident.classification?.tlp || 'AMBER')}/{(incident.classification?.pap || 'AMBER')}
            </p>
          </div>
        </Card>
        <Card>
          <div className="text-center">
            <p className="text-sm text-gray-600 dark:text-gray-400">SLA</p>
            <p className={`text-lg font-bold mt-2 ${
              incident?.sla?.status === 'breached'
                ? 'text-red-600 dark:text-red-400'
                : 'text-green-600 dark:text-green-400'
            }`}>
              {incident?.sla?.status || 'unknown'}
            </p>
          </div>
        </Card>
      </div>

      {/* Tabs */}
      <div className="border-b border-gray-200 dark:border-gray-700">
        <nav className="flex flex-wrap gap-2">
          {['details', 'alerts', 'timeline', 'ai', 'playbooks', 'campaign'].map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`case-workspace-tab ${
                activeTab === tab
                  ? 'case-workspace-tab-active'
                  : ''
              }`}
            >
              {tabLabels[tab] || tab}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab Content */}
      {activeTab === 'details' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Incident Details */}
            <Card>
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Incident Details
            </h3>
            <div className="space-y-4">
              {/* Basic Information */}
              <div className="border-b border-gray-200 dark:border-gray-700 pb-3">
                <h4 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">Basic Information</h4>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">Attack Type</p>
                    <p className="text-gray-900 dark:text-white font-medium">{incident.attack_type}</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">Confidence Score</p>
                    <p className="text-gray-900 dark:text-white font-medium">{incident.confidence_score}%</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">Created</p>
                    <p className="text-gray-900 dark:text-white">{formatDate(incident.created_at)}</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">Last Updated</p>
                    <p className="text-gray-900 dark:text-white">{formatDate(incident.updated_at)}</p>
                  </div>
                </div>
              </div>

              {/* Alert Information */}
              <div className="border-b border-gray-200 dark:border-gray-700 pb-3">
                <h4 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">Alert Information</h4>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">First Alert</p>
                    <p className="text-gray-900 dark:text-white">{formatDate(incident.first_alert_at)}</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">Last Alert</p>
                    <p className="text-gray-900 dark:text-white">{formatDate(incident.last_alert_at)}</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">Alert Count</p>
                    <p className="text-gray-900 dark:text-white font-medium">{incident.alert_count}</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">Escalation Count</p>
                    <p className="text-gray-900 dark:text-white font-medium">{incident.escalation_count}</p>
                  </div>
                </div>
              </div>

              {/* Assignment & Management */}
              <div className="border-b border-gray-200 dark:border-gray-700 pb-3">
                <h4 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">Assignment & Management</h4>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">Assigned To</p>
                    <p className="text-gray-900 dark:text-white">{incident.assigned_to || 'Unassigned'}</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">Last Escalated</p>
                    <p className="text-gray-900 dark:text-white">{incident.last_escalated_at ? formatDate(incident.last_escalated_at) : 'Never'}</p>
                  </div>
                </div>
              </div>

              {/* Network Context */}
              <div className="border-b border-gray-200 dark:border-gray-700 pb-3">
                <h4 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">Source & Destination</h4>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">Source IPs</p>
                    <p className="text-gray-900 dark:text-white break-words">{sourceIps.length ? sourceIps.join(', ') : 'N/A'}</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">Destination IPs</p>
                    <p className="text-gray-900 dark:text-white break-words">{destinationIps.length ? destinationIps.join(', ') : 'N/A'}</p>
                  </div>
                  <div className="col-span-2">
                    <p className="text-sm text-gray-600 dark:text-gray-400">Destination Hosts</p>
                    <p className="text-gray-900 dark:text-white break-words">{targetHosts.length ? targetHosts.join(', ') : 'N/A'}</p>
                  </div>
                </div>
              </div>

              {/* MITRE ATT&CK Information */}
              {(incident.mitre_techniques?.length > 0 || incident.mitre_tactics?.length > 0) && (
                <div className="border-b border-gray-200 dark:border-gray-700 pb-3">
                  <h4 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">MITRE ATT&CK</h4>
                  <div className="space-y-2">
                    {incident.mitre_tactics?.length > 0 && (
                      <div>
                        <p className="text-sm text-gray-600 dark:text-gray-400">Tactics</p>
                        <div className="flex flex-wrap gap-1 mt-1">
                          {incident.mitre_tactics.map((tactic, index) => (
                            <Badge key={index} variant="secondary" size="sm">{tactic}</Badge>
                          ))}
                        </div>
                      </div>
                    )}
                    {incident.mitre_techniques?.length > 0 && (
                      <div>
                        <p className="text-sm text-gray-600 dark:text-gray-400">Techniques</p>
                        <div className="flex flex-wrap gap-1 mt-1">
                          {incident.mitre_techniques.map((technique, index) => (
                            <Badge key={index} variant="outline" size="sm">{technique}</Badge>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Attack Fingerprint */}
              {incident.attack_fingerprint && (
                <div>
                  <h4 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">Attack Fingerprint</h4>
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">Fingerprint Hash</p>
                    <p className="text-gray-900 dark:text-white font-mono text-xs break-all">{incident.attack_fingerprint}</p>
                  </div>
                </div>
              )}

              {/* Raw Evidence Logs */}
              <div>
                <h4 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">Raw Evidence Logs</h4>
                {alerts.length === 0 ? (
                  <p className="text-sm text-gray-500 dark:text-gray-400">No linked alert logs available.</p>
                ) : (
                  <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                    {alerts.slice(0, 8).map((a) => (
                      <div key={a.alert_id} className="border border-gray-200 dark:border-gray-700 rounded-sm p-2">
                        <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">{a.alert_id} • {formatDate(a.timestamp)}</p>
                        <pre className="text-xs whitespace-pre-wrap bg-gray-50 dark:bg-gray-900 p-2 rounded-sm text-gray-800 dark:text-gray-200">
                          {a.raw_log || 'Raw log not available for this alert.'}
                        </pre>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Indicators of Compromise (Incident) */}
              <div className="pt-3">
                <IOCSection
                  compact
                  incidentId={incidentId}
                  currentAnalyst={currentAnalyst}
                  // Aggregate IOCs across linked alerts, but keep TI scoped to these source IPs.
                  sourceIpAllowList={sourceIps}
                  initialThreatIntel={incidentThreatIntel}
                  alert={{
                    raw_log: (alerts || []).slice(0, 12).map((a) => a.raw_log || '').filter(Boolean).join('\n'),
                    description: incident?.description || '',
                    source_ip: sourceIps?.[0] || '',
                    target_host: (targetHosts || [])[0] || '',
                    data: { source_ips: sourceIps, target_hosts: targetHosts },
                  }}
                />
                {iocSnapshot?.timestamp && (
                  <p className="mt-2 text-[11px] text-gray-500 dark:text-gray-400">
                    Cached TI snapshot: {formatDate(iocSnapshot.timestamp)} • {iocSnapshot?.details?.indicator_count || Object.keys(incidentThreatIntel || {}).length || 0} indicators
                  </p>
                )}
              </div>
            </div>
            </Card>

            {/* Actions */}
            <div className="space-y-6">
            {/* Assignment */}
            <Card>
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
                <User size={20} />
                Assign Lead Investigator
              </h3>
              <p className="text-sm text-gray-600 dark:text-gray-400 mb-3">
                Assign a senior analyst to lead this incident investigation. Individual alerts can be assigned to team members separately.
              </p>
              <div className="flex gap-2">
                <select
                  value={assignTo}
                  onChange={(e) => setAssignTo(e.target.value)}
                  className="flex-1 case-filter-control"
                >
                  <option value="">Select Lead Investigator...</option>
                  {analystOptions.map(a => (
                    <option key={a.id} value={a.id}>{a.name || a.id}</option>
                  ))}
                </select>
                <button
                  onClick={handleAssign}
                  className="case-toolbar-btn-primary"
                >
                  Assign Lead
                </button>
              </div>
            </Card>

            {/* Status Change */}
            <Card>
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
                <AlertTriangle size={20} />
                Incident Status Management
              </h3>
              <p className="text-sm text-gray-600 dark:text-gray-400 mb-3">
                Current Status: <Badge className={getStatusColor(incident.status)}>{incident.status}</Badge>
              </p>
              <div className="grid grid-cols-2 gap-2">
                {visibleStatusTargets.map((status) => (
                  <button
                    key={status}
                    onClick={() => openStatusChangeModal(status)}
                    disabled={incident.status === status || (incident.status === 'New' && status === 'Investigating' && !String(incident?.assigned_to || '').trim())}
                    className={`${getIncidentStatusActionClass(status)} justify-center disabled:opacity-60 disabled:cursor-not-allowed`}
                  >
                    {status}
                  </button>
                ))}
              </div>
              <div className="mt-3 text-xs text-gray-500 dark:text-gray-400">
                <p><strong>New:</strong> Just created, needs triage</p>
                <p><strong>Investigating:</strong> Active investigation in progress</p>
                <p><strong>Containment:</strong> Threat contained, cleanup in progress</p>
                <p><strong>Resolved:</strong> Investigation complete, awaiting closure</p>
                <p><strong>Closed:</strong> Incident fully resolved and documented</p>
                <p className="mt-1"><strong>Flow:</strong> New → Investigating → Containment → Resolved → Closed (no step skipping)</p>
              </div>
            </Card>

            <Card>
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                Classification & SLA
              </h3>
              <div className="grid grid-cols-2 gap-2 mb-3">
                <select
                  value={tlp}
                  onChange={(e) => setTlp(e.target.value)}
                  className="case-filter-control"
                >
                  {['WHITE', 'GREEN', 'AMBER', 'RED'].map(v => <option key={v} value={v}>TLP: {v}</option>)}
                </select>
                <select
                  value={pap}
                  onChange={(e) => setPap(e.target.value)}
                  className="case-filter-control"
                >
                  {['WHITE', 'GREEN', 'AMBER', 'RED'].map(v => <option key={v} value={v}>PAP: {v}</option>)}
                </select>
              </div>
              <button
                onClick={handleSaveClassification}
                className="case-toolbar-btn-purple"
              >
                Save Classification
              </button>
              <div className="mt-3 text-sm text-gray-600 dark:text-gray-400">
                SLA: {incident?.sla?.status || 'unknown'} • Target {incident?.sla?.target_hours || 0}h • Elapsed {incident?.sla?.elapsed_hours || 0}h
              </div>
            </Card>

            
            </div>
          </div>

          {/* Investigation Timeline directly under details */}
          <Card>
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
              <Clock size={20} />
              Investigation Timeline
            </h3>
            <div className="space-y-4 mb-6">
              {timeline.length === 0 ? (
                <p className="text-gray-500 dark:text-gray-400">No investigation notes yet</p>
              ) : (
                timeline.map((entry, idx) => (
                  <div key={idx} className="border-l-2 border-blue-600 pl-4 py-2">
                    <p className="text-sm text-gray-600 dark:text-gray-400">{formatDate(entry.timestamp)}</p>
                    <p className="text-gray-900 dark:text-white font-medium">{entry.event_type}</p>
                    <p className="text-gray-700 dark:text-gray-300">{entry.description}</p>
                    {entry?.details?.reason && (
                      <p className="text-xs text-amber-600 dark:text-amber-400">Reason: {entry.details.reason}</p>
                    )}
                    {(entry.actor || entry.analyst) && (
                      <p className="text-sm text-gray-500 dark:text-gray-400">by {entry.actor || entry.analyst}</p>
                    )}
                  </div>
                ))
              )}
            </div>

            <div className="border-t border-gray-200 dark:border-gray-700 pt-4">
              <h4 className="text-md font-semibold text-gray-900 dark:text-white mb-2 flex items-center gap-2">
                <FileText size={18} />
                Add Investigation Note
              </h4>
              <div className="flex gap-2">
                <textarea
                  value={newNote}
                  onChange={(e) => setNewNote(e.target.value)}
                  placeholder="Document your investigation findings, analysis, or next steps..."
                  rows={3}
                  className="flex-1 px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                />
                <button
                  onClick={handleAddNote}
                  className="case-toolbar-btn-primary self-end"
                >
                  Add Note
                </button>
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* Enhanced Alerts Tab - Individual Alert Management */}
      {activeTab === 'alerts' && (
        <div className="space-y-6">
          {/* Investigation Summary */}
          <Card>
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
              <AlertTriangle size={20} />
              Investigation Progress ({alerts.length} alerts)
            </h3>
            
            {/* Correlation Explanation */}
            {incident && (
              <div className="mb-6 p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg border border-blue-200 dark:border-blue-800">
                <h4 className="font-semibold text-blue-900 dark:text-blue-100 mb-2">Why was this incident created?</h4>
                <div className="text-sm text-blue-800 dark:text-blue-200 space-y-1">
                  <p><strong>Attack Type:</strong> {incident.attack_type?.replace('_', ' ') || 'Unknown'}</p>
                  <p><strong>Source IP:</strong> {sourceIps.length ? sourceIps.join(', ') : 'N/A'}</p>
                  <p><strong>Target:</strong> {targetHosts.length ? targetHosts.join(', ') : 'N/A'}</p>
                  <p><strong>Alert Count:</strong> {incident.alert_count} alerts correlated</p>
                  <p><strong>Risk Score:</strong> {incident.risk_score}/100</p>
                  <p><strong>Confidence:</strong> 85% (High correlation confidence)</p>
                </div>
              </div>
            )}
            
            {/* Server-Based Alert Grouping */}
            {incident && (
              <div className="mb-6">
                <h4 className="font-semibold text-gray-900 dark:text-white mb-3">Alerts by Server</h4>
                {(targetHosts.length ? targetHosts : ['Unmapped Target']).map((host, index) => {
                  const hostAlerts = alerts.filter(alert => alert.target_host === host.trim());
                  const statusCounts = hostAlerts.reduce((acc, alert) => {
                    acc[alert.status] = (acc[alert.status] || 0) + 1;
                    return acc;
                  }, {});
                  
                  return (
                    <div key={index} className="mb-4 p-4 border border-gray-200 dark:border-gray-700 rounded-lg">
                      <div className="flex items-center justify-between mb-3">
                        <h5 className="font-semibold text-gray-900 dark:text-white">{host.trim()}</h5>
                        <div className="flex gap-2">
                          {Object.entries(statusCounts).map(([status, count]) => (
                            <Badge key={status} className={getStatusColor(status)}>
                              {count} {status}
                            </Badge>
                          ))}
                        </div>
                      </div>
                      
                      {/* Server-specific alerts */}
                      <div className="space-y-2">
                        {hostAlerts.map((alert) => (
                          <div key={alert.alert_id} className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-800 rounded">
                            <div className="flex-1">
                              <div className="flex items-center gap-3">
                                <span className="font-mono text-sm text-gray-600 dark:text-gray-400">{alert.alert_id}</span>
                                <span className="text-sm text-gray-900 dark:text-white">{alert.rule_name}</span>
                                <Badge className={getSeverityColor(alert.severity)}>{alert.severity}</Badge>
                                <Badge className={getStatusColor(alert.status)}>{alert.status}</Badge>
                              </div>
                              <div className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                                {formatDate(alert.timestamp)} • From: {alert.source_ip}
                                {alert.assigned_to && ` • Assigned to: ${alert.assigned_to}`}
                              </div>
                            </div>
                            
                            {/* Individual Alert Actions */}
                            <div className="flex gap-2">
                              <select
                                onChange={(e) => e.target.value && handleAssignAlert(alert.alert_id, e.target.value)}
                                className="px-2 py-1 text-xs border border-gray-300 dark:border-gray-600 rounded bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                                defaultValue=""
                              >
                                <option value="">Assign to...</option>
                                {analystOptions.map(a => (
                                  <option key={a.id} value={a.id}>{a.name || a.id}</option>
                                ))}
                              </select>
                              
                              <select
                                onChange={(e) => e.target.value && handleUpdateAlertStatus(alert.alert_id, e.target.value)}
                                className="px-2 py-1 text-xs border border-gray-300 dark:border-gray-600 rounded bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                                defaultValue=""
                              >
                                <option value="">Update status...</option>
                                <option value="Assigned">Assigned</option>
                                <option value="Investigating">Investigating</option>
                                <option value="Resolved">Resolved</option>
                                <option value="Dismissed">Dismissed</option>
                              </select>
                              
                              <button
                                onClick={() => setExpandedAlert(expandedAlert === alert.alert_id ? null : alert.alert_id)}
                                className="case-toolbar-btn-primary"
                              >
                                {expandedAlert === alert.alert_id ? 'Hide' : 'Details'}
                              </button>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </Card>

          {/* Alert Evidence Table */}
          <Card>
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
              <AlertTriangle size={20} />
              Alert Evidence ({alerts.length} alerts)
            </h3>
            
            {alerts.length === 0 ? (
              <div className="text-center py-8">
                <AlertTriangle size={48} className="mx-auto text-gray-400 mb-4" />
                <p className="text-gray-600 dark:text-gray-400">No alerts found for this incident</p>
              </div>
            ) : (
              <div className="space-y-4">
                {/* Alert Evidence Table */}
                <div className="overflow-x-auto">
                  <table className="w-full border border-gray-200 dark:border-gray-700 rounded-lg">
                    <thead className="bg-gray-50 dark:bg-gray-800">
                      <tr>
                        <th className="px-4 py-3 text-left text-sm font-semibold text-gray-900 dark:text-white">Time</th>
                        <th className="px-4 py-3 text-left text-sm font-semibold text-gray-900 dark:text-white">Source IP</th>
                        <th className="px-4 py-3 text-left text-sm font-semibold text-gray-900 dark:text-white">Target</th>
                        <th className="px-4 py-3 text-left text-sm font-semibold text-gray-900 dark:text-white">Event</th>
                        <th className="px-4 py-3 text-left text-sm font-semibold text-gray-900 dark:text-white">Severity</th>
                        <th className="px-4 py-3 text-left text-sm font-semibold text-gray-900 dark:text-white">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
                      {alerts.map((alert) => (
                        <tr key={alert.alert_id} className="hover:bg-gray-50 dark:hover:bg-gray-800">
                          <td className="px-4 py-3 text-sm text-gray-900 dark:text-white">
                            {formatDate(alert.timestamp)}
                          </td>
                          <td className="px-4 py-3 text-sm text-gray-900 dark:text-white">
                            {alert.source_ip || 'N/A'}
                          </td>
                          <td className="px-4 py-3 text-sm text-gray-900 dark:text-white">
                            {alert.target_host || 'N/A'}
                          </td>
                          <td className="px-4 py-3 text-sm text-gray-900 dark:text-white">
                            {alert.rule_name}
                          </td>
                          <td className="px-4 py-3">
                            <Badge className={getSeverityColor(alert.severity)}>
                              {alert.severity}
                            </Badge>
                          </td>
                          <td className="px-4 py-3">
                            <button
                              onClick={() => setExpandedAlert(expandedAlert === alert.alert_id ? null : alert.alert_id)}
                              className="text-blue-600 hover:text-blue-800 dark:text-blue-400 dark:hover:text-blue-300 text-sm"
                            >
                              {expandedAlert === alert.alert_id ? 'Hide' : 'View'} Raw Log
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Expanded Alert Details */}
                {expandedAlert && (
                  <div className="mt-4 p-4 bg-gray-50 dark:bg-gray-800 rounded-lg border">
                    <h4 className="font-semibold text-gray-900 dark:text-white mb-3">Raw Log Evidence</h4>
                    <div className="bg-black text-green-400 p-4 rounded font-mono text-sm overflow-x-auto">
                      <pre className="whitespace-pre-wrap">{selectedExpandedAlertLog}</pre>
                    </div>
                    
                    {/* IOC Extraction */}
                    <div className="mt-4">
                      <h5 className="font-semibold text-gray-900 dark:text-white mb-2">Extracted IOCs</h5>
                      <div className="flex flex-wrap gap-2">
                        <Badge className="bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200">
                          IP: {alerts.find(a => a.alert_id === expandedAlert)?.source_ip}
                        </Badge>
                        <Badge className="bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200">
                          Port: 22 (SSH)
                        </Badge>
                        <Badge className="bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200">
                          Protocol: TCP
                        </Badge>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}
          </Card>
        </div>
      )}

      {/* Enhanced Timeline Tab - Attack Progression */}
      {activeTab === 'timeline' && (
        <Card>
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
            <Clock size={20} />
            Attack Timeline & Investigation Notes
          </h3>
          
          {/* Attack Timeline Visualization */}
          <div className="mb-6">
            <h4 className="font-semibold text-gray-900 dark:text-white mb-3">Attack Progression</h4>
            <div className="space-y-3">
              {attackEvents.length > 0 ? (
                attackEvents.map((event, idx) => (
                  <div key={idx} className="flex items-center gap-4 p-3 bg-red-50 dark:bg-red-900/20 rounded-lg border border-red-200 dark:border-red-800">
                    <div className="w-2 h-2 bg-red-600 rounded-full"></div>
                    <div className="flex-1">
                      <div className="flex items-center justify-between">
                        <span className="font-medium text-red-900 dark:text-red-100">{event.event_type || event.description || 'Event'}</span>
                        <span className="text-sm text-red-700 dark:text-red-300">{formatDate(event.timestamp)}</span>
                      </div>
                      <p className="text-sm text-red-800 dark:text-red-200">
                        Source: {event?.details?.source_ip || event.source_ip || 'N/A'} → Target: {event?.details?.target_host || event.target_host || 'N/A'}
                      </p>
                    </div>
                  </div>
                ))
              ) : (
                <p className="text-gray-500 dark:text-gray-400">No attack events to display</p>
              )}
              
              {/* Incident Creation Event */}
              {incident && (
                <div className="flex items-center gap-4 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg border border-blue-200 dark:border-blue-800">
                  <div className="w-2 h-2 bg-blue-600 rounded-full"></div>
                  <div className="flex-1">
                    <div className="flex items-center justify-between">
                      <span className="font-medium text-blue-900 dark:text-blue-100">Incident Created</span>
                      <span className="text-sm text-blue-700 dark:text-blue-300">{formatDate(incident.created_at)}</span>
                    </div>
                    <p className="text-sm text-blue-800 dark:text-blue-200">
                      Correlation engine detected {incident.attack_type?.replace('_', ' ')} pattern
                    </p>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Investigation Timeline */}
          <div className="border-t border-gray-200 dark:border-gray-700 pt-6">
            <h4 className="font-semibold text-gray-900 dark:text-white mb-3">Investigation Timeline</h4>
            <div className="space-y-4 mb-6">
              {timeline.length === 0 ? (
                <p className="text-gray-500 dark:text-gray-400">No investigation notes yet</p>
              ) : (
                timeline.map((entry, idx) => (
                  <div key={idx} className="border-l-2 border-blue-600 pl-4 py-2">
                    <p className="text-sm text-gray-600 dark:text-gray-400">{formatDate(entry.timestamp)}</p>
                    <p className="text-gray-900 dark:text-white font-medium">{entry.event_type}</p>
                    <p className="text-gray-700 dark:text-gray-300">{entry.description}</p>
                    {entry?.details?.reason && (
                      <p className="text-xs text-amber-600 dark:text-amber-400">Reason: {entry.details.reason}</p>
                    )}
                    {(entry.actor || entry.analyst) && (
                      <p className="text-sm text-gray-500 dark:text-gray-400">by {entry.actor || entry.analyst}</p>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
          
          {/* Add Investigation Note */}
          <div className="border-t border-gray-200 dark:border-gray-700 pt-4">
            <h4 className="text-md font-semibold text-gray-900 dark:text-white mb-2 flex items-center gap-2">
              <FileText size={18} />
              Add Investigation Note
            </h4>
            <div className="flex gap-2">
              <textarea
                value={newNote}
                onChange={(e) => setNewNote(e.target.value)}
                placeholder="Document your investigation findings, analysis, or next steps..."
                rows={3}
                className="flex-1 case-filter-control h-auto py-2"
              />
              <button
                onClick={handleAddNote}
                className="case-toolbar-btn-primary self-end"
              >
                Add Note
              </button>
            </div>
          </div>
        </Card>
      )}

      {/* AI Analysis Tab */}
      {activeTab === 'ai' && (
        <div className="space-y-6">
          {/* AI Analysis Controls */}
          <Card>
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
              <Cpu size={20} />
              AI-Powered Incident Analysis
            </h3>
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
              Get AI-powered insights, recommendations, and MITRE ATT&CK mapping for this incident.
            </p>
            <button
              onClick={() => handleAiAnalysis()}
              disabled={aiLoading}
              className="case-toolbar-btn-purple disabled:opacity-80 disabled:cursor-not-allowed"
            >
              {aiLoading ? (
                <>
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                  Analyzing...
                </>
              ) : (
                <>
                  <Cpu size={16} />
                  Generate AI Analysis
                </>
              )}
            </button>
          </Card>

          {/* AI Analysis Results */}
          {aiAnalysis && (
            <Card>
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
                <Cpu size={20} />
                AI Analysis Results
              </h3>
              <div className="bg-purple-50 dark:bg-purple-900/20 border border-purple-200 dark:border-purple-700 rounded-lg p-4">
                <pre className="text-sm text-purple-900 dark:text-purple-100 whitespace-pre-wrap font-sans">
                  {aiAnalysis}
                </pre>
              </div>
              <div className="mt-4 flex items-center gap-2 text-xs text-gray-500 dark:text-gray-400">
                <Clock size={12} />
                <span>Last analyzed: {new Date().toLocaleString()}</span>
              </div>
            </Card>
          )}

          {/* AI Insights from Timeline */}
          {timeline.filter(entry => (entry.event_type === 'ai_analysis') || String(entry.description || '').toLowerCase().includes('ai analysis')).length > 0 && (
            <Card>
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
                <Clock size={20} />
                Previous AI Analyses
              </h3>
              <div className="space-y-3">
                {timeline
                  .filter(entry => (entry.event_type === 'ai_analysis') || String(entry.description || '').toLowerCase().includes('ai analysis'))
                  .map((entry, idx) => (
                    <div key={idx} className="border-l-2 border-purple-600 pl-4 py-2">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-xs font-medium text-purple-700 dark:text-purple-300">
                          AI Analysis
                        </span>
                        <span className="text-xs text-gray-500 dark:text-gray-400">
                          {formatDate(entry.timestamp)}
                        </span>
                      </div>
                      <p className="text-sm text-gray-700 dark:text-gray-300">
                        {entry.description}
                      </p>
                    </div>
                  ))}
              </div>
            </Card>
          )}

          {/* Stored AI Analysis Notes */}
          {aiNotes.length > 0 && (
            <Card>
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Stored AI Analysis Notes</h3>
              <div className="space-y-3">
                {aiNotes.map((n, idx) => (
                  <div key={idx} className="border border-purple-200 dark:border-purple-800 rounded-sm p-3 bg-purple-50/40 dark:bg-purple-900/20">
                    <p className="text-xs text-gray-500 dark:text-gray-400 mb-2">
                      {n.analyst || 'AI'} • {formatDate(n.timestamp)}
                    </p>
                    <pre className="text-sm whitespace-pre-wrap font-sans text-gray-800 dark:text-gray-200">
                      {String(n.note || '').replace('[AI Analysis]', '').trim()}
                    </pre>
                  </div>
                ))}
              </div>
            </Card>
          )}

          {/* AI-Powered Recommendations */}
          <Card>
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
              <Shield size={20} />
              AI Recommendations
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-3">
                <h4 className="font-medium text-gray-900 dark:text-white">Immediate Actions</h4>
                <div className="space-y-2">
                  <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                    <div className="w-2 h-2 bg-red-500 rounded-full"></div>
                    <span>Isolate affected systems</span>
                  </div>
                  <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                    <div className="w-2 h-2 bg-orange-500 rounded-full"></div>
                    <span>Review authentication logs</span>
                  </div>
                  <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                    <div className="w-2 h-2 bg-yellow-500 rounded-full"></div>
                    <span>Update firewall rules</span>
                  </div>
                </div>
              </div>
              <div className="space-y-3">
                <h4 className="font-medium text-gray-900 dark:text-white">Investigation Steps</h4>
                <div className="space-y-2">
                  <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                    <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
                    <span>Analyze attack patterns</span>
                  </div>
                  <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                    <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
                    <span>Check for lateral movement</span>
                  </div>
                  <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                    <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
                    <span>Review data exfiltration</span>
                  </div>
                </div>
              </div>
            </div>
          </Card>
        </div>
      )}

      {activeTab === 'playbooks' && (
        <Card>
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
            <Play size={20} />
            Recommended Playbooks
          </h3>
          {playbooks.length === 0 ? (
            <p className="text-gray-500 dark:text-gray-400">No playbooks available</p>
          ) : (
            <div className="space-y-4">
              {playbooks.map((playbook) => (
                <div key={playbook.playbook_id} className="border border-gray-200 dark:border-gray-700 rounded-lg p-4">
                  <div className="flex justify-between items-start mb-2">
                    <div>
                      <h4 className="text-lg font-semibold text-gray-900 dark:text-white">{playbook.name}</h4>
                      <p className="text-sm text-gray-600 dark:text-gray-400">{playbook.description}</p>
                      <p className="text-xs text-gray-500 dark:text-gray-500 mt-1">
                        Estimated time: {playbook.estimated_time_minutes} minutes
                      </p>
                    </div>
                    <button
                      onClick={() => handleExecutePlaybook(playbook.playbook_id)}
                      className="case-toolbar-btn-success"
                    >
                      Execute
                    </button>
                  </div>
                  {playbook.steps && (
                    <div className="mt-3 space-y-2">
                      {playbook.steps.map((step, idx) => (
                        <div key={idx} className="text-sm text-gray-700 dark:text-gray-300">
                          {idx + 1}. {step.title}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </Card>
      )}

      {activeTab === 'campaign' && (
        <Card>
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
            <Shield size={20} />
            Campaign Tracking
          </h3>
          {!campaign ? (
            <p className="text-gray-500 dark:text-gray-400">No campaign data available</p>
          ) : (
            <div className="space-y-4">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div>
                  <p className="text-sm text-gray-600 dark:text-gray-400">Total Incidents</p>
                  <p className="text-2xl font-bold text-gray-900 dark:text-white">{campaign.total_incidents ?? campaign.incident_count ?? 0}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-600 dark:text-gray-400">Duration</p>
                  <p className="text-2xl font-bold text-gray-900 dark:text-white">{campaign.duration_hours ?? 'N/A'}{campaign.duration_hours != null ? 'h' : ''}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-600 dark:text-gray-400">Frequency</p>
                  <p className="text-2xl font-bold text-gray-900 dark:text-white">{campaign.frequency_per_day ?? 'N/A'}{campaign.frequency_per_day != null ? '/day' : ''}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-600 dark:text-gray-400">Persistence</p>
                  <Badge className={getSeverityColor(campaign.persistence_level || incident?.severity || 'Low')}>
                    {campaign.persistence_level || incident?.severity || 'N/A'}
                  </Badge>
                </div>
              </div>
              
              {(campaign.related_incidents || campaign.incidents) && (campaign.related_incidents || campaign.incidents).length > 0 && (
                <div className="mt-6">
                  <h4 className="text-md font-semibold text-gray-900 dark:text-white mb-3">Related Incidents</h4>
                  <div className="space-y-2">
                    {(campaign.related_incidents || campaign.incidents).map((relatedIncident) => (
                      <div
                        key={relatedIncident.incident_id}
                        onClick={() => navigate(`/incidents/${relatedIncident.incident_id}`)}
                        className="p-3 border border-gray-200 dark:border-gray-700 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 cursor-pointer transition-colors"
                      >
                        <div className="flex justify-between items-center">
                          <span className="text-blue-600 dark:text-blue-400 font-medium">
                            {relatedIncident.incident_id}
                          </span>
                          <span className="text-sm text-gray-600 dark:text-gray-400">
                            {formatDate(relatedIncident.created_at)}
                          </span>
                        </div>
                        <p className="text-sm text-gray-700 dark:text-gray-300 mt-1">{relatedIncident.title}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </Card>
      )}
      <ConfirmModal
        open={incidentFpOpen}
        title="Mark incident as false positive"
        message="This will mark the incident as a false positive in the database. Continue?"
        confirmLabel="Mark false positive"
        cancelLabel="Cancel"
        danger
        onCancel={() => setIncidentFpOpen(false)}
        onConfirm={runIncidentMarkFalsePositive}
      />
      {statusChangeModal.open && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50" role="dialog" aria-modal="true">
          <div className="bg-white dark:bg-gray-800 rounded-sm p-4 w-full max-w-md border border-gray-200 dark:border-gray-700 shadow-xl">
              <h3 className="text-base font-semibold text-gray-900 dark:text-white mb-1.5">
                {`Update Incident Status -> ${statusChangeModal.targetStatus}`}
              </h3>
            <p className="text-xs text-gray-600 dark:text-gray-400 mb-2">
              Provide transition details for timeline audit.
            </p>
            <textarea
              value={statusChangeModal.reason}
              onChange={(e) => setStatusChangeModal((prev) => ({ ...prev, reason: e.target.value }))}
              rows={3}
              placeholder="Reason / context for this status change..."
              className="w-full case-filter-control mb-3"
            />
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setStatusChangeModal({ open: false, targetStatus: '', reason: '' })}
                className="case-toolbar-btn flex-1 justify-center min-h-[32px]"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={submitStatusChange}
                className="case-toolbar-btn-primary flex-1 justify-center min-h-[32px]"
              >
                Save Status
              </button>
            </div>
          </div>
        </div>
      )}
      <ToastStack toast={toast} />
    </div>
  );
};

// Alert Card Component
const AlertCard = ({ alert, onRefresh }) => {
  const [expanded, setExpanded] = useState(false);
  const [alertDetails, setAlertDetails] = useState(null);
  const [loading, setLoading] = useState(false);
  const currentAnalyst = getCurrentAnalyst();

  const fetchAlertDetails = async () => {
    if (alertDetails) {
      setExpanded(!expanded);
      return;
    }

    setLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alert.alert_id}`);
      const data = await response.json();
      if (data.success) {
        // Check for false positive patterns
        const suppressionResponse = await fetch(`${API_BASE_URL}/api/alerts/check-suppression`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            alert_data: {
              alert_id: alert.alert_id,
              rule_id: alert.rule_name,
              source_ip: alert.source_ip,
              username: data.alert.normalized_data?.username
            }
          })
        });
        
        if (suppressionResponse.ok) {
          const suppressionData = await suppressionResponse.json();
          data.suppression_check = suppressionData.suppression_result;
        }
        
        setAlertDetails(data);
        setExpanded(true);
      }
    } catch (err) {
      console.error('Error fetching alert details:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleMarkFalsePositive = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alert.alert_id}/false-positive`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          analyst: currentAnalyst,
          reason: 'Marked as false positive by analyst',
          learn_pattern: true
        })
      });
      
      if (response.ok) {
        const data = await response.json();
        console.log('False positive marked:', data);
        onRefresh();
      }
    } catch (err) {
      console.error('Error marking false positive:', err);
    }
  };

  const handleConfirmFalsePositive = async () => {
    if (!alertDetails?.suppression_check?.pattern_id) return;
    
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alert.alert_id}/confirm-false-positive`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          pattern_id: alertDetails.suppression_check.pattern_id,
          analyst: currentAnalyst
        })
      });
      
      if (response.ok) {
        console.log('False positive confirmed');
        onRefresh();
      }
    } catch (err) {
      console.error('Error confirming false positive:', err);
    }
  };

  const handleAssignAlert = async (analyst) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alert.alert_id}/assign`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ analyst })
      });
      
      if (response.ok) {
        onRefresh();
      }
    } catch (err) {
      console.error('Error assigning alert:', err);
    }
  };

  const handleStatusChange = async (status) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alert.alert_id}/status`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status })
      });
      
      if (response.ok) {
        onRefresh();
      }
    } catch (err) {
      console.error('Error updating alert status:', err);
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

  const getStatusColor = (status) => {
    switch (status?.toLowerCase()) {
      case 'new': return 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200';
      case 'assigned': return 'bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200';
      case 'investigating': return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200';
      case 'resolved': return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200';
      case 'dismissed': return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
      default: return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
    }
  };

  return (
    <div className="border border-gray-200 dark:border-gray-700 rounded-lg p-4 bg-white dark:bg-gray-800">
      {/* Alert Header */}
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-3">
          <h4 className="font-semibold text-gray-900 dark:text-white">{alert.rule_name}</h4>
          <Badge className={getSeverityColor(alert.severity)}>{alert.severity}</Badge>
          <Badge className={getStatusColor(alert.status)}>{alert.status}</Badge>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-sm text-gray-500 dark:text-gray-400">
            {formatDate(alert.timestamp)}
          </span>
          <button
            onClick={fetchAlertDetails}
            disabled={loading}
            className="p-1 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300"
          >
            {loading ? (
              <div className="animate-spin w-4 h-4 border-2 border-gray-300 border-t-blue-600 rounded-full"></div>
            ) : (
              <FileText size={16} />
            )}
          </button>
        </div>
      </div>

      {/* Alert Summary */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-3 text-sm">
        <div>
          <span className="text-gray-500 dark:text-gray-400">Alert ID:</span>
          <p className="font-mono text-gray-900 dark:text-white">{alert.alert_id}</p>
        </div>
        <div>
          <span className="text-gray-500 dark:text-gray-400">Source IP:</span>
          <p className="font-mono text-gray-900 dark:text-white">{alert.source_ip}</p>
        </div>
        <div>
          <span className="text-gray-500 dark:text-gray-400">Assigned To:</span>
          <p className="text-gray-900 dark:text-white">{alert.assigned_to || 'Unassigned'}</p>
        </div>
        <div>
          <span className="text-gray-500 dark:text-gray-400">Description:</span>
          <p className="text-gray-900 dark:text-white">{alert.description}</p>
        </div>
      </div>

      {/* Alert Actions */}
      <div className="flex gap-2 mb-3">
        <select
          onChange={(e) => e.target.value && handleAssignAlert(e.target.value)}
          className="px-3 py-1 text-sm border border-gray-300 dark:border-gray-600 rounded bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
        >
          <option value="">Assign to...</option>
          {analystOptions.map((analyst) => (
            <option key={analyst.id} value={analyst.id}>
              {analyst.name}{analyst.level ? ` (${analyst.level})` : ''}
            </option>
          ))}
        </select>
        
        <select
          onChange={(e) => e.target.value && handleStatusChange(e.target.value)}
          className="px-3 py-1 text-sm border border-gray-300 dark:border-gray-600 rounded bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
        >
          <option value="">Change status...</option>
          <option value="assigned">Assigned</option>
          <option value="investigating">Investigating</option>
          <option value="resolved">Resolved</option>
          <option value="dismissed">Dismissed</option>
        </select>

        <button
          onClick={handleMarkFalsePositive}
          className="case-inline-action-warning"
        >
          Mark False Positive
        </button>

        {alert.status === 'new' && alertDetails?.suppression_check && (
          <div className="flex items-center gap-2">
            {alertDetails.suppression_check.action === 'flag' && (
              <div className="flex items-center gap-2">
                <Badge className="bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200">
                  Likely False Positive ({(alertDetails.suppression_check.confidence * 100).toFixed(0)}%)
                </Badge>
                {alertDetails.suppression_check.requires_confirmation && (
                  <button
                    onClick={handleConfirmFalsePositive}
                    className="case-inline-action-success"
                  >
                    Confirm
                  </button>
                )}
              </div>
            )}
            {alertDetails.suppression_check.action === 'suppress' && (
              <Badge className="bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200">
                Auto-Suppressed
              </Badge>
            )}
          </div>
        )}
      </div>

      {/* Expanded Alert Details */}
      {expanded && alertDetails && (
        <div className="border-t border-gray-200 dark:border-gray-700 pt-4 mt-4">
          {/* IOCs Section - shared component with provider-specific TI blocks */}
          {alertDetails.alert && (
            <div className="mb-4">
              <IOCSection alert={alertDetails.alert} compact />
            </div>
          )}

          {/* Raw Log Section */}
          <div className="mb-4">
            <h5 className="font-semibold text-gray-900 dark:text-white mb-2">Raw Log Data</h5>
            <pre className="bg-gray-100 dark:bg-gray-900 p-3 rounded-lg text-xs overflow-x-auto text-gray-800 dark:text-gray-200">
              {alertDetails.alert.raw_log}
            </pre>
          </div>

          {/* Normalized Data Section */}
          {alertDetails.alert.normalized_data && (
            <div>
              <h5 className="font-semibold text-gray-900 dark:text-white mb-2">Normalized Data</h5>
              <div className="bg-blue-50 dark:bg-blue-900/20 p-3 rounded-lg">
                <div className="grid grid-cols-2 md:grid-cols-3 gap-3 text-sm">
                  {Object.entries(alertDetails.alert.normalized_data).map(([key, value]) => (
                    <div key={key}>
                      <span className="text-blue-700 dark:text-blue-300 font-medium">{key}:</span>
                      <p className="text-blue-900 dark:text-blue-100 font-mono">{value}</p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default IncidentDetail;
