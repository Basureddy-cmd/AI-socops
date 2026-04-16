import { useState, useEffect } from 'react'
import { getGapAnalysis } from '../services/api'
import MetricCard from '../components/MetricCard'
import Card from '../components/Card'
import LoadingSpinner from '../components/LoadingSpinner'
import Badge from '../components/Badge'
import TimeFilter from '../components/TimeFilter'
import { darkTooltipStyle } from '../components/CustomTooltip'
import { BarChart3, AlertCircle, CheckCircle, Target, TrendingUp, Shield } from 'lucide-react'
import { ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell, BarChart, Bar, Legend, LineChart, Line } from 'recharts'

export default function GapAnalysis() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [timeFilter, setTimeFilter] = useState(24)

  useEffect(() => {
    fetchData()
  }, [timeFilter])

  const fetchData = async () => {
    try {
      const response = await getGapAnalysis(timeFilter, 60)
      setData(response.data.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  if (loading) return <LoadingSpinner size="lg" />
  if (!data) return null

  const criticalGaps = data.critical_gaps || []
  const coverageByTactic = data.coverage_by_tactic || {}
  const totalGaps = data.total_gaps || 0

  // Priority matrix data (impact vs effort)
  const priorityMatrix = criticalGaps.map((gap, index) => ({
    name: gap.technique_id,
    impact: gap.priority === 'CRITICAL' ? 90 : gap.priority === 'HIGH' ? 70 : 50,
    effort: 30 + Math.random() * 40, // Mock effort score
    priority: gap.priority,
    ...gap
  }))

  // Coverage trend (mock)
  const coverageTrend = Array.from({ length: 7 }, (_, i) => ({
    day: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][i],
    coverage: Object.values(coverageByTactic).reduce((a, b) => Number(a) + Number(b), 0) / Object.keys(coverageByTactic).length + (Math.random() * 5 - 2.5)
  }))

  // Tactic coverage bar chart
  const tacticCoverageData = Object.entries(coverageByTactic)
    .sort((a, b) => Number(a[1]) - Number(b[1]))
    .slice(0, 10)
    .map(([tactic, coverage]) => ({
      tactic: tactic.length > 20 ? tactic.substring(0, 20) + '...' : tactic,
      coverage: Number(coverage)
    }))

  // Gap statistics
  const highPriorityGaps = criticalGaps.filter(g => g.priority === 'HIGH' || g.priority === 'CRITICAL').length
  const avgCoverage = Object.values(coverageByTactic).length > 0 
    ? Object.values(coverageByTactic).reduce((a, b) => Number(a) + Number(b), 0) / Object.keys(coverageByTactic).length 
    : 0

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Detection Gap Analysis</h1>
          <p className="text-gray-400">Identify missing detection capabilities</p>
        </div>
        <TimeFilter value={timeFilter} onChange={setTimeFilter} />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <MetricCard
          title="Total Gaps"
          value={totalGaps}
          icon={BarChart3}
          color="yellow"
          subtitle="Detection gaps"
        />
        <MetricCard
          title="High Priority"
          value={highPriorityGaps}
          icon={AlertCircle}
          color="red"
          subtitle="Immediate action"
        />
        <MetricCard
          title="Avg Coverage"
          value={`${avgCoverage.toFixed(1)}%`}
          icon={Shield}
          color="blue"
          subtitle="Across tactics"
        />
        <MetricCard
          title="Tactics Covered"
          value={Object.keys(coverageByTactic).length}
          icon={CheckCircle}
          color="green"
          subtitle="Out of 14"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Coverage Trend */}
        <Card title="Coverage Improvement Trend (7 Days)">
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={coverageTrend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="day" stroke="#9ca3af" />
              <YAxis domain={[0, 100]} stroke="#9ca3af" />
              <Tooltip 
                {...darkTooltipStyle}
              />
              <Line 
                type="monotone" 
                dataKey="coverage" 
                stroke="#3b82f6" 
                strokeWidth={2}
                dot={{ fill: '#3b82f6', r: 4 }}
              />
            </LineChart>
          </ResponsiveContainer>
          <div className="mt-4 text-center">
            <p className="text-sm text-gray-400">
              {avgCoverage < 50 ? (
                <span className="text-red-400">⚠️ Low coverage - expand detection rules</span>
              ) : (
                <span className="text-green-400">✓ Coverage improving steadily</span>
              )}
            </p>
          </div>
        </Card>

        {/* Priority Matrix */}
        <Card title="Gap Priority Matrix" subtitle="Impact vs Effort">
          {priorityMatrix.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <ScatterChart>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis type="number" 
                  dataKey="effort" 
                  name="Effort" 
                  stroke="#9ca3af"
                  label={{ value: 'Implementation Effort', position: 'bottom', fill: '#9ca3af' }}
                />
                <YAxis 
                  type="number" 
                  dataKey="impact" 
                  name="Impact" 
                  stroke="#9ca3af"
                  label={{ value: 'Security Impact', angle: -90, position: 'left', fill: '#9ca3af' }}
                />
                <Tooltip 
                  {...darkTooltipStyle}
                  cursor={{ strokeDasharray: '3 3' }}
                />
                <Scatter name="Gaps" data={priorityMatrix} fill="#3b82f6">
                  {priorityMatrix.map((entry, index) => (
                    <Cell 
                      key={`cell-${index}`} 
                      fill={
                        entry.priority === 'CRITICAL' ? '#ef4444' :
                        entry.priority === 'HIGH' ? '#f97316' : '#eab308'
                      } 
                    />
                  ))}
                </Scatter>
              </ScatterChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-[300px] text-gray-400">
              No gap data available
            </div>
          )}
          <div className="mt-4 flex justify-center gap-4 text-xs">
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 bg-red-500 rounded-full"></div>
              <span className="text-gray-400">Critical</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 bg-orange-500 rounded-full"></div>
              <span className="text-gray-400">High</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 bg-yellow-500 rounded-full"></div>
              <span className="text-gray-400">Medium</span>
            </div>
          </div>
        </Card>
      </div>

      <Card title="Coverage by Tactic" subtitle="Detection coverage across MITRE ATT&CK tactics">
        {tacticCoverageData.length > 0 ? (
          <ResponsiveContainer width="100%" height={400}>
            <BarChart data={tacticCoverageData} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis type="number" domain={[0, 100]} stroke="#9ca3af" />
              <YAxis 
                dataKey="tactic" 
                type="category" stroke="#9ca3af"
                width={150}
                tick={{ fontSize: 12 }}
              />
              <Tooltip 
                {...darkTooltipStyle}
              />
              <Bar dataKey="coverage" fill="#3b82f6">
                {tacticCoverageData.map((entry, index) => (
                  <Cell 
                    key={`cell-${index}`}
                    fill={
                      entry.coverage >= 75 ? '#22c55e' :
                      entry.coverage >= 50 ? '#eab308' :
                      entry.coverage >= 25 ? '#f97316' : '#ef4444'
                    }
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <div className="flex items-center justify-center h-[400px] text-gray-400">
            No tactic coverage data available
          </div>
        )}
      </Card>

      <Card title="Critical Detection Gaps" subtitle="High-priority gaps requiring immediate attention">
        <div className="space-y-4">
          {criticalGaps.map((gap, index) => (
            <div key={index} className="bg-gray-800/50 border border-gray-700 rounded-lg p-4 hover:border-gray-600 transition-colors">
              <div className="flex items-start justify-between mb-3">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-2">
                    <span className="text-gray-400 font-mono text-sm">#{index + 1}</span>
                    <h4 className="text-white font-semibold">
                      {gap.technique_id} - {gap.technique_name}
                    </h4>
                    <Badge variant={gap.priority.toLowerCase()}>{gap.priority}</Badge>
                  </div>
                  <p className="text-sm text-gray-400">
                    <span className="text-purple-400">Tactic:</span> {gap.tactic}
                  </p>
                </div>
              </div>

              <div className="bg-gray-900/50 border border-gray-700 rounded p-3 mb-3">
                <p className="text-xs text-gray-400 mb-1">Recommendation:</p>
                <p className="text-sm text-gray-300">{gap.recommendation}</p>
              </div>

              <div className="flex items-center justify-between">
                <div className="flex gap-2">
                  <button className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded text-sm transition-colors flex items-center gap-2">
                    <Target size={16} />
                    Add to Roadmap
                  </button>
                  <button className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded text-sm transition-colors">
                    View Details
                  </button>
                </div>
                <div className="text-sm text-gray-400">
                  Est. effort: {Math.ceil(Math.random() * 8 + 2)}h
                </div>
              </div>
            </div>
          ))}

          {criticalGaps.length === 0 && (
            <div className="text-center text-gray-400 py-12">
              <CheckCircle size={48} className="mx-auto mb-4 opacity-50" />
              <p className="text-lg">No critical gaps identified</p>
              <p className="text-sm mt-2">Your detection coverage is comprehensive</p>
            </div>
          )}
        </div>
      </Card>

      {/* Implementation Roadmap */}
      <Card title="Implementation Roadmap" subtitle="Suggested timeline for closing gaps">
        <div className="space-y-4">
          <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h4 className="text-white font-semibold text-lg">Phase 1: Critical Gaps</h4>
                <p className="text-sm text-gray-400 mt-1">Immediate implementation (Week 1-2)</p>
              </div>
              <Badge variant="critical">{criticalGaps.filter(g => g.priority === 'CRITICAL').length} gaps</Badge>
            </div>
            <p className="text-sm text-gray-300">
              Focus on high-impact, low-effort techniques that provide immediate security value
            </p>
          </div>

          <div className="bg-orange-500/10 border border-orange-500/30 rounded-lg p-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h4 className="text-white font-semibold text-lg">Phase 2: High Priority Gaps</h4>
                <p className="text-sm text-gray-400 mt-1">Short-term implementation (Week 3-4)</p>
              </div>
              <Badge variant="high">{criticalGaps.filter(g => g.priority === 'HIGH').length} gaps</Badge>
            </div>
            <p className="text-sm text-gray-300">
              Address remaining high-priority techniques to strengthen overall coverage
            </p>
          </div>

          <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-lg p-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h4 className="text-white font-semibold text-lg">Phase 3: Medium Priority Gaps</h4>
                <p className="text-sm text-gray-400 mt-1">Long-term implementation (Month 2-3)</p>
              </div>
              <Badge variant="medium">{criticalGaps.filter(g => g.priority === 'MEDIUM').length} gaps</Badge>
            </div>
            <p className="text-sm text-gray-300">
              Complete coverage with remaining techniques for comprehensive protection
            </p>
          </div>
        </div>
      </Card>
    </div>
  )
}
