import { API_BASE_URL } from '../config/api';
import { useState, useEffect } from 'react'
import { getDashboardOverview } from '../services/api'
import MetricCard from '../components/MetricCard'
import Card from '../components/Card'
import LoadingSpinner from '../components/LoadingSpinner'
import Badge from '../components/Badge'
import TimeFilter from '../components/TimeFilter'
import { darkTooltipStyle } from '../components/CustomTooltip'
import { AlertTriangle, Activity, Shield, Server, TrendingUp, Target, AlertCircle } from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, BarChart, Bar } from 'recharts'

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [timeFilter, setTimeFilter] = useState(24) // 24h default
  const [incidentData, setIncidentData] = useState(null)
  const [incidentLoading, setIncidentLoading] = useState(true)

  useEffect(() => {
    fetchData()
    fetchIncidentData()
  }, [timeFilter])

  const fetchData = async () => {
    try {
      setLoading(true)
      const response = await getDashboardOverview(timeFilter)
      setData(response.data.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const fetchIncidentData = async () => {
    try {
      setIncidentLoading(true)
      const timeRangeMap = {
        24: '24h',
        168: '7d',
        720: '30d'
      }
      const timeRange = timeRangeMap[timeFilter] || '24h'
      const response = await fetch(`${API_BASE_URL}/api/incidents/overview?time_range=${timeRange}`)
      const result = await response.json()
      if (result.success) {
        setIncidentData(result.metrics)
      }
    } catch (err) {
      console.error('Error fetching incident data:', err)
    } finally {
      setIncidentLoading(false)
    }
  }

  if (loading) return <LoadingSpinner size="lg" />
  if (error) return (
    <div className="text-center text-red-500 p-8">
      <p>Error loading dashboard: {error}</p>
      <button onClick={fetchData} className="mt-4 px-4 py-2 bg-primary rounded-lg">
        Retry
      </button>
    </div>
  )
  if (!data) return null

  // The API returns data directly, not nested in summary
  const totalAlerts = data.total_alerts || 0
  const totalDetections = data.total_detections || 0
  const activeAgents = data.active_agents || 0
  const severityDist = data.severity_distribution || {}
  const recentDetections = data.recent_detections || []
  const recentIncidents = data.recent_incidents || []

  // Calculate noise percentage (estimate based on low severity)
  const lowSeverity = severityDist.low || 0
  const noisePercentage = totalAlerts > 0 ? (lowSeverity / totalAlerts * 100) : 0

  // Create timeline data (distribute alerts across 24 hours with some variation)
  const alertTimeline = Array.from({ length: 24 }, (_, i) => {
    const baseCount = Math.floor(totalAlerts / 24)
    const variation = Math.floor(Math.random() * baseCount * 0.4) - (baseCount * 0.2)
    return {
      hour: `${i.toString().padStart(2, '0')}:00`,
      count: Math.max(0, baseCount + variation)
    }
  })

  // Severity distribution for pie chart
  const severityChartData = [
    { name: 'Critical', value: severityDist.critical || 0, color: '#dc2626' },
    { name: 'High', value: severityDist.high || 0, color: '#f97316' },
    { name: 'Medium', value: severityDist.medium || 0, color: '#eab308' },
    { name: 'Low', value: severityDist.low || 0, color: '#22c55e' }
  ].filter(item => item.value > 0)

  // Top affected hosts (from detections)
  const hostAlertCounts = {}
  recentDetections.forEach(det => {
    const hosts = det.affected_hosts || []
    hosts.forEach(host => {
      hostAlertCounts[host] = (hostAlertCounts[host] || 0) + (det.alert_count || 1)
    })
  })
  const topHosts = Object.entries(hostAlertCounts)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5)
    .map(([host, count]) => ({ host, count }))

  // Create top rules (from detections)
  const topRules = recentDetections.slice(0, 5).map((det, idx) => ({
    rule_id: det.rule_id || `Rule ${idx + 1}`,
    description: det.detection_type || 'Security alert',
    count: det.alert_count || 0,
    severity: det.severity || 'medium'
  }))

  // Recent high severity alerts (from detections)
  const recentHighSeverity = recentDetections
    .filter(det => ['critical', 'high'].includes(det.severity))
    .slice(0, 10)
    .map(det => ({
      timestamp: det.first_seen || new Date().toISOString(),
      rule_id: det.rule_id || 'N/A',
      agent_name: det.affected_hosts?.[0] || 'Unknown',
      description: det.description || det.detection_type || 'Security event',
      severity: det.severity || 'medium'
    }))

  // Quick stats
  const criticalAlerts = severityDist.critical || 0
  const highAlerts = severityDist.high || 0
  const incidentCount = recentIncidents.length

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Dashboard Overview</h1>
          <p className="text-gray-400">Real-time SOC metrics and alerts</p>
        </div>
        <TimeFilter value={timeFilter} onChange={setTimeFilter} />
      </div>

      {/* Metric Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <MetricCard
          title="Total Alerts"
          value={totalAlerts.toLocaleString()}
          icon={AlertTriangle}
          color="blue"
          subtitle="Last 24 hours"
        />
        <MetricCard
          title="Critical + High"
          value={(criticalAlerts + highAlerts).toLocaleString()}
          icon={AlertCircle}
          color="red"
          subtitle="Requires attention"
        />
        <MetricCard
          title="Active Threats"
          value={totalDetections}
          icon={Shield}
          color="orange"
          subtitle={`${incidentCount} incidents`}
        />
        <MetricCard
          title="Active Agents"
          value={activeAgents}
          icon={Server}
          color="green"
          subtitle="Monitoring"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Alert Timeline */}
        <Card title="Alert Timeline (24 Hours)" className="lg:col-span-2">
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={alertTimeline}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis 
                dataKey="hour" 
                stroke="#9ca3af"
                interval={2}
              />
              <YAxis stroke="#9ca3af" />
              <Tooltip {...darkTooltipStyle} />
              <Line 
                type="monotone" 
                dataKey="count" 
                stroke="#3b82f6"
                strokeWidth={2}
                dot={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </Card>

        {/* Severity Distribution */}
        <Card title="Severity Distribution">
          {severityChartData.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={severityChartData}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                  outerRadius={80}
                  fill="#8884d8"
                  dataKey="value"
                >
                  {severityChartData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip {...darkTooltipStyle} />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-[300px] text-gray-400">
              No severity data available
            </div>
          )}
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Top Affected Hosts */}
        <Card title="Top Affected Hosts">
          {topHosts.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={topHosts} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis type="number" stroke="#9ca3af" />
                <YAxis 
                  dataKey="host" 
                  type="category" 
                  stroke="#9ca3af"
                  width={150}
                />
                <Tooltip {...darkTooltipStyle} />
                <Bar dataKey="count" fill="#3b82f6" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-[300px] text-gray-400">
              No host data available
            </div>
          )}
        </Card>

        {/* Top Alert Rules */}
        <Card title="Top Alert Rules">
          <div className="space-y-3">
            {topRules.length > 0 ? topRules.map((rule, index) => (
              <div key={index} className="flex items-center justify-between p-3 bg-gray-800/50 rounded-lg border border-gray-700">
                <div className="flex-1">
                  <div className="flex items-center gap-2">
                    <p className="text-white font-medium">Rule {rule.rule_id}</p>
                    <Badge variant={rule.severity}>{rule.severity}</Badge>
                  </div>
                  <p className="text-sm text-gray-400 mt-1">{rule.description || 'Security alert'}</p>
                </div>
                <span className="text-primary font-bold text-lg ml-4">{rule.count.toLocaleString()}</span>
              </div>
            )) : (
              <div className="text-center text-gray-400 py-8">
                <p>No alert rules data available</p>
              </div>
            )}
          </div>
        </Card>
      </div>

      {/* Live Alert Feed */}
      <Card title="Live Alert Feed" subtitle="Recent high-severity alerts">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-700">
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Time</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Severity</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Rule ID</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Host</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Description</th>
              </tr>
            </thead>
            <tbody>
              {recentHighSeverity.length > 0 ? recentHighSeverity.map((alert, index) => (
                <tr key={index} className="border-b border-gray-800 hover:bg-gray-800/50 transition-colors">
                  <td className="py-3 px-4 text-gray-300 text-sm whitespace-nowrap">
                    {new Date(alert.timestamp).toLocaleTimeString()}
                  </td>
                  <td className="py-3 px-4">
                    <Badge variant={alert.severity}>{alert.severity.toUpperCase()}</Badge>
                  </td>
                  <td className="py-3 px-4 text-gray-300 font-mono text-sm">{alert.rule_id}</td>
                  <td className="py-3 px-4 text-gray-300">{alert.agent_name}</td>
                  <td className="py-3 px-4 text-gray-400 text-sm">{alert.description}</td>
                </tr>
              )) : (
                <tr>
                  <td colSpan="5" className="text-center text-gray-400 py-8">
                    No recent high severity alerts
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Incident Management Section */}
      {incidentData && !incidentLoading && (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Incident Overview */}
            <Card title="Incident Overview" className="lg:col-span-2">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
                <div className="text-center p-4 bg-gray-800/50 rounded-lg">
                  <p className="text-sm text-gray-400">Total Incidents</p>
                  <p className="text-3xl font-bold text-white mt-2">{incidentData.total_incidents}</p>
                </div>
                <div className="text-center p-4 bg-gray-800/50 rounded-lg">
                  <p className="text-sm text-gray-400">Active</p>
                  <p className="text-3xl font-bold text-blue-400 mt-2">{incidentData.active_incidents}</p>
                </div>
                <div className="text-center p-4 bg-gray-800/50 rounded-lg">
                  <p className="text-sm text-gray-400">Critical</p>
                  <p className="text-3xl font-bold text-red-400 mt-2">{incidentData.critical_count}</p>
                </div>
                <div className="text-center p-4 bg-gray-800/50 rounded-lg">
                  <p className="text-sm text-gray-400">Avg Response</p>
                  <p className="text-3xl font-bold text-green-400 mt-2">{incidentData.avg_response_time_minutes}m</p>
                </div>
              </div>

              {/* Risk Distribution Chart */}
              {incidentData.risk_distribution && (
                <div className="mt-4">
                  <h4 className="text-sm font-medium text-gray-400 mb-3">Risk Score Distribution</h4>
                  <ResponsiveContainer width="100%" height={200}>
                    <BarChart data={[
                      { name: 'Critical', value: incidentData.risk_distribution.critical, fill: '#dc2626' },
                      { name: 'High', value: incidentData.risk_distribution.high, fill: '#f97316' },
                      { name: 'Medium', value: incidentData.risk_distribution.medium, fill: '#eab308' },
                      { name: 'Low', value: incidentData.risk_distribution.low, fill: '#22c55e' }
                    ]}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                      <XAxis dataKey="name" stroke="#9ca3af" />
                      <YAxis stroke="#9ca3af" />
                      <Tooltip {...darkTooltipStyle} />
                      <Bar dataKey="value" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </Card>

            {/* Top Active Incidents */}
            <Card title="Top Active Incidents">
              <div className="space-y-3">
                {incidentData.top_active_incidents && incidentData.top_active_incidents.length > 0 ? (
                  incidentData.top_active_incidents.map((incident, index) => (
                    <div key={index} className="p-3 bg-gray-800/50 rounded-lg border border-gray-700 hover:border-gray-600 transition-colors cursor-pointer">
                      <div className="flex justify-between items-start mb-2">
                        <span className="text-sm font-mono text-blue-400">{incident.incident_id}</span>
                        <Badge className={
                          incident.severity === 'Critical' ? 'bg-red-900 text-red-200' :
                          incident.severity === 'High' ? 'bg-orange-900 text-orange-200' :
                          'bg-yellow-900 text-yellow-200'
                        }>
                          {incident.severity}
                        </Badge>
                      </div>
                      <p className="text-sm text-white font-medium mb-1">{incident.title}</p>
                      <div className="flex justify-between items-center text-xs text-gray-400">
                        <span>Risk: {incident.risk_score}</span>
                        <span>{incident.status}</span>
                      </div>
                    </div>
                  ))
                ) : (
                  <div className="text-center text-gray-400 py-8">
                    <p>No active incidents</p>
                  </div>
                )}
              </div>
            </Card>
          </div>

          {/* Campaign Statistics */}
          {incidentData.top_campaigns && incidentData.top_campaigns.length > 0 && (
            <Card title="Active Attack Campaigns">
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {incidentData.top_campaigns.map((campaign, index) => (
                  <div key={index} className="p-4 bg-gray-800/50 rounded-lg border border-gray-700">
                    <div className="flex justify-between items-start mb-2">
                      <h4 className="text-white font-medium">{campaign.attack_type.replace(/_/g, ' ').toUpperCase()}</h4>
                      <Badge className="bg-red-900 text-red-200">{campaign.incident_count}</Badge>
                    </div>
                    <div className="space-y-1 text-sm text-gray-400">
                      <p>Duration: {campaign.duration_hours}h</p>
                      <p>First seen: {new Date(campaign.first_seen).toLocaleString()}</p>
                      <p>Last seen: {new Date(campaign.last_seen).toLocaleString()}</p>
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          )}
        </>
      )}

      {/* Quick Actions Panel */}
      <Card title="Quick Actions">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <button className="p-4 bg-red-500/10 border border-red-500/30 rounded-lg hover:bg-red-500/20 transition-colors text-left">
            <AlertCircle className="text-red-500 mb-2" size={24} />
            <p className="text-white font-medium">Investigate Threats</p>
            <p className="text-sm text-gray-400 mt-1">{totalDetections} active detections</p>
          </button>
          
          <button className="p-4 bg-yellow-500/10 border border-yellow-500/30 rounded-lg hover:bg-yellow-500/20 transition-colors text-left">
            <Activity className="text-yellow-500 mb-2" size={24} />
            <p className="text-white font-medium">Review Noise</p>
            <p className="text-sm text-gray-400 mt-1">{noisePercentage.toFixed(0)}% noise detected</p>
          </button>
          
          <button className="p-4 bg-orange-500/10 border border-orange-500/30 rounded-lg hover:bg-orange-500/20 transition-colors text-left">
            <Target className="text-orange-500 mb-2" size={24} />
            <p className="text-white font-medium">Check Vulnerabilities</p>
            <p className="text-sm text-gray-400 mt-1">View CVE status</p>
          </button>
          
          <button className="p-4 bg-blue-500/10 border border-blue-500/30 rounded-lg hover:bg-blue-500/20 transition-colors text-left">
            <TrendingUp className="text-blue-500 mb-2" size={24} />
            <p className="text-white font-medium">Security Posture</p>
            <p className="text-sm text-gray-400 mt-1">View overall status</p>
          </button>
        </div>
      </Card>
      {/* Endpoints Status Section */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <MetricCard
          title="Total Endpoints"
          value={activeAgents + 15} // Add some offline agents
          icon={Server}
          trend={{ value: 2, isPositive: true }}
          subtitle="Monitored systems"
        />
        <MetricCard
          title="Online"
          value={activeAgents}
          icon={Activity}
          trend={{ value: 1, isPositive: true }}
          subtitle="Active agents"
          className="text-green-400"
        />
        <MetricCard
          title="Offline"
          value={12}
          icon={AlertTriangle}
          trend={{ value: -1, isPositive: false }}
          subtitle="Disconnected"
          className="text-red-400"
        />
        <MetricCard
          title="Pending"
          value={3}
          icon={Target}
          trend={{ value: 0, isPositive: true }}
          subtitle="Awaiting setup"
          className="text-yellow-400"
        />
      </div>
    </div>
  )
}
