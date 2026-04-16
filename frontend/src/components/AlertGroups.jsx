/**
 * Alert Groups Component
 * Displays grouped alerts with attack pattern analysis
 */
import React, { useState, useEffect, useRef } from 'react';
import { API_BASE_URL } from '../config/api';
import { 
  AlertTriangle, 
  Users, 
  Target, 
  Clock, 
  Shield, 
  TrendingUp,
  ChevronDown,
  ChevronRight,
  Activity,
  Zap
} from 'lucide-react';
import Card from './Card';
import Badge from './Badge';
import LoadingSpinner from './LoadingSpinner';

const AlertGroups = ({ timeRange = '24h', filters = {} }) => {
  const [groups, setGroups] = useState([]);
  const [ungrouped, setUngrouped] = useState([]);
  const [stats, setStats] = useState({});
  const [campaigns, setCampaigns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [expandedGroups, setExpandedGroups] = useState(new Set());
  const [showCampaignsOnly, setShowCampaignsOnly] = useState(false);
  const abortControllerRef = useRef(null);

  useEffect(() => {
    fetchAlertGroups();
    
    // Cleanup function to cancel ongoing requests
    return () => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
    };
  }, [timeRange, JSON.stringify(filters)]);

  const fetchAlertGroups = async () => {
    // Cancel previous request if still running
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    
    // Create new abort controller for this request
    abortControllerRef.current = new AbortController();
    
    try {
      setLoading(true);
      setError(null);

      const response = await fetch(`${API_BASE_URL}/api/alert-grouping/group`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          timeRange,
          filters,
          includeUngrouped: true
        }),
        signal: abortControllerRef.current.signal
      });

      const data = await response.json();
      
      if (data.success) {
        setGroups(data.data.groups || []);
        setUngrouped(data.data.ungrouped || []);
        setStats(data.data.stats || {});
        setCampaigns(data.data.campaigns || []);
      } else {
        setError(data.message || 'Failed to fetch alert groups');
      }
    } catch (error) {
      // Don't show error for aborted requests
      if (error.name !== 'AbortError') {
        console.error('Error fetching alert groups:', error);
        setError('Network error while fetching alert groups');
      }
    } finally {
      setLoading(false);
    }
  };

  const toggleGroupExpansion = (groupId) => {
    const newExpanded = new Set(expandedGroups);
    if (newExpanded.has(groupId)) {
      newExpanded.delete(groupId);
    } else {
      newExpanded.add(groupId);
    }
    setExpandedGroups(newExpanded);
  };

  const getSeverityColor = (severity) => {
    const colors = {
      'Critical': 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
      'High': 'bg-orange-100 text-orange-800 dark:bg-orange-900/40 dark:text-orange-200',
      'Medium': 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/40 dark:text-yellow-200',
      'Low': 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200'
    };
    return colors[severity] || 'bg-gray-100 text-gray-800 dark:bg-gray-900/40 dark:text-gray-200';
  };

  const getPatternIcon = (pattern) => {
    const icons = {
      'same_source_same_target': Target,
      'same_rule_same_target': Shield,
      'same_source_multiple_targets': Users,
      'time_correlation': Clock,
      'same_mitre_technique': Zap,
      'same_agent': Activity
    };
    return icons[pattern] || AlertTriangle;
  };

  const formatTime = (timestamp) => {
    if (!timestamp) return 'N/A';
    try {
      return new Date(timestamp).toLocaleString();
    } catch {
      return 'Invalid Date';
    }
  };

  const displayedGroups = showCampaignsOnly 
    ? groups.filter(group => group.campaign)
    : groups;

  if (loading) {
    return (
      <Card>
        <div className="flex items-center justify-center py-8">
          <LoadingSpinner size="lg" />
          <span className="ml-3 text-gray-600 dark:text-gray-400">Analyzing alert patterns...</span>
        </div>
      </Card>
    );
  }

  if (error) {
    return (
      <Card>
        <div className="text-center py-8">
          <AlertTriangle className="mx-auto text-red-500 mb-4" size={48} />
          <p className="text-red-600 dark:text-red-400">{error}</p>
          <button 
            onClick={fetchAlertGroups}
            className="mt-4 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors"
          >
            Retry
          </button>
        </div>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      {/* Statistics Header */}
      <Card>
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">Alert Grouping Analysis</h3>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowCampaignsOnly(!showCampaignsOnly)}
              className={`px-3 py-1 rounded-lg text-sm transition-colors ${
                showCampaignsOnly 
                  ? 'bg-purple-100 text-purple-800 dark:bg-purple-900/40 dark:text-purple-200' 
                  : 'bg-gray-100 text-gray-800 dark:bg-gray-900/40 dark:text-gray-200'
              }`}
            >
              <TrendingUp size={16} className="inline mr-1" />
              Campaigns Only
            </button>
            <button 
              onClick={fetchAlertGroups}
              className="p-2 text-gray-600 hover:text-gray-900 dark:text-gray-400 dark:hover:text-white transition-colors"
            >
              <Activity size={16} />
            </button>
          </div>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="text-center">
            <div className="text-2xl font-bold text-blue-600 dark:text-blue-400">{stats.total_alerts || 0}</div>
            <div className="text-sm text-gray-600 dark:text-gray-400">Total Alerts</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-green-600 dark:text-green-400">{stats.groups_found || 0}</div>
            <div className="text-sm text-gray-600 dark:text-gray-400">Groups Found</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-purple-600 dark:text-purple-400">{stats.grouped_alerts || 0}</div>
            <div className="text-sm text-gray-600 dark:text-gray-400">Grouped Alerts</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-orange-600 dark:text-orange-400">
              {stats.grouping_efficiency ? `${stats.grouping_efficiency.toFixed(1)}%` : '0%'}
            </div>
            <div className="text-sm text-gray-600 dark:text-gray-400">Grouping Efficiency</div>
          </div>
        </div>

        {/* Campaigns Summary */}
        {campaigns.length > 0 && (
          <div className="mt-4 p-3 bg-purple-50 dark:bg-purple-900/20 border border-purple-200 dark:border-purple-800 rounded-lg">
            <div className="flex items-center gap-2">
              <TrendingUp size={16} className="text-purple-600 dark:text-purple-400" />
              <span className="text-sm font-medium text-purple-800 dark:text-purple-200">
                {campaigns.length} potential campaign{campaigns.length !== 1 ? 's' : ''} identified
              </span>
            </div>
          </div>
        )}
      </Card>

      {/* Alert Groups */}
      {displayedGroups.length === 0 ? (
        <Card>
          <div className="text-center py-8">
            <AlertTriangle className="mx-auto text-gray-400 mb-4" size={48} />
            <p className="text-gray-600 dark:text-gray-400">
              {showCampaignsOnly ? 'No campaigns found' : 'No alert groups found'}
            </p>
            <p className="text-sm text-gray-500 dark:text-gray-500 mt-2">
              Try adjusting the time range or filters
            </p>
          </div>
        </Card>
      ) : (
        <div className="space-y-4">
          {displayedGroups.map((group) => {
            const isExpanded = expandedGroups.has(group.group_id);
            const PatternIcon = getPatternIcon(group.primary_pattern);
            
            return (
              <Card key={group.group_id} className="border-l-4 border-l-blue-500">
                {/* Group Header */}
                <div 
                  className="flex items-center justify-between cursor-pointer p-4"
                  onClick={() => toggleGroupExpansion(group.group_id)}
                >
                  <div className="flex items-center gap-3">
                    <div className="flex items-center gap-2">
                      {isExpanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
                      <PatternIcon size={20} className="text-blue-600 dark:text-blue-400" />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-sm font-medium text-blue-600 dark:text-blue-400">
                          {group.group_id}
                        </span>
                        <Badge className={getSeverityColor(group.highest_severity)} size="sm">
                          {group.highest_severity}
                        </Badge>
                        {group.campaign && (
                          <Badge className="bg-purple-100 text-purple-800 dark:bg-purple-900/40 dark:text-purple-200" size="sm">
                            Campaign
                          </Badge>
                        )}
                      </div>
                      <div className="text-sm text-gray-600 dark:text-gray-400">
                        {group.pattern_description}
                      </div>
                    </div>
                  </div>
                  
                  <div className="flex items-center gap-4 text-sm">
                    <div className="text-center">
                      <div className="font-semibold text-gray-900 dark:text-white">{group.alert_count}</div>
                      <div className="text-gray-600 dark:text-gray-400">Alerts</div>
                    </div>
                    <div className="text-center">
                      <div className="font-semibold text-gray-900 dark:text-white">{group.sources.length}</div>
                      <div className="text-gray-600 dark:text-gray-400">Sources</div>
                    </div>
                    <div className="text-center">
                      <div className="font-semibold text-gray-900 dark:text-white">{group.targets.length}</div>
                      <div className="text-gray-600 dark:text-gray-400">Targets</div>
                    </div>
                  </div>
                </div>

                {/* Expanded Content */}
                {isExpanded && (
                  <div className="border-t border-gray-200 dark:border-gray-700 p-4">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      {/* Attack Details */}
                      <div>
                        <h4 className="font-medium text-gray-900 dark:text-white mb-3">Attack Details</h4>
                        <div className="space-y-2 text-sm">
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Similarity Score:</span>
                            <span className="font-medium">{(group.similarity_score * 100).toFixed(1)}%</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600 dark:text-gray-400">Time Range:</span>
                            <span className="font-medium">
                              {formatTime(group.time_range.start)} - {formatTime(group.time_range.end)}
                            </span>
                          </div>
                          {group.mitre_techniques.length > 0 && (
                            <div>
                              <span className="text-gray-600 dark:text-gray-400">MITRE Techniques:</span>
                              <div className="mt-1 flex flex-wrap gap-1">
                                {group.mitre_techniques.map(tech => (
                                  <Badge key={tech} className="bg-indigo-100 text-indigo-800 dark:bg-indigo-900/40 dark:text-indigo-200" size="sm">
                                    {tech}
                                  </Badge>
                                ))}
                              </div>
                            </div>
                          )}
                        </div>
                      </div>

                      {/* Sources and Targets */}
                      <div>
                        <h4 className="font-medium text-gray-900 dark:text-white mb-3">Network Scope</h4>
                        <div className="space-y-2 text-sm">
                          <div>
                            <span className="text-gray-600 dark:text-gray-400">Sources:</span>
                            <div className="mt-1 flex flex-wrap gap-1">
                              {group.sources.map(source => (
                                <span key={source} className="font-mono text-xs bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200 px-2 py-1 rounded">
                                  {source}
                                </span>
                              ))}
                            </div>
                          </div>
                          <div>
                            <span className="text-gray-600 dark:text-gray-400">Targets:</span>
                            <div className="mt-1 flex flex-wrap gap-1">
                              {group.targets.map(target => (
                                <span key={target} className="font-mono text-xs bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200 px-2 py-1 rounded">
                                  {target}
                                </span>
                              ))}
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>

                    {/* Campaign Information */}
                    {group.campaign && (
                      <div className="mt-4 p-3 bg-purple-50 dark:bg-purple-900/20 border border-purple-200 dark:border-purple-800 rounded-lg">
                        <h4 className="font-medium text-purple-800 dark:text-purple-200 mb-2">Campaign Analysis</h4>
                        <div className="text-sm space-y-1">
                          <div className="flex justify-between">
                            <span className="text-purple-600 dark:text-purple-400">Campaign Likelihood:</span>
                            <span className="font-medium text-purple-800 dark:text-purple-200">
                              {(group.campaign.campaign_likelihood * 100).toFixed(1)}%
                            </span>
                          </div>
                          <div>
                            <span className="text-purple-600 dark:text-purple-400">Recommended Actions:</span>
                            <ul className="mt-1 ml-4 list-disc text-purple-700 dark:text-purple-300">
                              {group.campaign.recommended_actions.map((action, idx) => (
                                <li key={idx}>{action}</li>
                              ))}
                            </ul>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </Card>
            );
          })}
        </div>
      )}

      {/* Ungrouped Alerts Summary */}
      {ungrouped.length > 0 && (
        <Card>
          <div className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <h4 className="font-medium text-gray-900 dark:text-white">Ungrouped Alerts</h4>
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  {ungrouped.length} alerts didn't match any grouping patterns
                </p>
              </div>
              <Badge className="bg-gray-100 text-gray-800 dark:bg-gray-900/40 dark:text-gray-200">
                {ungrouped.length}
              </Badge>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
};

export default AlertGroups;
