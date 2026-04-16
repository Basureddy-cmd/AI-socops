import { useState, useEffect } from 'react';
import { Search, Filter, Download, AlertTriangle, CheckCircle, XCircle, Settings } from 'lucide-react';
import Card from './Card';
import Badge from './Badge';
import { API_BASE_URL } from '../config/api';
import { getCurrentAnalyst } from '../utils/currentAnalyst';
import { ConfirmModal } from './InlineDialogs';

const FalsePositiveManager = () => {
  const [patterns, setPatterns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    status: 'active', // active, expired, all
    confidence: 'all', // high, medium, low, all
    ruleId: '',
    sourceIp: ''
  });
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedPatterns, setSelectedPatterns] = useState([]);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [deletePatternId, setDeletePatternId] = useState(null);
  const currentAnalyst = getCurrentAnalyst();

  useEffect(() => {
    fetchFalsePositivePatterns();
  }, [filters, searchTerm]);

  const fetchFalsePositivePatterns = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        ...Object.fromEntries(Object.entries(filters).filter(([_, v]) => v)),
        search: searchTerm
      });

      const response = await fetch(`${API_BASE_URL}/api/false-positive/patterns?${params}`);
      const data = await response.json();
      
      if (data.success) {
        setPatterns(data.patterns || []);
      }
    } catch (error) {
      console.error('Error fetching false positive patterns:', error);
    } finally {
      setLoading(false);
    }
  };

  const confirmPattern = async (patternId) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/false-positive/patterns/${patternId}/confirm`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ analyst: currentAnalyst })
      });

      if (response.ok) {
        fetchFalsePositivePatterns();
      }
    } catch (error) {
      console.error('Error confirming pattern:', error);
    }
  };

  const suppressPattern = async (patternId) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/false-positive/patterns/${patternId}/suppress`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ analyst: currentAnalyst })
      });

      if (response.ok) {
        fetchFalsePositivePatterns();
      }
    } catch (error) {
      console.error('Error suppressing pattern:', error);
    }
  };

  const executeDeletePattern = async () => {
    if (!deletePatternId) return;
    const patternId = deletePatternId;
    setDeletePatternId(null);
    try {
      const response = await fetch(`${API_BASE_URL}/api/false-positive/patterns/${patternId}`, {
        method: 'DELETE'
      });

      if (response.ok) {
        fetchFalsePositivePatterns();
      }
    } catch (error) {
      console.error('Error deleting pattern:', error);
    }
  };

  const getConfidenceColor = (confidence) => {
    if (confidence >= 0.9) return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200';
    if (confidence >= 0.7) return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200';
    return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200';
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'active': return 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200';
      case 'confirmed': return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200';
      case 'expired': return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
      default: return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
    }
  };

  if (loading) {
    return (
      <Card>
        <div className="animate-pulse space-y-4">
          <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded w-1/3"></div>
          <div className="space-y-3">
            {[1, 2, 3, 4, 5].map(i => (
              <div key={i} className="h-20 bg-gray-200 dark:bg-gray-700 rounded"></div>
            ))}
          </div>
        </div>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-semibold text-gray-900 dark:text-white">False Positive Management</h2>
          <p className="text-sm text-gray-600 dark:text-gray-400">
            Manage false positive patterns and suppression rules
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowSettings(true)}
            className="flex items-center gap-2 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700"
          >
            <Settings size={16} />
            Settings
          </button>
          <button
            onClick={() => setShowCreateForm(true)}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg"
          >
            Create Pattern
          </button>
        </div>
      </div>

      {/* Filters and Search */}
      <Card>
        <div className="flex items-center gap-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" size={16} />
            <input
              type="text"
              placeholder="Search patterns..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-10 pr-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800"
            />
          </div>
          
          <select
            value={filters.status}
            onChange={(e) => setFilters({ ...filters, status: e.target.value })}
            className="px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800"
          >
            <option value="all">All Status</option>
            <option value="active">Active</option>
            <option value="confirmed">Confirmed</option>
            <option value="expired">Expired</option>
          </select>
          
          <select
            value={filters.confidence}
            onChange={(e) => setFilters({ ...filters, confidence: e.target.value })}
            className="px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800"
          >
            <option value="all">All Confidence</option>
            <option value="high">High (≥90%)</option>
            <option value="medium">Medium (≥70%)</option>
            <option value="low">Low (<70%)</option>
          </select>
        </div>
      </Card>

      {/* Patterns List */}
      <Card>
        <div className="space-y-4">
          {patterns.length === 0 ? (
            <div className="text-center py-8">
              <AlertTriangle className="mx-auto text-gray-400 mb-4" size={48} />
              <p className="text-gray-500 dark:text-gray-400">No false positive patterns found</p>
            </div>
          ) : (
            patterns.map((pattern) => (
              <div key={pattern.pattern_id} className="border border-gray-200 dark:border-gray-700 rounded-lg p-4">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-2">
                      <h3 className="font-medium text-gray-900 dark:text-white">
                        {pattern.rule_id}
                      </h3>
                      <Badge className={getConfidenceColor(pattern.confidence)}>
                        {Math.round(pattern.confidence * 100)}% confidence
                      </Badge>
                      <Badge className={getStatusColor(pattern.status)}>
                        {pattern.status}
                      </Badge>
                    </div>
                    
                    <div className="grid grid-cols-2 gap-4 text-sm text-gray-600 dark:text-gray-400">
                      <div>
                        <span className="font-medium">Source IP:</span> {pattern.source_ip || 'Any'}
                      </div>
                      <div>
                        <span className="font-medium">Username:</span> {pattern.username || 'Any'}
                      </div>
                      <div>
                        <span className="font-medium">Created:</span> {new Date(pattern.created_time).toLocaleString()}
                      </div>
                      <div>
                        <span className="font-medium">Confirmations:</span> {pattern.confirmation_count}
                      </div>
                    </div>
                    
                    {pattern.expires_at && (
                      <div className="mt-2 text-sm text-gray-500 dark:text-gray-400">
                        Expires: {new Date(pattern.expires_at).toLocaleString()}
                      </div>
                    )}
                  </div>
                  
                  <div className="flex items-center gap-2 ml-4">
                    {pattern.status === 'active' && (
                      <>
                        <button
                          onClick={() => confirmPattern(pattern.pattern_id)}
                          className="p-2 text-green-600 hover:bg-green-50 dark:hover:bg-green-900/20 rounded"
                          title="Confirm Pattern"
                        >
                          <CheckCircle size={16} />
                        </button>
                        <button
                          onClick={() => suppressPattern(pattern.pattern_id)}
                          className="p-2 text-blue-600 hover:bg-blue-50 dark:hover:bg-blue-900/20 rounded"
                          title="Suppress Pattern"
                        >
                          <AlertTriangle size={16} />
                        </button>
                      </>
                    )}
                    <button
                      onClick={() => setDeletePatternId(pattern.pattern_id)}
                      className="p-2 text-red-600 hover:bg-red-50 dark:hover:bg-red-900/20 rounded"
                      title="Delete Pattern"
                    >
                      <XCircle size={16} />
                    </button>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </Card>

      {/* Create Pattern Modal */}
      {showCreateForm && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
          <div className="bg-white dark:bg-gray-800 rounded-sm p-4 max-w-2xl w-full mx-4 border border-gray-200 dark:border-gray-700 shadow-xl">
            <h3 className="text-lg font-semibold mb-4">Create False Positive Pattern</h3>
            <CreateFalsePositiveForm
              onClose={() => setShowCreateForm(false)}
              onSuccess={() => {
                setShowCreateForm(false);
                fetchFalsePositivePatterns();
              }}
            />
          </div>
        </div>
      )}

      {/* Settings Modal */}
      {showSettings && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
          <div className="bg-white dark:bg-gray-800 rounded-sm p-4 max-w-md w-full mx-4 border border-gray-200 dark:border-gray-700 shadow-xl">
            <h3 className="text-lg font-semibold mb-4">False Positive Settings</h3>
            <FalsePositiveSettings
              onClose={() => setShowSettings(false)}
            />
          </div>
        </div>
      )}

      <ConfirmModal
        open={deletePatternId !== null}
        title="Delete pattern"
        message="Remove this false positive pattern? Suppression based on it will stop."
        confirmLabel="Delete"
        cancelLabel="Cancel"
        danger
        onCancel={() => setDeletePatternId(null)}
        onConfirm={executeDeletePattern}
      />
    </div>
  );
};

// Create False Positive Form Component
const CreateFalsePositiveForm = ({ onClose, onSuccess }) => {
  const analyst = getCurrentAnalyst();
  const [formData, setFormData] = useState({
    ruleId: '',
    sourceIp: '',
    destinationIp: '',
    username: '',
    processName: '',
    confidence: 0.7
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    try {
      const response = await fetch(`${API_BASE_URL}/api/false-positive/patterns`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...formData,
          analyst
        })
      });

      if (response.ok) {
        onSuccess();
      }
    } catch (error) {
      console.error('Error creating pattern:', error);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          Rule ID
        </label>
        <input
          type="text"
          required
          value={formData.ruleId}
          onChange={(e) => setFormData({ ...formData, ruleId: e.target.value })}
          className="w-full case-filter-control h-8"
        />
      </div>
      
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Source IP (optional)
          </label>
          <input
            type="text"
            value={formData.sourceIp}
            onChange={(e) => setFormData({ ...formData, sourceIp: e.target.value })}
            className="w-full case-filter-control h-8"
          />
        </div>
        
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Username (optional)
          </label>
          <input
            type="text"
            value={formData.username}
            onChange={(e) => setFormData({ ...formData, username: e.target.value })}
            className="w-full case-filter-control h-8"
          />
        </div>
      </div>
      
      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          Confidence Threshold
        </label>
        <input
          type="range"
          min="0.5"
          max="1.0"
          step="0.1"
          value={formData.confidence}
          onChange={(e) => setFormData({ ...formData, confidence: parseFloat(e.target.value) })}
          className="w-full"
        />
        <div className="text-sm text-gray-500 dark:text-gray-400">
          {Math.round(formData.confidence * 100)}%
        </div>
      </div>
      
      <div className="flex justify-end gap-3 pt-4">
        <button
          type="button"
          onClick={onClose}
          className="case-toolbar-btn"
        >
          Cancel
        </button>
        <button
          type="submit"
          className="case-toolbar-btn-primary"
        >
          Create Pattern
        </button>
      </div>
    </form>
  );
};

// Settings Component
const FalsePositiveSettings = ({ onClose }) => {
  const [settings, setSettings] = useState({
    confirmationThreshold: 3,
    flagConfidence: 0.7,
    suppressConfidence: 0.9,
    patternExpiryDays: 30
  });

  const handleSave = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/false-positive/settings`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(settings)
      });

      if (response.ok) {
        onClose();
      }
    } catch (error) {
      console.error('Error saving settings:', error);
    }
  };

  return (
    <div className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          Confirmation Threshold
        </label>
        <input
          type="number"
          min="1"
          max="10"
          value={settings.confirmationThreshold}
          onChange={(e) => setSettings({ ...settings, confirmationThreshold: parseInt(e.target.value) })}
          className="w-full case-filter-control h-8"
        />
        <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
          Number of confirmations required before auto-suppression
        </p>
      </div>
      
      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          Flag Confidence Level
        </label>
        <input
          type="range"
          min="0.5"
          max="1.0"
          step="0.1"
          value={settings.flagConfidence}
          onChange={(e) => setSettings({ ...settings, flagConfidence: parseFloat(e.target.value) })}
          className="w-full"
        />
        <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
          {Math.round(settings.flagConfidence * 100)}% - Confidence to flag as likely false positive
        </p>
      </div>
      
      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          Suppress Confidence Level
        </label>
        <input
          type="range"
          min="0.5"
          max="1.0"
          step="0.1"
          value={settings.suppressConfidence}
          onChange={(e) => setSettings({ ...settings, suppressConfidence: parseFloat(e.target.value) })}
          className="w-full"
        />
        <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
          {Math.round(settings.suppressConfidence * 100)}% - Confidence to auto-suppress
        </p>
      </div>
      
      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          Pattern Expiry (days)
        </label>
        <input
          type="number"
          min="1"
          max="365"
          value={settings.patternExpiryDays}
          onChange={(e) => setSettings({ ...settings, patternExpiryDays: parseInt(e.target.value) })}
          className="w-full case-filter-control h-8"
        />
      </div>
      
      <div className="flex justify-end gap-3 pt-4">
        <button
          onClick={onClose}
          className="case-toolbar-btn"
        >
          Cancel
        </button>
        <button
          onClick={handleSave}
          className="case-toolbar-btn-primary"
        >
          Save Settings
        </button>
      </div>
    </div>
  );
};

export default FalsePositiveManager;
