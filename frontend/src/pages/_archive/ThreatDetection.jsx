import { useState, useEffect } from 'react'
import { getThreatDetection } from '../services/api'
import MetricCard from '../components/MetricCard'
import Card from '../components/Card'
import LoadingSpinner from '../components/LoadingSpinner'
import Badge from '../components/Badge'
import TimeFilter from '../components/TimeFilter'
import { darkTooltipStyle } from '../components/CustomTooltip'
import { Target, AlertCircle, Activity, Clock, TrendingUp, Shield, Users } from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, Legend } from 'recharts'

export default function ThreatDetection() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [timeFilter, setTimeFilter] = useState(24)

  useEffect(() => {
    fetchData()
  }, [timeFilter])

  const fetchData = async () => {
    try {
      setLoading(true)
      const response = await getThreatDetection(timeFilter)
      setData(response.data.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  if (loading) return <LoadingSpinner size="lg" />
  if (error) return (
    <div className="text-center text-red-500 p-8">
      <p>Error loading threat detection: {error}</p>
      <button onClick={fetchData} className="mt-4 px-4 py-2 bg-primary rounded-lg">Retry</button>
    </div>
  )
  if (!data) return null

  const detections = data.detections || []
  const incidents = data.incidents || []
  const detectionCount = data.detection_count || 0
  const incidentCount = data.incident_count || 0

  // Calculate summary
  const summary = {
    total_detections: detectionCount,
    total_incidents: incidentCount,
    critical_detections: detections.filter(d => d.severity === 'critical').length,
    high_detections: detections.filter(d => d.severity === 'high').length,
    affected_hosts: new Set(detections.flatMap(d => d.affected_hosts || [])).size
  }

  // Threat timeline (last 24 hours)
  const threatTimeline = Array.from({ length: 24 }, (_, i) => {
    const hour = i
    const hourDetections = detections.filter(d => {
      const detectionHour = new Date(d.first_seen).getHours()
      return detectionHour === hour
    })
    return {
      hour: `${hour.toString().padStart(2, '0')}:00`,
      count: hourDetections.length,
      critical: hourDetections.filter(d => d.severity === 'critical').length
    }
  })

  // Severity distribution
  const severityDist = [
    { severity: 'Critical', count: detections.filter(d => d.severity === 'critical').length },
    { severity: 'High', count: detections.filter(d => d.severity === 'high').length },
    { severity: 'Medium', count: detections.filter(d => d.severity === 'medium').length },
    { severity: 'Low', count: detections.filter(d => d.severity === 'low').length }
  ].filter(item => item.count > 0)

  // Attack chains (group related detections by host)
  const attackChains = {}
  detections.forEach(det => {
    (det.affected_hosts || []).forEach(host => {
      if (!attackChains[host]) {
        attackChains[host] = []
      }
      attackChains[host].push(det)
    })
  })
  const topAttackChains = Object.entries(attackChains)
    .sort((a, b) => b[1].length - a[1].length)
    .slice(0, 5)
    .map(([host, dets]) => ({
      host,
      detections: dets,
      severity: dets.some(d => d.severity === 'critical') ? 'critical' : 
                dets.some(d => d.severity === 'high') ? 'high' : 'medium'
    }))

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Threat Detection Analysis</h1>
          <p className="text-gray-400">Real-time threat detection and incident correlation</p>
        </div>
        <TimeFilter value={timeFilter} onChange={setTimeFilter} />
      </div>

      {/* Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-6">
        <MetricCard
          title="Active Threats"
          value={summary.total_detections}
          icon={Target}
          color="red"
          subtitle="Total detections"
        />
        <MetricCard
          title="Critical"
          value={summary.critical_detections}
          icon={AlertCircle}
          color="red"
          subtitle="Immediate action"
        />
        <MetricCard
          title="High Severity"
          value={summary.high_detections}
          icon={Shield}
          color="orange"
          subtitle="Requires attention"
        />
        <MetricCard
          title="Incidents"
          value={summary.total_incidents}
          icon={Activity}
          color="yellow"
          subtitle="Correlated events"
        />
        <MetricCard
          title="Affected Hosts"
          value={summary.affected_hosts}
          icon={Users}
          color="blue"
          subtitle="Unique systems"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Threat Timeline */}
        <Card title="Threat Detection Timeline (24 Hours)">
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={threatTimeline}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="hour" stroke="#9ca3af"
                tick={{ fontSize: 12 }}
                interval={2}
              />
              <YAxis stroke="#9ca3af" />
              <Tooltip 
                {...darkTooltipStyle}
              />
              <Legend />
              <Line 
                type="monotone" 
                dataKey="count" 
                stroke="#3b82f6" 
                strokeWidth={2}
                name="Total Threats"
                dot={false}
              />
              <Line 
                type="monotone" 
                dataKey="critical" 
                stroke="#ef4444" 
                strokeWidth={2}
                name="Critical"
                dot={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </Card>

        {/* Severity Distribution */}
        <Card title="Threat Severity Distribution">
          {severityDist.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={severityDist}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis dataKey="severity" stroke="#9ca3af" />
                <YAxis stroke="#9ca3af" />
                <Tooltip 
                  {...darkTooltipStyle}
                />
                <Bar dataKey="count" fill="#3b82f6" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-[300px] text-gray-400">
              No severity data available
            </div>
          )}
        </Card>
      </div>

      {/* Attack Chains */}
      {topAttackChains.length > 0 && (
        <Card title="Potential Attack Chains" subtitle="Hosts with multiple related detections">
          <div className="space-y-4">
            {topAttackChains.map((chain, index) => (
              <div key={index} className="bg-gray-800/50 border border-gray-700 rounded-lg p-4">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-3">
                    <Shield className={`${
                      chain.severity === 'critical' ? 'text-red-500' :
                      chain.severity === 'high' ? 'text-orange-500' : 'text-yellow-500'
                    }`} size={24} />
                    <div>
                      <h4 className="text-white font-semibold">{chain.host}</h4>
                      <p className="text-sm text-gray-400">{chain.detections.length} related detections</p>
                    </div>
                  </div>
                  <Badge variant={chain.severity}>{chain.severity.toUpperCase()}</Badge>
                </div>
                
                <div className="space-y-2 mt-3 pl-9">
                  {chain.detections.map((det, idx) => (
                    <div key={idx} className="flex items-center gap-2 text-sm">
                      <Clock size={14} className="text-neutral-tertiary" />
                      <span className="text-gray-400">
                        {new Date(det.first_seen).toLocaleTimeString()}
                      </span>
                      <span className="text-gray-300">→</span>
                      <span className="text-white">{det.detection_type}</span>
                      <Badge variant={det.severity} className="text-xs">{det.severity}</Badge>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Active Threats */}
      <Card title="Active Threat Detections" subtitle="Real-time threat analysis">
        <div className="space-y-4">
          {detections.map((detection, index) => (
            <div key={index} className="bg-gray-800/50 border border-gray-700 rounded-lg p-4 hover:border-gray-600 transition-colors">
              <div className="flex items-start justify-between mb-3">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-2">
                    <h4 className="text-lg font-semibold text-white">{detection.detection_type}</h4>
                    <Badge variant={detection.severity}>{detection.severity.toUpperCase()}</Badge>
                  </div>
                  <p className="text-sm text-gray-400">{detection.description}</p>
                </div>
              </div>
              
              <div className="grid grid-cols-2 md:grid-cols-5 gap-4 text-sm mb-3">
                <div className="bg-gray-900/50 p-2 rounded">
                  <p className="text-gray-400 text-xs">Alert Count</p>
                  <p className="text-white font-semibold text-lg">{detection.alert_count}</p>
                </div>
                <div className="bg-gray-900/50 p-2 rounded">
                  <p className="text-gray-400 text-xs">Affected Hosts</p>
                  <p className="text-white font-semibold text-lg">{detection.affected_hosts.length}</p>
                </div>
                <div className="bg-gray-900/50 p-2 rounded">
                  <p className="text-gray-400 text-xs">Time Window</p>
                  <p className="text-white font-semibold">{detection.time_window}</p>
                </div>
                <div className="bg-gray-900/50 p-2 rounded">
                  <p className="text-gray-400 text-xs">First Seen</p>
                  <p className="text-white font-semibold">
                    {new Date(detection.first_seen).toLocaleTimeString()}
                  </p>
                </div>
                <div className="bg-gray-900/50 p-2 rounded">
                  <p className="text-gray-400 text-xs">Impact</p>
                  <p className={`font-semibold text-lg ${
                    detection.severity === 'critical' ? 'text-red-500' :
                    detection.severity === 'high' ? 'text-orange-500' : 'text-yellow-500'
                  }`}>
                    {detection.severity === 'critical' ? 'SEVERE' :
                     detection.severity === 'high' ? 'HIGH' : 'MODERATE'}
                  </p>
                </div>
              </div>

              {detection.affected_hosts.length > 0 && (
                <div className="pt-3 border-t border-gray-700">
                  <p className="text-xs text-gray-400 mb-2">Affected Hosts:</p>
                  <div className="flex flex-wrap gap-2">
                    {detection.affected_hosts.slice(0, 8).map((host, idx) => (
                      <span key={idx} className="px-3 py-1 bg-gray-700 rounded-full text-xs text-gray-300 hover:bg-gray-600 transition-colors">
                        {host}
                      </span>
                    ))}
                    {detection.affected_hosts.length > 8 && (
                      <span className="px-3 py-1 bg-gray-700 rounded-full text-xs text-gray-400">
                        +{detection.affected_hosts.length - 8} more
                      </span>
                    )}
                  </div>
                </div>
              )}
            </div>
          ))}

          {detections.length === 0 && (
            <div className="text-center text-gray-400 py-12">
              <Target size={48} className="mx-auto mb-4 opacity-50" />
              <p className="text-lg">No active threats detected</p>
              <p className="text-sm mt-2">Your environment is currently secure</p>
            </div>
          )}
        </div>
      </Card>

      {/* Correlated Incidents */}
      <Card title="Correlated Incidents">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-700">
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Incident Type</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Severity</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Alerts</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Hosts</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Time Window</th>
              </tr>
            </thead>
            <tbody>
              {incidents.map((incident, index) => (
                <tr key={index} className="border-b border-gray-800 hover:bg-gray-800/50">
                  <td className="py-3 px-4 text-white font-medium">{incident.incident_type}</td>
                  <td className="py-3 px-4">
                    <Badge variant={incident.severity}>{incident.severity.toUpperCase()}</Badge>
                  </td>
                  <td className="py-3 px-4 text-gray-300">{incident.alert_count}</td>
                  <td className="py-3 px-4 text-gray-300">{incident.affected_hosts.join(', ')}</td>
                  <td className="py-3 px-4 text-gray-400 text-sm">{incident.time_window}</td>
                </tr>
              ))}
            </tbody>
          </table>

          {incidents.length === 0 && (
            <div className="text-center text-gray-400 py-8">
              <p>No correlated incidents found</p>
            </div>
          )}
        </div>
      </Card>
    </div>
  )
}
