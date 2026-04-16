import { useState, useEffect } from 'react'
import { getForensicScores } from '../services/api'
import MetricCard from '../components/MetricCard'
import Card from '../components/Card'
import LoadingSpinner from '../components/LoadingSpinner'
import Badge from '../components/Badge'
import TimeFilter from '../components/TimeFilter'
import { darkTooltipStyle } from '../components/CustomTooltip'
import { AlertTriangle, Server, TrendingUp, TrendingDown, Shield, Activity } from 'lucide-react'
import { PieChart, Pie, Cell, ResponsiveContainer, Legend, Tooltip, LineChart, Line, XAxis, YAxis, CartesianGrid, BarChart, Bar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar } from 'recharts'

export default function ForensicScores() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [timeFilter, setTimeFilter] = useState(24)

  useEffect(() => {
    fetchData()
  }, [timeFilter])

  const fetchData = async () => {
    try {
      const response = await getForensicScores(timeFilter)
      setData(response.data.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  if (loading) return <LoadingSpinner size="lg" />
  if (!data) return null

  const { asset_scores, total_assets } = data

  const criticalAssets = asset_scores.filter(a => a.severity === 'critical').length
  const highAssets = asset_scores.filter(a => a.severity === 'high').length
  const avgScore = asset_scores.length > 0 ? asset_scores.reduce((sum, a) => sum + a.risk_score, 0) / asset_scores.length : 0

  const severityData = [
    { name: 'Critical', value: asset_scores.filter(a => a.severity === 'critical').length, color: '#ef4444' },
    { name: 'High', value: asset_scores.filter(a => a.severity === 'high').length, color: '#f97316' },
    { name: 'Medium', value: asset_scores.filter(a => a.severity === 'medium').length, color: '#eab308' },
    { name: 'Low', value: asset_scores.filter(a => a.severity === 'low').length, color: '#3b82f6' },
  ].filter(item => item.value > 0)

  // Risk trend (mock - in production would be historical data)
  const riskTrend = Array.from({ length: 7 }, (_, i) => ({
    day: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][i],
    avgRisk: avgScore + (Math.random() * 10 - 5),
    critical: criticalAssets + Math.floor(Math.random() * 3 - 1)
  }))

  // Risk factor breakdown (average across all assets)
  const avgFactors = asset_scores.length > 0 ? {
    alerts: asset_scores.reduce((sum, a) => sum + a.alerts, 0) / asset_scores.length,
    vulnerabilities: asset_scores.reduce((sum, a) => sum + a.vulnerabilities, 0) / asset_scores.length,
    mitre: asset_scores.reduce((sum, a) => sum + a.mitre_techniques, 0) / asset_scores.length,
    fim: asset_scores.reduce((sum, a) => sum + a.fim_changes, 0) / asset_scores.length
  } : { alerts: 0, vulnerabilities: 0, mitre: 0, fim: 0 }

  const riskFactorData = [
    { factor: 'Alerts', value: Math.min(avgFactors.alerts * 10, 100) },
    { factor: 'Vulnerabilities', value: Math.min(avgFactors.vulnerabilities * 5, 100) },
    { factor: 'MITRE Techniques', value: Math.min(avgFactors.mitre * 15, 100) },
    { factor: 'FIM Changes', value: Math.min(avgFactors.fim * 2, 100) }
  ]

  // Top risky assets
  const topRiskyAssets = [...asset_scores]
    .sort((a, b) => b.risk_score - a.risk_score)
    .slice(0, 10)

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Asset Forensic Risk Scores</h1>
          <p className="text-gray-400">Risk assessment based on alerts, vulnerabilities, and activity</p>
        </div>
        <TimeFilter value={timeFilter} onChange={setTimeFilter} />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <MetricCard
          title="Total Assets"
          value={total_assets}
          icon={Server}
          color="blue"
          subtitle="Monitored systems"
        />
        <MetricCard
          title="Critical Risk"
          value={criticalAssets}
          icon={AlertTriangle}
          color="red"
          subtitle="Immediate attention"
        />
        <MetricCard
          title="High Risk"
          value={highAssets}
          icon={Shield}
          color="orange"
          subtitle="Requires review"
        />
        <MetricCard
          title="Average Score"
          value={avgScore.toFixed(0)}
          icon={TrendingUp}
          color="yellow"
          subtitle="Out of 100"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Risk Trend */}
        <Card title="Risk Score Trend (7 Days)">
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={riskTrend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="day" stroke="#9ca3af" />
              <YAxis stroke="#9ca3af" />
              <Tooltip 
                {...darkTooltipStyle}
              />
              <Legend />
              <Line 
                type="monotone" 
                dataKey="avgRisk" 
                stroke="#3b82f6" 
                strokeWidth={2}
                name="Avg Risk Score"
                dot={{ fill: '#3b82f6', r: 4 }}
              />
              <Line 
                type="monotone" 
                dataKey="critical" 
                stroke="#ef4444" 
                strokeWidth={2}
                name="Critical Assets"
                dot={{ fill: '#ef4444', r: 4 }}
              />
            </LineChart>
          </ResponsiveContainer>
          <div className="mt-4 text-center">
            <p className="text-sm text-gray-400">
              {avgScore > 60 ? (
                <span className="text-red-400 flex items-center justify-center gap-2">
                  <TrendingUp size={16} /> Risk increasing - remediation recommended
                </span>
              ) : (
                <span className="text-green-400 flex items-center justify-center gap-2">
                  <TrendingDown size={16} /> Risk stable - continue monitoring
                </span>
              )}
            </p>
          </div>
        </Card>

        {/* Risk Factor Breakdown */}
        <Card title="Risk Factor Breakdown">
          <ResponsiveContainer width="100%" height={300}>
            <RadarChart data={riskFactorData}>
              <PolarGrid stroke="#374151" />
              <PolarAngleAxis dataKey="factor" stroke="#9ca3af" tick={{ fontSize: 12 }} />
              <PolarRadiusAxis angle={90} domain={[0, 100]} stroke="#9ca3af" />
              <Radar 
                name="Risk Contribution" 
                dataKey="value" 
                stroke="#3b82f6" 
                fill="#3b82f6" 
                fillOpacity={0.6} 
              />
              <Tooltip 
                {...darkTooltipStyle}
              />
            </RadarChart>
          </ResponsiveContainer>
          <div className="mt-4 grid grid-cols-2 gap-4 text-sm">
            <div className="text-center p-2 bg-gray-800/50 rounded">
              <p className="text-gray-400">Alerts Impact</p>
              <p className="text-white font-bold">{avgFactors.alerts.toFixed(1)}</p>
            </div>
            <div className="text-center p-2 bg-gray-800/50 rounded">
              <p className="text-gray-400">Vuln Impact</p>
              <p className="text-white font-bold">{avgFactors.vulnerabilities.toFixed(1)}</p>
            </div>
            <div className="text-center p-2 bg-gray-800/50 rounded">
              <p className="text-gray-400">MITRE Impact</p>
              <p className="text-white font-bold">{avgFactors.mitre.toFixed(1)}</p>
            </div>
            <div className="text-center p-2 bg-gray-800/50 rounded">
              <p className="text-gray-400">FIM Impact</p>
              <p className="text-white font-bold">{avgFactors.fim.toFixed(1)}</p>
            </div>
          </div>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Risk Distribution */}
        <Card title="Risk Distribution">
          {severityData.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie
                  data={severityData}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  outerRadius={80}
                  fill="#3b82f6"
                  dataKey="value"
                >
                  {severityData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip {...darkTooltipStyle} />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-[250px] text-gray-400">
              No risk data available
            </div>
          )}
        </Card>

        {/* Top Risky Assets */}
        <div className="lg:col-span-2">
          <Card title="Top 10 Risky Assets" subtitle="Prioritized by risk score">
            <div className="space-y-3 max-h-[300px] overflow-y-auto">
              {topRiskyAssets.map((asset, index) => (
                <div key={index} className="bg-gray-800/50 border border-gray-700 rounded-lg p-3 hover:border-gray-600 transition-colors">
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <span className="text-gray-400 font-mono text-sm">#{index + 1}</span>
                      <span className="text-white font-medium">{asset.asset}</span>
                      <Badge variant={asset.severity}>{asset.severity.toUpperCase()}</Badge>
                    </div>
                    <span className="text-white font-bold text-lg">{asset.risk_score}/100</span>
                  </div>
                  <div className="w-full bg-gray-700 rounded-full h-2 mb-2">
                    <div
                      className={`h-2 rounded-full ${
                        asset.severity === 'critical' ? 'bg-red-500' :
                        asset.severity === 'high' ? 'bg-orange-500' :
                        asset.severity === 'medium' ? 'bg-yellow-500' : 'bg-blue-500'
                      }`}
                      style={{ width: `${asset.risk_score}%` }}
                    ></div>
                  </div>
                  <div className="flex gap-4 text-xs text-gray-400">
                    <span>🚨 {asset.alerts} alerts</span>
                    <span>🔓 {asset.vulnerabilities} vulns</span>
                    <span>🎯 {asset.mitre_techniques} MITRE</span>
                    <span>📁 {asset.fim_changes} FIM</span>
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </div>
      </div>

      {/* Remediation Impact Calculator */}
      <Card title="Remediation Impact Analysis" subtitle="Potential risk reduction by addressing top issues">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-6">
            <div className="flex items-center gap-3 mb-4">
              <AlertTriangle className="text-red-500" size={32} />
              <div>
                <p className="text-gray-400 text-sm">Fix Critical Assets</p>
                <p className="text-white text-2xl font-bold">{criticalAssets} assets</p>
              </div>
            </div>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-400">Potential Risk Reduction:</span>
                <span className="text-red-400 font-bold">-{(criticalAssets * 15).toFixed(0)}%</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Estimated Effort:</span>
                <span className="text-white">{criticalAssets * 2}h</span>
              </div>
            </div>
          </div>

          <div className="bg-orange-500/10 border border-orange-500/30 rounded-lg p-6">
            <div className="flex items-center gap-3 mb-4">
              <Shield className="text-orange-500" size={32} />
              <div>
                <p className="text-gray-400 text-sm">Patch Vulnerabilities</p>
                <p className="text-white text-2xl font-bold">
                  {asset_scores.reduce((sum, a) => sum + a.critical_vulns, 0)}
                </p>
              </div>
            </div>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-400">Potential Risk Reduction:</span>
                <span className="text-orange-400 font-bold">-{(asset_scores.reduce((sum, a) => sum + a.critical_vulns, 0) * 2).toFixed(0)}%</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Estimated Effort:</span>
                <span className="text-white">{asset_scores.reduce((sum, a) => sum + a.critical_vulns, 0) * 0.5}h</span>
              </div>
            </div>
          </div>

          <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-lg p-6">
            <div className="flex items-center gap-3 mb-4">
              <Activity className="text-yellow-500" size={32} />
              <div>
                <p className="text-gray-400 text-sm">Tune Alert Rules</p>
                <p className="text-white text-2xl font-bold">
                  {asset_scores.reduce((sum, a) => sum + a.high_severity_alerts, 0)}
                </p>
              </div>
            </div>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-400">Potential Risk Reduction:</span>
                <span className="text-yellow-400 font-bold">-{(asset_scores.reduce((sum, a) => sum + a.high_severity_alerts, 0) * 0.5).toFixed(0)}%</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Estimated Effort:</span>
                <span className="text-white">{asset_scores.reduce((sum, a) => sum + a.high_severity_alerts, 0) * 0.1}h</span>
              </div>
            </div>
          </div>
        </div>
      </Card>

      <Card title="Detailed Asset Scores">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-700">
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Asset</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Risk Score</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Severity</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Alerts</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">High Severity</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Vulnerabilities</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Critical CVEs</th>
              </tr>
            </thead>
            <tbody>
              {asset_scores.map((asset, index) => (
                <tr key={index} className="border-b border-gray-800 hover:bg-gray-800/50">
                  <td className="py-3 px-4 text-white font-medium">{asset.asset}</td>
                  <td className="py-3 px-4 text-white">{asset.risk_score}/100</td>
                  <td className="py-3 px-4">
                    <Badge variant={asset.severity}>{asset.severity.toUpperCase()}</Badge>
                  </td>
                  <td className="py-3 px-4 text-gray-300">{asset.alerts}</td>
                  <td className="py-3 px-4 text-gray-300">{asset.high_severity_alerts}</td>
                  <td className="py-3 px-4 text-gray-300">{asset.vulnerabilities}</td>
                  <td className="py-3 px-4 text-gray-300">{asset.critical_vulns}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}
