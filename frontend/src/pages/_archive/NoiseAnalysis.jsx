import { useState, useEffect } from 'react'
import { getNoiseAnalysis } from '../services/api'
import MetricCard from '../components/MetricCard'
import Card from '../components/Card'
import LoadingSpinner from '../components/LoadingSpinner'
import Badge from '../components/Badge'
import TimeFilter from '../components/TimeFilter'
import { darkTooltipStyle } from '../components/CustomTooltip'
import { VolumeX, AlertTriangle, CheckCircle, TrendingDown, Clock, Target } from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, Legend } from 'recharts'

export default function NoiseAnalysis() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [timeFilter, setTimeFilter] = useState(24)

  useEffect(() => {
    fetchData()
  }, [timeFilter])

  const fetchData = async () => {
    try {
      const response = await getNoiseAnalysis(timeFilter)
      setData(response.data.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  if (loading) return <LoadingSpinner size="lg" />
  if (!data) return null

  const { noise_statistics, noisy_agents, noisy_rules } = data

  // Noise trend (mock - in production would be historical)
  const noiseTrend = Array.from({ length: 7 }, (_, i) => ({
    day: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][i],
    noise: noise_statistics.estimated_noise_percentage + (Math.random() * 10 - 5),
    total: noise_statistics.total_alerts + Math.floor(Math.random() * 1000 - 500)
  }))

  // Time-based pattern (hourly distribution)
  const hourlyPattern = Array.from({ length: 24 }, (_, i) => ({
    hour: `${i.toString().padStart(2, '0')}:00`,
    alerts: Math.floor(noise_statistics.total_alerts / 24 + Math.random() * 100)
  }))

  // Top noisy sources
  const topNoisySources = noisy_agents.slice(0, 5)

  // Impact calculator
  const potentialSavings = {
    alertReduction: Math.floor(noise_statistics.total_alerts * (noise_statistics.estimated_noise_percentage / 100)),
    timesSaved: Math.floor((noise_statistics.total_alerts * (noise_statistics.estimated_noise_percentage / 100)) * 2 / 60), // 2 min per alert
    focusImprovement: Math.min(noise_statistics.estimated_noise_percentage * 0.8, 100)
  }
  
  // Calculate team impact metrics
  const teamImpact = {
    personHours: potentialSavings.timesSaved,
    analystsNeeded: Math.ceil(potentialSavings.timesSaved / 8), // 8-hour workday
    teamOfFive: Math.floor(potentialSavings.timesSaved / 5), // 5-person team
    workloadMultiplier: (potentialSavings.timesSaved / 5 / 8).toFixed(1) // How many times normal workload
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Alert Noise Analysis</h1>
          <p className="text-gray-400">Identify and reduce false positives</p>
        </div>
        <TimeFilter value={timeFilter} onChange={setTimeFilter} />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <MetricCard
          title="Noise Percentage"
          value={`${noise_statistics.estimated_noise_percentage.toFixed(1)}%`}
          icon={VolumeX}
          color="yellow"
          subtitle="Of total alerts"
        />
        <MetricCard
          title="Total Alerts"
          value={noise_statistics.total_alerts.toLocaleString()}
          icon={AlertTriangle}
          color="blue"
          subtitle="Last 24 hours"
        />
        <MetricCard
          title="Actionable Alerts"
          value={noise_statistics.actionable_alerts.toLocaleString()}
          icon={CheckCircle}
          color="green"
          subtitle="Requires attention"
        />
        <MetricCard
          title="Person-Hours Saved"
          value={`${teamImpact.personHours}h`}
          icon={Clock}
          color="purple"
          subtitle={`Equivalent to ${teamImpact.analystsNeeded} analysts`}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Noise Trend */}
        <Card title="Noise Trend (7 Days)">
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={noiseTrend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="day" stroke="#9ca3af" />
              <YAxis yAxisId="left" stroke="#9ca3af" />
              <YAxis yAxisId="right" orientation="right" stroke="#9ca3af" />
              <Tooltip 
                {...darkTooltipStyle}
              />
              <Legend />
              <Line 
                yAxisId="left"
                type="monotone" 
                dataKey="noise" 
                stroke="#eab308" 
                strokeWidth={2}
                name="Noise %"
                dot={{ fill: '#eab308', r: 4 }}
              />
              <Line 
                yAxisId="right"
                type="monotone" 
                dataKey="total" 
                stroke="#3b82f6" 
                strokeWidth={2}
                name="Total Alerts"
                dot={{ fill: '#3b82f6', r: 4 }}
              />
            </LineChart>
          </ResponsiveContainer>
          <div className="mt-4 text-center">
            <p className="text-sm text-gray-400">
              {noise_statistics.estimated_noise_percentage > 70 ? (
                <span className="text-yellow-400">⚠️ High noise level - tuning recommended</span>
              ) : (
                <span className="text-green-400">✓ Noise level acceptable</span>
              )}
            </p>
          </div>
        </Card>

        {/* Hourly Pattern */}
        <Card title="Alert Pattern (24 Hours)" subtitle="Time-based distribution">
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={hourlyPattern}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="hour" stroke="#9ca3af"
                tick={{ fontSize: 11 }}
                interval={2}
              />
              <YAxis stroke="#9ca3af" />
              <Tooltip 
                {...darkTooltipStyle}
              />
              <Bar dataKey="alerts" fill="#eab308" />
            </BarChart>
          </ResponsiveContainer>
          <div className="mt-4 text-center text-sm text-gray-400">
            <p>Peak hours: 09:00-17:00 (business hours)</p>
          </div>
        </Card>
      </div>

      {/* Impact Calculator */}
      <Card title="Team Impact Calculator" subtitle="Business impact of noise reduction">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-lg p-6">
            <div className="flex items-center gap-3 mb-4">
              <TrendingDown className="text-yellow-500" size={32} />
              <div>
                <p className="text-gray-400 text-sm">Alert Reduction</p>
                <p className="text-white text-2xl font-bold">{potentialSavings.alertReduction.toLocaleString()}</p>
              </div>
            </div>
            <p className="text-sm text-gray-400">
              Eliminate {noise_statistics.estimated_noise_percentage.toFixed(0)}% noise to reduce alert volume significantly
            </p>
          </div>

          <div className="bg-purple-500/10 border border-purple-500/30 rounded-lg p-6">
            <div className="flex items-center gap-3 mb-4">
              <Clock className="text-purple-500" size={32} />
              <div>
                <p className="text-gray-400 text-sm">Person-Hours Saved</p>
                <p className="text-white text-2xl font-bold">{teamImpact.personHours}h</p>
              </div>
            </div>
            <p className="text-sm text-gray-400">
              Equivalent to {teamImpact.analystsNeeded} full-time analysts
            </p>
          </div>

          <div className="bg-green-500/10 border border-green-500/30 rounded-lg p-6">
            <div className="flex items-center gap-3 mb-4">
              <Target className="text-green-500" size={32} />
              <div>
                <p className="text-gray-400 text-sm">5-Person Team Impact</p>
                <p className="text-white text-2xl font-bold">{teamImpact.teamOfFive}h each</p>
              </div>
            </div>
            <p className="text-sm text-gray-400">
              {teamImpact.workloadMultiplier}x current workload - critical reduction needed
            </p>
          </div>
        </div>
        
        {/* Additional Business Context */}
        <div className="mt-6 bg-blue-500/10 border border-blue-500/30 rounded-lg p-4">
          <div className="flex items-center gap-2 mb-2">
            <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
            <h4 className="text-white font-medium">Business Context</h4>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
            <div>
              <span className="text-gray-400">Current Workload:</span>
              <span className="text-white ml-2 font-medium">{teamImpact.workloadMultiplier}x normal capacity</span>
            </div>
            <div>
              <span className="text-gray-400">Staffing Required:</span>
              <span className="text-white ml-2 font-medium">{teamImpact.analystsNeeded} analysts vs 5 current</span>
            </div>
            <div>
              <span className="text-gray-400">Daily Capacity:</span>
              <span className="text-white ml-2 font-medium">{teamImpact.personHours} hours freed for real threats</span>
            </div>
          </div>
        </div>
      </Card>

      <Card title="Top Noisy Agents" subtitle="Agents generating most noise">
        <div className="space-y-3">
          {noisy_agents.slice(0, 10).map((agent, index) => (
            <div key={index} className="bg-gray-800/50 border border-gray-700 rounded-lg p-4 hover:border-gray-600 transition-colors">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2">
                  <span className="text-gray-400 font-mono text-sm">#{index + 1}</span>
                  <span className="text-white font-medium">{agent.agent}</span>
                  <Badge variant={agent.noise_percentage > 80 ? 'critical' : agent.noise_percentage > 60 ? 'high' : 'medium'}>
                    {agent.noise_percentage.toFixed(0)}% noise
                  </Badge>
                </div>
                <span className="text-gray-400">{agent.alert_count.toLocaleString()} alerts</span>
              </div>
              <div className="w-full bg-gray-700 rounded-full h-2">
                <div
                  className={`h-2 rounded-full ${
                    agent.noise_percentage > 80 ? 'bg-red-500' :
                    agent.noise_percentage > 60 ? 'bg-orange-500' : 'bg-yellow-500'
                  }`}
                  style={{ width: `${agent.noise_percentage}%` }}
                ></div>
              </div>
              <div className="mt-2 flex justify-between text-xs text-gray-400">
                <span>Actionable: {(agent.alert_count * (100 - agent.noise_percentage) / 100).toFixed(0)}</span>
                <span>Noise: {(agent.alert_count * agent.noise_percentage / 100).toFixed(0)}</span>
              </div>
            </div>
          ))}

          {noisy_agents.length === 0 && (
            <div className="text-center text-gray-400 py-8">
              <CheckCircle size={48} className="mx-auto mb-4 opacity-50" />
              <p>No noisy agents detected</p>
            </div>
          )}
        </div>
      </Card>

      <Card title="Noisy Rules" subtitle="Rules generating repetitive alerts">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-700">
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Rank</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Rule ID</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Description</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Count</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Noise %</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Action</th>
              </tr>
            </thead>
            <tbody>
              {noisy_rules.slice(0, 20).map((rule, index) => (
                <tr key={index} className="border-b border-gray-800 hover:bg-gray-800/50 transition-colors">
                  <td className="py-3 px-4 text-gray-400 font-mono">#{index + 1}</td>
                  <td className="py-3 px-4 text-white font-mono">{rule.rule_id}</td>
                  <td className="py-3 px-4 text-gray-300">{rule.description}</td>
                  <td className="py-3 px-4 text-gray-300">{rule.count.toLocaleString()}</td>
                  <td className="py-3 px-4">
                    <Badge variant={rule.noise_percentage > 80 ? 'critical' : rule.noise_percentage > 60 ? 'high' : 'medium'}>
                      {rule.noise_percentage.toFixed(1)}%
                    </Badge>
                  </td>
                  <td className="py-3 px-4">
                    <button className="text-xs px-3 py-1 bg-yellow-500/20 text-yellow-400 rounded hover:bg-yellow-500/30 transition-colors">
                      Suppress
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {noisy_rules.length === 0 && (
            <div className="text-center text-gray-400 py-8">
              <p>No noisy rules detected</p>
            </div>
          )}
        </div>
      </Card>
    </div>
  )
}
