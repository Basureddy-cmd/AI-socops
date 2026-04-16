/**
 * Test Alerts Panel
 * Displays test alerts for demonstration purposes
 */
import React, { useState, useEffect } from 'react';
import { API_BASE_URL } from '../config/api';
import { 
  AlertTriangle, 
  Play, 
  RefreshCw, 
  Trash2,
  Zap,
  Activity,
  TrendingUp
} from 'lucide-react';
import Card from './Card';
import Badge from './Badge';
import LoadingSpinner from './LoadingSpinner';

const TestAlertsPanel = () => {
  const [testAlerts, setTestAlerts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [lastCreated, setLastCreated] = useState(null);
  const [showAlerts, setShowAlerts] = useState(false);

  const fetchTestAlerts = async () => {
    setLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/test/create-batch`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ count: 15 })
      });
      
      const data = await response.json();
      if (data.success) {
        setTestAlerts(data.data.alerts);
        setLastCreated(new Date());
        setShowAlerts(true);
      }
    } catch (error) {
      console.error('Error creating test alerts:', error);
    } finally {
      setLoading(false);
    }
  };

  const clearTestAlerts = () => {
    setTestAlerts([]);
    setShowAlerts(false);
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

  const formatTime = (timestamp) => {
    try {
      return new Date(timestamp).toLocaleString();
    } catch {
      return timestamp;
    }
  };

  return (
    <Card>
      <div className="p-4">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white flex items-center gap-2">
              <Zap className="text-blue-600" size={20} />
              Test Alerts Demo
            </h3>
            <p className="text-sm text-gray-600 dark:text-gray-400">
              Generate sample alerts to test the SOC platform
            </p>
          </div>
          <div className="flex items-center gap-2">
            {lastCreated && (
              <span className="text-xs text-gray-500 dark:text-gray-400">
                Last: {lastCreated.toLocaleTimeString()}
              </span>
            )}
          </div>
        </div>

        <div className="flex gap-3 mb-4">
          <button
            onClick={fetchTestAlerts}
            disabled={loading}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white rounded-lg transition-colors flex items-center gap-2"
          >
            {loading ? (
              <>
                <RefreshCw size={16} className="animate-spin" />
                Creating...
              </>
            ) : (
              <>
                <Play size={16} />
                Create 15 Test Alerts
              </>
            )}
          </button>
          
          <button
            onClick={clearTestAlerts}
            disabled={testAlerts.length === 0}
            className="px-4 py-2 border border-gray-300 dark:border-gray-600 hover:bg-gray-50 dark:hover:bg-gray-700 disabled:opacity-50 disabled:cursor-not-allowed rounded-lg transition-colors flex items-center gap-2"
          >
            <Trash2 size={16} />
            Clear
          </button>
        </div>

        {testAlerts.length > 0 && (
          <div className="space-y-2">
            <div className="flex items-center justify-between text-sm">
              <span className="font-medium text-gray-900 dark:text-white">
                {testAlerts.length} Test Alerts Created
              </span>
              <Badge className="bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200">
                Demo Mode
              </Badge>
            </div>

            <div className="max-h-96 overflow-y-auto space-y-2">
              {testAlerts.map((alert, index) => (
                <div
                  key={alert.alert_id}
                  className="border border-gray-200 dark:border-gray-700 rounded-lg p-3 hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors"
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <span className="font-mono text-xs text-blue-600 dark:text-blue-400">
                          {alert.alert_id}
                        </span>
                        <Badge className={getSeverityColor(alert.severity)} size="sm">
                          {alert.severity}
                        </Badge>
                        {alert.mitre_id && (
                          <Badge className="bg-purple-100 text-purple-800 dark:bg-purple-900/40 dark:text-purple-200" size="sm">
                            {alert.mitre_id}
                          </Badge>
                        )}
                      </div>
                      
                      <div className="text-sm font-medium text-gray-900 dark:text-white mb-1">
                        {alert.rule_name}
                      </div>
                      
                      <div className="text-xs text-gray-600 dark:text-gray-400 mb-2">
                        {alert.description}
                      </div>
                      
                      <div className="grid grid-cols-2 gap-4 text-xs">
                        <div>
                          <span className="text-gray-500">Target:</span>
                          <span className="font-mono text-gray-900 dark:text-white ml-1">
                            {alert.target_host}
                          </span>
                        </div>
                        <div>
                          <span className="text-gray-500">Source:</span>
                          <span className="font-mono text-gray-900 dark:text-white ml-1">
                            {alert.source_ip}
                          </span>
                        </div>
                        <div>
                          <span className="text-gray-500">Agent:</span>
                          <span className="font-mono text-gray-900 dark:text-white ml-1">
                            {alert.agent_name}
                          </span>
                        </div>
                        <div>
                          <span className="text-gray-500">Time:</span>
                          <span className="text-gray-900 dark:text-white ml-1">
                            {formatTime(alert.timestamp)}
                          </span>
                        </div>
                      </div>
                    </div>
                    
                    <div className="ml-4">
                      <div className="text-xs text-gray-500 mb-1">
                        Risk Score
                      </div>
                      <div className="text-lg font-bold text-gray-900 dark:text-white">
                        {alert.risk_score}
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {testAlerts.length === 0 && !loading && (
          <div className="text-center py-8">
            <Activity className="mx-auto text-gray-400 mb-4" size={48} />
            <p className="text-gray-600 dark:text-gray-400 mb-4">
              No test alerts created yet
            </p>
            <p className="text-sm text-gray-500 dark:text-gray-500">
              Click "Create 15 Test Alerts" to see the system in action
            </p>
          </div>
        )}
      </div>
    </Card>
  );
};

export default TestAlertsPanel;
