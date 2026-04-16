import { useState, useEffect } from 'react'
import { getSecurityPosture } from '../services/api'
import MetricCard from '../components/MetricCard'
import Card from '../components/Card'
import LoadingSpinner from '../components/LoadingSpinner'
import Badge from '../components/Badge'
import TimeFilter from '../components/TimeFilter'
import { darkTooltipStyle } from '../components/CustomTooltip'
import { ShieldCheck, AlertTriangle, Activity, CheckCircle, TrendingUp, TrendingDown, Target, Shield } from 'lucide-react'
import { RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts'

export default function SecurityPosture() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [timeFilter, setTimeFilter] = useState(24)

  useEffect(() => {
    fetchData()
  }, [timeFilter])

  const fetchData = async () => {
    try {
      const response = await getSecurityPosture(timeFilter)
      setData(response.data.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  if (loading) return <LoadingSpinner size="lg" />
  if (!data) return null

  const { security_score, summary } = data
  
  // Calculate risk level based on security score
  const getRiskLevel = (score) => {
    if (score >= 80) return 'Low'
    if (score >= 60) return 'Medium'
    if (score >= 40) return 'High'
    return 'Critical'
  }
  
  const risk_level = getRiskLevel(security_score)
  const overall_risk_score = security_score

  // Risk factor breakdown for radar chart
  const riskFactors = [
    { factor: 'Critical Alerts', score: Math.min((summary.critical_alerts || 0) * 20, 100) },
    { factor: 'High Alerts', score: Math.min((summary.high_alerts || 0) * 2, 100) },
    { factor: 'Total Alerts', score: Math.min((summary.total_alerts || 0) / 100, 100) },
    { factor: 'Agent Coverage', score: summary.active_agents > 0 ? (summary.active_agents / Math.max(summary.total_agents, 1)) * 100 : 0 },
    { factor: 'Security Score', score: security_score }
  ]

  // Risk trend (mock - in production would be historical)
  const riskTrend = Array.from({ length: 7 }, (_, i) => ({
    day: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][i],
    risk: overall_risk_score + (Math.random() * 10 - 5)
  }))

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Security Posture</h1>
          <p className="text-gray-400">Overall security health and risk assessment</p>
        </div>
        <TimeFilter value={timeFilter} onChange={setTimeFilter} />
      </div>

      {/* Risk Score Card */}
      <Card title="Overall Risk Assessment">
        <div className="flex items-center justify-between">
          <div>
            <div className="flex items-center gap-4 mb-4">
              <div className="text-6xl font-bold text-white">{overall_risk_score}</div>
              <div>
                <Badge variant={risk_level.toLowerCase() === 'critical' ? 'critical' : risk_level.toLowerCase() === 'high' ? 'high' : risk_level.toLowerCase() === 'medium' ? 'medium' : 'low'}>
                  {risk_level}
                </Badge>
                <p className="text-sm text-gray-400 mt-1">Risk Level</p>
              </div>
            </div>
            <p className="text-gray-400">
              {risk_level === 'Critical' && 'Immediate action required. Multiple critical security issues detected.'}
              {risk_level === 'High' && 'Significant security concerns. Prompt attention needed.'}
              {risk_level === 'Medium' && 'Moderate security posture. Some improvements recommended.'}
              {risk_level === 'Low' && 'Good security posture. Continue monitoring.'}
            </p>
          </div>
          <ShieldCheck size={80} className={`${
            risk_level === 'Critical' ? 'text-red-500' :
            risk_level === 'High' ? 'text-orange-500' :
            risk_level === 'Medium' ? 'text-yellow-500' :
            'text-green-500'
          } opacity-20`} />
        </div>
      </Card>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <MetricCard
          title="Total Alerts"
          value={summary.total_alerts || 0}
          icon={AlertTriangle}
          color="red"
          subtitle="All security alerts"
        />
        <MetricCard
          title="Critical Alerts"
          value={summary.critical_alerts || 0}
          icon={Target}
          color="red"
          subtitle="High priority threats"
        />
        <MetricCard
          title="Active Agents"
          value={summary.active_agents || 0}
          icon={Shield}
          color="blue"
          subtitle="Monitored endpoints"
        />
        <MetricCard
          title="Security Score"
          value={`${security_score}`}
          icon={CheckCircle}
          color="green"
          subtitle="Overall posture"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Risk Factors Radar */}
        <Card title="Risk Factor Analysis">
          <ResponsiveContainer width="100%" height={300}>
            <RadarChart data={riskFactors}>
              <PolarGrid stroke="#374151" />
              <PolarAngleAxis dataKey="factor" stroke="#9ca3af" />
              <PolarRadiusAxis angle={90} domain={[0, 100]} stroke="#9ca3af" />
              <Radar 
                name="Risk Score" 
                dataKey="score" 
                stroke="#ef4444" 
                fill="#ef4444" 
                fillOpacity={0.6} 
              />
              <Tooltip {...darkTooltipStyle} />
            </RadarChart>
          </ResponsiveContainer>
        </Card>

        {/* Risk Trend */}
        <Card title="Risk Score Trend (7 Days)">
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={riskTrend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="day" stroke="#9ca3af" />
              <YAxis stroke="#9ca3af" />
              <Tooltip {...darkTooltipStyle} />
              <Line 
                type="monotone" 
                dataKey="risk" 
                stroke="#ef4444" 
                strokeWidth={2}
                dot={{ fill: '#ef4444', r: 4 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </Card>
      </div>

      {/* Alert Summary */}
      <Card title="Alert Summary">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 bg-gray-800/50 rounded-lg border border-gray-700">
            <div className="flex items-center justify-between mb-2">
              <h4 className="text-white font-semibold">Total Alerts</h4>
              <Badge variant="medium">All Levels</Badge>
            </div>
            <div className="text-2xl font-bold text-white">{summary.total_alerts || 0}</div>
            <p className="text-sm text-gray-400 mt-1">All security events</p>
          </div>
          <div className="p-4 bg-gray-800/50 rounded-lg border border-gray-700">
            <div className="flex items-center justify-between mb-2">
              <h4 className="text-white font-semibold">Critical Alerts</h4>
              <Badge variant="critical">Critical</Badge>
            </div>
            <div className="text-2xl font-bold text-red-500">{summary.critical_alerts || 0}</div>
            <p className="text-sm text-gray-400 mt-1">Immediate attention required</p>
          </div>
          <div className="p-4 bg-gray-800/50 rounded-lg border border-gray-700">
            <div className="flex items-center justify-between mb-2">
              <h4 className="text-white font-semibold">High Alerts</h4>
              <Badge variant="high">High</Badge>
            </div>
            <div className="text-2xl font-bold text-orange-500">{summary.high_alerts || 0}</div>
            <p className="text-sm text-gray-400 mt-1">Priority attention needed</p>
          </div>
        </div>
      </Card>
    </div>
  )
}
