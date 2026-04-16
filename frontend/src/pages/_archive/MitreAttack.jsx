import { useState, useEffect } from 'react'
import { getMitreAnalysis } from '../services/api'
import MetricCard from '../components/MetricCard'
import Card from '../components/Card'
import LoadingSpinner from '../components/LoadingSpinner'
import Badge from '../components/Badge'
import TimeFilter from '../components/TimeFilter'
import { darkTooltipStyle } from '../components/CustomTooltip'
import { Shield, Target, Activity, TrendingUp, AlertTriangle } from 'lucide-react'
import { RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, ResponsiveContainer, Tooltip, BarChart, Bar, XAxis, YAxis, CartesianGrid, Legend, LineChart, Line } from 'recharts'

export default function MitreAttack() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [timeFilter, setTimeFilter] = useState(24) // 24h default

  useEffect(() => {
    fetchData()
  }, [timeFilter])

  const fetchData = async () => {
    try {
      setLoading(true)
      const response = await getMitreAnalysis(timeFilter)
      setData(response.data.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  if (loading) return <LoadingSpinner size="lg" />
  if (!data) return null

  const coverageMatrix = data.coverage_matrix || {}
  const topTechniques = data.top_techniques || []
  const tacticSummary = data.tactic_summary || []
  
  // Convert tactic_summary array to breakdown object for charts
  const tacticBreakdown = {}
  tacticSummary.forEach(item => {
    tacticBreakdown[item.tactic_name] = item.count
  })

  // Coverage trend (mock - in production would be historical)
  const coverageTrend = Array.from({ length: 7 }, (_, i) => ({
    day: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][i],
    coverage: (coverageMatrix.coverage_percentage || 0) + (Math.random() * 5 - 2.5),
    techniques: (coverageMatrix.total_techniques_detected || 0) + Math.floor(Math.random() * 3 - 1)
  }))

  // Tactic radar data
  const tacticRadarData = Object.entries(tacticBreakdown).map(([tactic, count]) => ({
    tactic: tactic.length > 15 ? tactic.substring(0, 15) + '...' : tactic,
    count: count
  }))

  // Top tactics bar chart
  const topTacticsData = Object.entries(tacticBreakdown)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 8)
    .map(([tactic, count]) => ({
      tactic: tactic.length > 20 ? tactic.substring(0, 20) + '...' : tactic,
      count: count
    }))

  // Critical techniques (high occurrence)
  const criticalTechniques = topTechniques.filter(t => t.occurrences > 5).length

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">MITRE ATT&CK Coverage</h1>
          <p className="text-gray-400">Threat detection mapped to MITRE ATT&CK framework</p>
        </div>
        <TimeFilter value={timeFilter} onChange={setTimeFilter} />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <MetricCard
          title="Coverage"
          value={`${(coverageMatrix.coverage_percentage || 0).toFixed(1)}%`}
          icon={Shield}
          color="blue"
          subtitle="Of MITRE framework"
        />
        <MetricCard
          title="Techniques Detected"
          value={coverageMatrix.total_techniques_detected || 0}
          icon={Target}
          color="green"
          subtitle="Unique techniques"
        />
        <MetricCard
          title="Tactics Detected"
          value={coverageMatrix.total_tactics_detected || 0}
          icon={Activity}
          color="purple"
          subtitle="Attack stages"
        />
        <MetricCard
          title="Critical Techniques"
          value={criticalTechniques}
          icon={AlertTriangle}
          color="red"
          subtitle="High occurrence"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Coverage Trend */}
        <Card title="MITRE Coverage Trend (7 Days)">
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={coverageTrend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="day" stroke="#9ca3af" />
              <YAxis yAxisId="left" stroke="#9ca3af" />
              <YAxis yAxisId="right" orientation="right" stroke="#9ca3af" />
              <Tooltip {...darkTooltipStyle} />
              <Legend />
              <Line 
                yAxisId="left"
                type="monotone" 
                dataKey="coverage" 
                stroke="#3b82f6" 
                strokeWidth={2}
                name="Coverage %"
                dot={{ fill: '#3b82f6', r: 4 }}
              />
              <Line 
                yAxisId="right"
                type="monotone" 
                dataKey="techniques" 
                stroke="#22c55e" 
                strokeWidth={2}
                name="Techniques"
                dot={{ fill: '#10b981', r: 4 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </Card>

        {/* Tactic Coverage Radar */}
        <Card title="Tactic Coverage Distribution">
          {tacticRadarData.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <RadarChart data={tacticRadarData}>
                <PolarGrid stroke="#374151" />
                <PolarAngleAxis 
                  dataKey="tactic" stroke="#9ca3af"
                  tick={{ fontSize: 11 }}
                />
                <PolarRadiusAxis stroke="#9ca3af" />
                <Radar 
                  name="Techniques" 
                  dataKey="count" 
                  stroke="#8b5cf6" 
                  fill="#8b5cf6" 
                  fillOpacity={0.6} 
                />
                <Tooltip {...darkTooltipStyle} />
              </RadarChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-[300px] text-gray-400">
              No tactic data available
            </div>
          )}
        </Card>
      </div>

      {/* Top Tactics Bar Chart */}
      <Card title="Top Attack Tactics" subtitle="Most frequently detected tactics">
        {topTacticsData.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={topTacticsData} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis type="number" stroke="#9ca3af" />
              <YAxis 
                dataKey="tactic" 
                type="category" stroke="#9ca3af"
                width={150}
                tick={{ fontSize: 12 }}
              />
              <Tooltip {...darkTooltipStyle} />
              <Bar dataKey="count" fill="#8b5cf6" />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <div className="flex items-center justify-center h-[300px] text-gray-400">
            No tactic data available
          </div>
        )}
      </Card>

      <Card title="Top Detected Techniques" subtitle="Most frequently observed attack techniques">
        <div className="space-y-3">
          {topTechniques.slice(0, 15).map((technique, index) => (
            <div key={index} className="bg-gray-800/50 border border-gray-700 rounded-lg p-4 hover:border-gray-600 transition-colors">
              <div className="flex items-start justify-between mb-2">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-gray-400 font-mono text-sm">#{index + 1}</span>
                    <h4 className="text-white font-semibold">
                      {technique.technique_id}
                    </h4>
                    <Badge variant={technique.occurrences > 10 ? 'critical' : technique.occurrences > 5 ? 'high' : 'medium'}>
                      {technique.occurrences} events
                    </Badge>
                  </div>
                  <p className="text-gray-300 text-sm mb-1">{technique.technique_name}</p>
                  <p className="text-xs text-gray-400">
                    <span className="text-purple-400">Tactic:</span> {technique.tactic}
                  </p>
                </div>
                <span className="text-primary font-bold text-2xl ml-4">{technique.occurrences}</span>
              </div>
              <div className="w-full bg-gray-700 rounded-full h-2 mt-3">
                <div
                  className={`h-2 rounded-full ${
                    technique.occurrences > 10 ? 'bg-red-500' :
                    technique.occurrences > 5 ? 'bg-orange-500' : 'bg-yellow-500'
                  }`}
                  style={{ width: `${topTechniques.length > 0 ? Math.min((technique.occurrences / topTechniques[0].occurrences) * 100, 100) : 0}%` }}
                ></div>
              </div>
            </div>
          ))}

          {topTechniques.length === 0 && (
            <div className="text-center text-gray-400 py-12">
              <Target size={48} className="mx-auto mb-4 opacity-50" />
              <p className="text-lg">No MITRE techniques detected</p>
              <p className="text-sm mt-2">No attack patterns identified in current timeframe</p>
            </div>
          )}
        </div>
      </Card>

      <Card title="Tactic Breakdown">
        {tacticSummary.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {tacticSummary.map((item, index) => (
              <div key={index} className="bg-gray-800/50 border border-gray-700 rounded-lg p-4">
                <p className="text-gray-400 text-sm mb-1">{item.tactic_name}</p>
                <p className="text-2xl font-bold text-white">{item.count}</p>
                <div className="flex items-center justify-between mt-2">
                  <p className="text-xs text-neutral-tertiary">techniques detected</p>
                  <span className="text-xs text-primary font-semibold">{item.percentage}%</span>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center text-gray-400 py-12">
            <Shield size={48} className="mx-auto mb-4 opacity-50" />
            <p className="text-lg">No tactic data available</p>
            <p className="text-sm mt-2">No MITRE tactics detected in current timeframe</p>
          </div>
        )}
      </Card>
    </div>
  )
}
