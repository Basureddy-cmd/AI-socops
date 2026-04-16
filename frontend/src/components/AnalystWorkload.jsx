import { useState, useEffect } from 'react';
import { Users } from 'lucide-react';
import Card from './Card';
import Badge from './Badge';
import { API_BASE_URL } from '../config/api';

const AnalystWorkload = ({ onAnalystSelect }) => {
  const [analysts, setAnalysts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [timeRange, setTimeRange] = useState('24h');
  const [selectedAnalystId, setSelectedAnalystId] = useState(null);

  useEffect(() => {
    fetchAnalystWorkload();
  }, [timeRange]);

  const fetchAnalystWorkload = async () => {
    setLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/analyst-workload/analysts?timeRange=${timeRange}`);
      if (response.ok) {
        const data = await response.json();
        setAnalysts(data.analysts || []);
      } else {
        console.error('Error fetching analyst workload: Endpoint not available');
        setAnalysts([]);
      }
    } catch (error) {
      console.error('Error fetching analyst workload:', error);
      setAnalysts([]);
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'online': return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200';
      case 'busy': return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200';
      case 'available': return 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200';
      case 'offline': return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
      default: return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
    }
  };

  const getWorkloadColor = (percent) => {
    if (percent >= 80) return 'bg-red-500';
    if (percent >= 60) return 'bg-orange-500';
    if (percent >= 40) return 'bg-yellow-500';
    return 'bg-green-500';
  };

  const formatLastActivity = (timestamp) => {
    const now = new Date();
    const activity = new Date(timestamp);
    const diffMinutes = Math.floor((now - activity) / (1000 * 60));
    
    if (diffMinutes < 1) return 'Just now';
    if (diffMinutes < 60) return `${diffMinutes}m ago`;
    const diffHours = Math.floor(diffMinutes / 60);
    if (diffHours < 24) return `${diffHours} hours ago`;
    return `${Math.floor(diffHours / 24)} days ago`;
  };

  const getRecommendedAnalyst = () => {
    return analysts
      .filter(a => a.status === 'available' || a.status === 'online')
      .sort((a, b) => a.workload_percent - b.workload_percent)[0];
  };

  const AnalystCard = ({ analyst }) => {
    const isRecommended = analyst.id === getRecommendedAnalyst()?.id;
    const isSelected = selectedAnalystId === analyst.id;

    return (
      <div className={`border rounded-lg p-4 transition-all hover:shadow-md ${
        isRecommended 
          ? 'border-green-300 bg-green-50 dark:bg-green-900/20 dark:border-green-700' 
          : isSelected
            ? 'border-blue-300 bg-blue-50 dark:bg-blue-900/20 dark:border-blue-700'
            : 'border-gray-200 dark:border-gray-700'
      }`}>
        {/* Analyst Header */}
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-blue-100 dark:bg-blue-900/20 rounded-full flex items-center justify-center">
              <span className="font-medium text-blue-600 dark:text-blue-400">
                {analyst.name.split(' ').map(n => n[0]).join('')}
              </span>
            </div>
            <div>
              <h4 className="font-medium text-gray-900 dark:text-white">{analyst.name}</h4>
              <p className="text-sm text-gray-500 dark:text-gray-400">{analyst.shift}</p>
            </div>
          </div>
          
          <div className="flex items-center gap-2">
            <Badge className={getStatusColor(analyst.status)}>
              {analyst.status}
            </Badge>
            {isRecommended && (
              <Badge className="bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200">
                Recommended
              </Badge>
            )}
          </div>
        </div>

        {/* Workload Bar */}
        <div className="mb-3">
          <div className="flex items-center justify-between mb-1">
            <span className="text-sm text-gray-600 dark:text-gray-400">Workload</span>
            <span className="text-sm font-medium text-gray-900 dark:text-white">
              {analyst.workload_percent}%
            </span>
          </div>
          <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2">
            <div 
              className={`h-2 rounded-full transition-all duration-300 ${getWorkloadColor(analyst.workload_percent)}`}
              style={{ width: `${analyst.workload_percent}%` }}
            />
          </div>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-2 gap-3 mb-3">
          <div className="text-center">
            <div className="text-lg font-bold text-gray-900 dark:text-white">
              {analyst.active_alerts}
            </div>
            <div className="text-xs text-gray-500 dark:text-gray-400">Active</div>
          </div>
          <div className="text-center">
            <div className="text-lg font-bold text-gray-900 dark:text-white">
              {analyst.resolved_alerts}
            </div>
            <div className="text-xs text-gray-500 dark:text-gray-400">Resolved</div>
          </div>
          <div className="text-center">
            <div className="text-lg font-bold text-gray-900 dark:text-white">
              {analyst.avg_response_time}m
            </div>
            <div className="text-xs text-gray-500 dark:text-gray-400">Avg Response</div>
          </div>
          <div className="text-center">
            <div className="text-lg font-bold text-gray-900 dark:text-white">
              {analyst.performance.mttr}m
            </div>
            <div className="text-xs text-gray-500 dark:text-gray-400">MTTR</div>
          </div>
        </div>

        {/* Specialties */}
        <div className="mb-3">
          <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">Specialties:</p>
          <div className="flex flex-wrap gap-1">
            {analyst.specialties.map(specialty => (
              <Badge key={specialty} className="bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200 text-xs">
                {specialty}
              </Badge>
            ))}
          </div>
        </div>

        {/* Last Activity */}
        <div className="flex items-center justify-between text-xs text-gray-500 dark:text-gray-400 mb-3">
          <span>Last activity: {formatLastActivity(analyst.last_activity)}</span>
        </div>

        {/* Actions */}
        <div className="flex gap-2">
          <button
            onClick={() => {
              setSelectedAnalystId(analyst.id);
              onAnalystSelect && onAnalystSelect(analyst);
            }}
            disabled={analyst.status === 'offline'}
            className="flex-1 px-3 py-1 text-sm bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white rounded transition-colors"
          >
            Select for assignment
          </button>
          <button
            onClick={() => window.open(`mailto:${analyst.email}`, '_blank')}
            className="px-3 py-1 text-sm border border-gray-300 dark:border-gray-600 hover:bg-gray-50 dark:hover:bg-gray-700 rounded transition-colors"
          >
            Contact
          </button>
        </div>
      </div>
    );
  };

  if (loading) {
    return (
      <Card>
        <div className="animate-pulse space-y-4">
          <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded w-1/3"></div>
          <div className="space-y-3">
            {[1, 2, 3].map(i => (
              <div key={i} className="h-20 bg-gray-200 dark:bg-gray-700 rounded"></div>
            ))}
          </div>
        </div>
      </Card>
    );
  }

  const totalActiveAlerts = analysts.reduce((sum, a) => sum + (a.active_alerts || 0), 0);
  const avgWorkload = analysts.length > 0 ? analysts.reduce((sum, a) => sum + (a.workload_percent || 0), 0) / analysts.length : 0;
  const availableAnalysts = analysts.filter(a => a.status === 'available' || a.status === 'online').length;
  const recommended = getRecommendedAnalyst();

  return (
    <Card>
      <div className="space-y-4">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-purple-100 dark:bg-purple-900/20 rounded-lg">
              <Users className="w-5 h-5 text-purple-600 dark:text-purple-400" />
            </div>
            <div>
              <h3 className="font-semibold text-gray-900 dark:text-white">Team workload (assignment helper)</h3>
              <p className="text-sm text-gray-600 dark:text-gray-400">
                Use this to pick a lead analyst before assigning or promoting. {availableAnalysts} of {analysts.length} online/available.
              </p>
            </div>
          </div>
          
          <select
            value={timeRange}
            onChange={(e) => setTimeRange(e.target.value)}
            className="px-3 py-1 text-sm border border-gray-300 dark:border-gray-600 rounded bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
          >
            <option value="1h">Last Hour</option>
            <option value="24h">Last 24 Hours</option>
            <option value="7d">Last 7 Days</option>
          </select>
        </div>

        {/* Team Stats */}
        <div className="grid grid-cols-3 gap-4 p-4 bg-gray-50 dark:bg-gray-800/50 rounded-lg">
          <div className="text-center">
            <div className="text-2xl font-bold text-gray-900 dark:text-white">{totalActiveAlerts}</div>
            <div className="text-sm text-gray-500 dark:text-gray-400">Total Active Alerts</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-gray-900 dark:text-white">{avgWorkload.toFixed(0)}%</div>
            <div className="text-sm text-gray-500 dark:text-gray-400">Avg Workload</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-gray-900 dark:text-white">{availableAnalysts}</div>
            <div className="text-sm text-gray-500 dark:text-gray-400">Available</div>
          </div>
        </div>

        {/* Analyst Cards */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {analysts.map(analyst => (
            <AnalystCard key={analyst.id} analyst={analyst} />
          ))}
        </div>

        {/* Quick Assignment */}
        <div className="border-t border-gray-200 dark:border-gray-700 pt-4">
          <div className="flex items-center justify-between">
            <div>
              <h4 className="font-medium text-gray-900 dark:text-white">Quick Assignment</h4>
              <p className="text-sm text-gray-600 dark:text-gray-400">
                Recommended: {recommended?.name || 'No analysts available'}
              </p>
            </div>
            <button
              onClick={() => {
                if (!recommended) return;
                setSelectedAnalystId(recommended.id);
                onAnalystSelect && onAnalystSelect(recommended);
              }}
              disabled={!recommended}
              className="px-4 py-2 bg-green-600 hover:bg-green-700 disabled:bg-gray-400 text-white rounded-lg transition-colors"
            >
              Select recommended
            </button>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default AnalystWorkload;