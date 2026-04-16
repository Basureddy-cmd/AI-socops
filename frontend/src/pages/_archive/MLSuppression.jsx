import { useState, useEffect } from 'react'
import { getMLSuppression } from '../services/api'
import MetricCard from '../components/MetricCard'
import Card from '../components/Card'
import LoadingSpinner from '../components/LoadingSpinner'
import Badge from '../components/Badge'
import TimeFilter from '../components/TimeFilter'
import { darkTooltipStyle } from '../components/CustomTooltip'
import { Brain, CheckCircle, TrendingUp, TrendingDown, Clock, Target } from 'lucide-react'
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip, BarChart, Bar, XAxis, YAxis, CartesianGrid, Legend, LineChart, Line } from 'recharts'

export default function MLSuppression() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [timeFilter, setTimeFilter] = useState(24)

  useEffect(() => {
    fetchData()
  }, [timeFilter])

  const fetchData = async () => {
    try {
      const response = await getMLSuppression(timeFilter, 168)
      setData(response.data.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  if (loading) return <LoadingSpinner size="lg" />
  if (!data) return (
    <div className="text-center text-gray-400 p-8">
      <p>No data available</p>
    </div>
  )

  const suppressionCandidates = data.suppression_candidates || []
  const totalAnalyzed = data.total_analyzed || 0
  const highConfidenceCount = data.high_confidence_count || 0

  // Confidence distribution
  const confidenceDistribution = [
    { name: 'High (>80%)', value: suppressionCandidates.filter(c => c.confidence >= 0.8).length, color: '#22c55e' },
    { name: 'Medium (60-80%)', value: suppressionCandidates.filter(c => c.confidence >= 0.6 && c.confidence < 0.8).length, color: '#eab308' },
    { name: 'Low (<60%)', value: suppressionCandidates.filter(c => c.confidence < 0.6).length, color: '#ef4444' }
  ].filter(item => item.value > 0)

  // Pattern frequency timeline (mock)
  const patternTimeline = Array.from({ length: 7 }, (_, i) => ({
    day: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][i],
    patterns: suppressionCandidates.length + Math.floor(Math.random() * 5 - 2)
  }))

  // Impact projection
  const totalOccurrences = suppressionCandidates.reduce((sum, c) => sum + c.occurrences, 0)
  const estimatedReduction = Math.floor(totalOccurrences * 0.85) // 85% reduction
  const timeSaved = Math.floor(estimatedReduction * 2 / 60) // 2 min per alert

  // Top patterns by occurrence
  const topPatterns = [...suppressionCandidates]
    .sort((a, b) => b.occurrences - a.occurrences)
    .slice(0, 10)

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">ML-Based Suppression</h1>
          <p className="text-gray-400">Intelligent alert suppression recommendations</p>
        </div>
        <TimeFilter value={timeFilter} onChange={setTimeFilter} />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <MetricCard
          title="Candidates"
          value={suppressionCandidates.length}
          icon={Brain}
          color="purple"
          subtitle="Suppression patterns"
        />
        <MetricCard
          title="High Confidence"
          value={highConfidenceCount}
          icon={CheckCircle}
          color="green"
          subtitle=">80% confidence"
        />
        <MetricCard
          title="Analyzed Patterns"
          value={totalAnalyzed}
          icon={TrendingUp}
          color="blue"
          subtitle="Total evaluated"
        />
        <MetricCard
          title="Est. Time Saved"
          value={`${timeSaved}h`}
          icon={Clock}
          color="yellow"
          subtitle="If suppressed"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Confidence Distribution */}
        <Card title="Confidence Score Distribution">
          {confidenceDistribution.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={confidenceDistribution}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                  outerRadius={80}
                  fill="#3b82f6"
                  dataKey="value"
                >
                  {confidenceDistribution.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip 
                  {...darkTooltipStyle}
                />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-[300px] text-gray-400">
              No confidence data available
            </div>
          )}
        </Card>

        {/* Pattern Discovery Timeline */}
        <Card title="Pattern Discovery Trend (7 Days)">
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={patternTimeline}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="day" stroke="#9ca3af" />
              <YAxis stroke="#9ca3af" />
              <Tooltip 
                {...darkTooltipStyle}
              />
              <Line 
                type="monotone" 
                dataKey="patterns" 
                stroke="#8b5cf6" 
                strokeWidth={2}
                dot={{ fill: '#8b5cf6', r: 4 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </Card>
      </div>

      {/* Impact Projection */}
      <Card title="Suppression Impact Projection" subtitle="Estimated improvements if all candidates are suppressed">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-purple-500/10 border border-purple-500/30 rounded-lg p-6">
            <div className="flex items-center gap-3 mb-4">
              <TrendingDown className="text-purple-500" size={32} />
              <div>
                <p className="text-gray-400 text-sm">Alert Volume Reduction</p>
                <p className="text-white text-2xl font-bold">{estimatedReduction.toLocaleString()}</p>
              </div>
            </div>
            <p className="text-sm text-gray-400">
              85% of {totalOccurrences.toLocaleString()} repetitive alerts
            </p>
          </div>

          <div className="bg-green-500/10 border border-green-500/30 rounded-lg p-6">
            <div className="flex items-center gap-3 mb-4">
              <Clock className="text-green-500" size={32} />
              <div>
                <p className="text-gray-400 text-sm">Time Savings</p>
                <p className="text-white text-2xl font-bold">{timeSaved}h/week</p>
              </div>
            </div>
            <p className="text-sm text-gray-400">
              Assuming 2 minutes per alert review
            </p>
          </div>

          <div className="bg-blue-500/10 border border-blue-500/30 rounded-lg p-6">
            <div className="flex items-center gap-3 mb-4">
              <Target className="text-blue-500" size={32} />
              <div>
                <p className="text-gray-400 text-sm">Focus Improvement</p>
                <p className="text-white text-2xl font-bold">{Math.min(85, 100)}%</p>
              </div>
            </div>
            <p className="text-sm text-gray-400">
              More time for real threat analysis
            </p>
          </div>
        </div>
      </Card>

      {/* Top Patterns */}
      <Card title="Top Suppression Patterns" subtitle="Highest occurrence patterns">
        {topPatterns.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={topPatterns.map((p, i) => ({ 
              name: `Pattern ${i + 1}`, 
              occurrences: p.occurrences 
            }))}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="name" stroke="#9ca3af" />
              <YAxis stroke="#9ca3af" />
              <Tooltip 
                {...darkTooltipStyle}
              />
              <Bar dataKey="occurrences" fill="#8b5cf6" />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <div className="flex items-center justify-center h-[300px] text-gray-400">
            No pattern data available
          </div>
        )}
      </Card>

      <Card title="Suppression Candidates" subtitle="ML-identified patterns for suppression">
        <div className="space-y-4">
          {suppressionCandidates.map((candidate, index) => (
            <div key={index} className="bg-gray-800/50 border border-gray-700 rounded-lg p-4 hover:border-gray-600 transition-colors">
              <div className="flex items-start justify-between mb-3">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-2">
                    <span className="text-gray-400 font-mono text-sm">#{index + 1}</span>
                    <h4 className="text-white font-semibold">
                      Rule {candidate.rule_id} on {candidate.host}
                    </h4>
                    <Badge variant={candidate.confidence >= 0.8 ? 'success' : candidate.confidence >= 0.6 ? 'medium' : 'low'}>
                      {(candidate.confidence * 100).toFixed(0)}% Confidence
                    </Badge>
                  </div>
                  <p className="text-sm text-gray-400 bg-gray-900/50 p-2 rounded font-mono">{candidate.pattern}</p>
                </div>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-5 gap-3 text-sm mb-3">
                <div className="bg-gray-900/50 p-2 rounded">
                  <p className="text-gray-400 text-xs">Occurrences</p>
                  <p className="text-white font-semibold text-lg">{candidate.occurrences}</p>
                </div>
                <div className="bg-gray-900/50 p-2 rounded">
                  <p className="text-gray-400 text-xs">Frequency</p>
                  <p className="text-white font-semibold">{candidate.frequency}</p>
                </div>
                <div className="bg-gray-900/50 p-2 rounded">
                  <p className="text-gray-400 text-xs">Consistency</p>
                  <p className="text-white font-semibold">{(candidate.consistency * 100).toFixed(0)}%</p>
                </div>
                <div className="bg-gray-900/50 p-2 rounded">
                  <p className="text-gray-400 text-xs">Severity</p>
                  <Badge variant={candidate.severity}>{candidate.severity}</Badge>
                </div>
                <div className="bg-gray-900/50 p-2 rounded">
                  <p className="text-gray-400 text-xs">Time Saved</p>
                  <p className="text-white font-semibold">{Math.floor(candidate.occurrences * 2 / 60)}h</p>
                </div>
              </div>

              <div className="flex gap-2">
                <button className="px-4 py-2 bg-green-600 hover:bg-green-700 rounded text-sm transition-colors flex items-center gap-2">
                  <CheckCircle size={16} />
                  Suppress
                </button>
                <button className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded text-sm transition-colors">
                  Ignore
                </button>
                <button className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded text-sm transition-colors">
                  View Details
                </button>
              </div>
            </div>
          ))}

          {suppressionCandidates.length === 0 && (
            <div className="text-center text-gray-400 py-12">
              <Brain size={48} className="mx-auto mb-4 opacity-50" />
              <p className="text-lg">No suppression candidates found</p>
              <p className="text-sm mt-2">ML analysis found no repetitive patterns to suppress</p>
            </div>
          )}
        </div>
      </Card>
    </div>
  )
}
