import { useState, useEffect } from 'react';
import { Search, TrendingUp, AlertTriangle, Shield, Globe, Clock, Filter, Download } from 'lucide-react';
import Card from './Card';
import Badge from './Badge';
import { API_BASE_URL } from '../config/api';

const ThreatIntelDashboard = () => {
  const [indicators, setIndicators] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    type: 'all', // ip, domain, hash, url, all
    reputation: 'all', // malicious, suspicious, clean, all
    timeRange: '7d' // 24h, 7d, 30d
  });
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedIndicator, setSelectedIndicator] = useState(null);
  const [showDetails, setShowDetails] = useState(false);

  useEffect(() => {
    fetchThreatIntelData();
    fetchThreatIntelAnalytics();
  }, [filters, searchTerm]);

  const fetchThreatIntelData = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        ...Object.fromEntries(Object.entries(filters).filter(([_, v]) => v && v !== 'all')),
        search: searchTerm
      });

      const response = await fetch(`${API_BASE_URL}/api/threat-intelligence/indicators?${params}`);
      const data = await response.json();
      
      if (data.success) {
        setIndicators(data.indicators || []);
      }
    } catch (error) {
      console.error('Error fetching threat intelligence:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchThreatIntelAnalytics = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/threat-intelligence/analytics`);
      const data = await response.json();
      
      if (data.success) {
        setAnalytics(data.analytics);
      }
    } catch (error) {
      console.error('Error fetching analytics:', error);
    }
  };

  const enrichIndicator = async (indicator) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/threat-intelligence/${indicator}/enrich`, {
        method: 'POST'
      });
      
      if (response.ok) {
        fetchThreatIntelData(); // Refresh data
      }
    } catch (error) {
      console.error('Error enriching indicator:', error);
    }
  };

  const getReputationColor = (reputation) => {
    if (reputation === 'malicious') return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200';
    if (reputation === 'suspicious') return 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200';
    return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200';
  };

  const getReputationIcon = (reputation) => {
    if (reputation === 'malicious') return <AlertTriangle size={16} />;
    if (reputation === 'suspicious') return <AlertTriangle size={16} />;
    return <Shield size={16} />;
  };

  const getTypeIcon = (type) => {
    switch (type) {
      case 'ip': return <Globe size={16} />;
      case 'domain': return <Globe size={16} />;
      case 'hash': return <Shield size={16} />;
      case 'url': return <Globe size={16} />;
      default: return <Shield size={16} />;
    }
  };

  if (loading) {
    return (
      <Card>
        <div className="animate-pulse space-y-4">
          <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded w-1/3"></div>
          <div className="space-y-3">
            {[1, 2, 3, 4, 5].map(i => (
              <div key={i} className="h-16 bg-gray-200 dark:bg-gray-700 rounded"></div>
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
          <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Threat Intelligence</h2>
          <p className="text-sm text-gray-600 dark:text-gray-400">
            Monitor and analyze threat indicators across multiple sources
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => fetchThreatIntelData()}
            className="flex items-center gap-2 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700"
          >
            <Clock size={16} />
            Refresh
          </button>
          <button
            onClick={() => {/* Export functionality */}}
            className="flex items-center gap-2 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700"
          >
            <Download size={16} />
            Export
          </button>
        </div>
      </div>

      {/* Analytics Overview */}
      {analytics && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <Card>
            <div className="flex items-center gap-3">
              <div className="p-2 bg-blue-100 dark:bg-blue-900/20 rounded-lg">
                <Shield className="text-blue-600 dark:text-blue-400" size={20} />
              </div>
              <div>
                <div className="text-2xl font-bold text-gray-900 dark:text-white">
                  {analytics.total_indicators}
                </div>
                <div className="text-sm text-gray-500 dark:text-gray-400">Total Indicators</div>
              </div>
            </div>
          </Card>
          
          <Card>
            <div className="flex items-center gap-3">
              <div className="p-2 bg-red-100 dark:bg-red-900/20 rounded-lg">
                <AlertTriangle className="text-red-600 dark:text-red-400" size={20} />
              </div>
              <div>
                <div className="text-2xl font-bold text-gray-900 dark:text-white">
                  {analytics.malicious_count}
                </div>
                <div className="text-sm text-gray-500 dark:text-gray-400">Malicious</div>
              </div>
            </div>
          </Card>
          
          <Card>
            <div className="flex items-center gap-3">
              <div className="p-2 bg-orange-100 dark:bg-orange-900/20 rounded-lg">
                <AlertTriangle className="text-orange-600 dark:text-orange-400" size={20} />
              </div>
              <div>
                <div className="text-2xl font-bold text-gray-900 dark:text-white">
                  {analytics.suspicious_count}
                </div>
                <div className="text-sm text-gray-500 dark:text-gray-400">Suspicious</div>
              </div>
            </div>
          </Card>
          
          <Card>
            <div className="flex items-center gap-3">
              <div className="p-2 bg-green-100 dark:bg-green-900/20 rounded-lg">
                <TrendingUp className="text-green-600 dark:text-green-400" size={20} />
              </div>
              <div>
                <div className="text-2xl font-bold text-gray-900 dark:text-white">
                  {analytics.recent_24h}
                </div>
                <div className="text-sm text-gray-500 dark:text-gray-400">Last 24h</div>
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* Filters and Search */}
      <Card>
        <div className="flex items-center gap-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" size={16} />
            <input
              type="text"
              placeholder="Search indicators..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-10 pr-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800"
            />
          </div>
          
          <select
            value={filters.type}
            onChange={(e) => setFilters({ ...filters, type: e.target.value })}
            className="px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800"
          >
            <option value="all">All Types</option>
            <option value="ip">IP Addresses</option>
            <option value="domain">Domains</option>
            <option value="hash">Hashes</option>
            <option value="url">URLs</option>
          </select>
          
          <select
            value={filters.reputation}
            onChange={(e) => setFilters({ ...filters, reputation: e.target.value })}
            className="px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800"
          >
            <option value="all">All Reputations</option>
            <option value="malicious">Malicious</option>
            <option value="suspicious">Suspicious</option>
            <option value="clean">Clean</option>
          </select>
          
          <select
            value={filters.timeRange}
            onChange={(e) => setFilters({ ...filters, timeRange: e.target.value })}
            className="px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800"
          >
            <option value="24h">Last 24h</option>
            <option value="7d">Last 7 days</option>
            <option value="30d">Last 30 days</option>
          </select>
        </div>
      </Card>

      {/* Indicators List */}
      <Card>
        <div className="space-y-4">
          {indicators.length === 0 ? (
            <div className="text-center py-8">
              <Shield className="mx-auto text-gray-400 mb-4" size={48} />
              <p className="text-gray-500 dark:text-gray-400">No threat indicators found</p>
            </div>
          ) : (
            indicators.map((indicator) => (
              <div key={indicator.id} className="border border-gray-200 dark:border-gray-700 rounded-lg p-4">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-2">
                      <div className="flex items-center gap-2">
                        {getTypeIcon(indicator.type)}
                        <h3 className="font-medium text-gray-900 dark:text-white font-mono">
                          {indicator.indicator}
                        </h3>
                      </div>
                      <Badge className={getReputationColor(indicator.reputation)}>
                        <div className="flex items-center gap-1">
                          {getReputationIcon(indicator.reputation)}
                          {indicator.reputation}
                        </div>
                      </Badge>
                      <Badge className="bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200">
                        {indicator.type.toUpperCase()}
                      </Badge>
                    </div>
                    
                    <div className="grid grid-cols-3 gap-4 text-sm text-gray-600 dark:text-gray-400 mb-2">
                      <div>
                        <span className="font-medium">Reputation Score:</span> {indicator.reputation_score}/100
                      </div>
                      <div>
                        <span className="font-medium">Sources:</span> {indicator.sources?.length || 0}
                      </div>
                      <div>
                        <span className="font-medium">Last Seen:</span> {new Date(indicator.last_seen).toLocaleString()}
                      </div>
                    </div>
                    
                    {indicator.threat_types && indicator.threat_types.length > 0 && (
                      <div className="flex flex-wrap gap-1 mb-2">
                        {indicator.threat_types.map((threat, index) => (
                          <Badge key={index} className="bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200 text-xs">
                            {threat}
                          </Badge>
                        ))}
                      </div>
                    )}
                    
                    {indicator.confidence && (
                      <div className="text-sm text-gray-500 dark:text-gray-400">
                        Confidence: {Math.round(indicator.confidence * 100)}%
                      </div>
                    )}
                  </div>
                  
                  <div className="flex items-center gap-2 ml-4">
                    <button
                      onClick={() => {
                        setSelectedIndicator(indicator);
                        setShowDetails(true);
                      }}
                      className="px-3 py-1 text-sm border border-gray-300 dark:border-gray-600 rounded hover:bg-gray-50 dark:hover:bg-gray-700"
                    >
                      Details
                    </button>
                    <button
                      onClick={() => enrichIndicator(indicator.indicator)}
                      className="px-3 py-1 text-sm bg-blue-600 hover:bg-blue-700 text-white rounded"
                    >
                      Enrich
                    </button>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </Card>

      {/* Indicator Details Modal */}
      {showDetails && selectedIndicator && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white dark:bg-gray-800 rounded-lg p-6 max-w-4xl w-full mx-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold">Indicator Details</h3>
              <button
                onClick={() => setShowDetails(false)}
                className="text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200"
              >
                ×
              </button>
            </div>
            
            <IndicatorDetails indicator={selectedIndicator} />
          </div>
        </div>
      )}
    </div>
  );
};

// Indicator Details Component
const IndicatorDetails = ({ indicator }) => {
  return (
    <div className="space-y-6">
      {/* Basic Information */}
      <div>
        <h4 className="font-medium text-gray-900 dark:text-white mb-3">Basic Information</h4>
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <span className="font-medium text-gray-600 dark:text-gray-400">Indicator:</span>
            <div className="font-mono text-gray-900 dark:text-white">{indicator.indicator}</div>
          </div>
          <div>
            <span className="font-medium text-gray-600 dark:text-gray-400">Type:</span>
            <div className="text-gray-900 dark:text-white">{indicator.type.toUpperCase()}</div>
          </div>
          <div>
            <span className="font-medium text-gray-600 dark:text-gray-400">Reputation:</span>
            <div className="text-gray-900 dark:text-white">{indicator.reputation}</div>
          </div>
          <div>
            <span className="font-medium text-gray-600 dark:text-gray-400">Score:</span>
            <div className="text-gray-900 dark:text-white">{indicator.reputation_score}/100</div>
          </div>
        </div>
      </div>

      {/* Threat Intelligence Sources */}
      {indicator.sources && indicator.sources.length > 0 && (
        <div>
          <h4 className="font-medium text-gray-900 dark:text-white mb-3">Threat Intelligence Sources</h4>
          <div className="space-y-2">
            {indicator.sources.map((source, index) => (
              <div key={index} className="border border-gray-200 dark:border-gray-700 rounded p-3">
                <div className="font-medium text-gray-900 dark:text-white">{source.name}</div>
                <div className="text-sm text-gray-600 dark:text-gray-400">
                  Last updated: {new Date(source.last_updated).toLocaleString()}
                </div>
                {source.details && (
                  <div className="text-sm text-gray-500 dark:text-gray-400 mt-1">
                    {source.details}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Threat Types */}
      {indicator.threat_types && indicator.threat_types.length > 0 && (
        <div>
          <h4 className="font-medium text-gray-900 dark:text-white mb-3">Threat Types</h4>
          <div className="flex flex-wrap gap-2">
            {indicator.threat_types.map((threat, index) => (
              <Badge key={index} className="bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200">
                {threat}
              </Badge>
            ))}
          </div>
        </div>
      )}

      {/* Timeline */}
      <div>
        <h4 className="font-medium text-gray-900 dark:text-white mb-3">Timeline</h4>
        <div className="space-y-2 text-sm">
          <div>
            <span className="font-medium text-gray-600 dark:text-gray-400">First Seen:</span>
            <div className="text-gray-900 dark:text-white">
              {new Date(indicator.first_seen).toLocaleString()}
            </div>
          </div>
          <div>
            <span className="font-medium text-gray-600 dark:text-gray-400">Last Seen:</span>
            <div className="text-gray-900 dark:text-white">
              {new Date(indicator.last_seen).toLocaleString()}
            </div>
          </div>
          {indicator.last_updated && (
            <div>
              <span className="font-medium text-gray-600 dark:text-gray-400">Last Updated:</span>
              <div className="text-gray-900 dark:text-white">
                {new Date(indicator.last_updated).toLocaleString()}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default ThreatIntelDashboard;
