import { useState, useEffect } from 'react'
import { getComplianceAnalysis } from '../services/api'
import MetricCard from '../components/MetricCard'
import Card from '../components/Card'
import LoadingSpinner from '../components/LoadingSpinner'
import Badge from '../components/Badge'
import TimeFilter from '../components/TimeFilter'
import { darkTooltipStyle } from '../components/CustomTooltip'
import { CheckCircle, AlertCircle, FileText, Shield } from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, Legend } from 'recharts'

export default function Compliance() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [timeFilter, setTimeFilter] = useState(24)

  useEffect(() => {
    fetchData()
  }, [timeFilter])

  const fetchData = async () => {
    try {
      const response = await getComplianceAnalysis(timeFilter)
      setData(response.data.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  if (loading) return <LoadingSpinner size="lg" />
  if (!data) return null

  const { overall_summary, pci_dss, nist_csf, iso_27001 } = data
  const frameworks = [
    { ...pci_dss, name: 'PCI DSS' },
    { ...nist_csf, name: 'NIST CSF' },
    { ...iso_27001, name: 'ISO 27001' }
  ]

  // Compliance trend (mock - in production would be historical)
  const complianceTrend = Array.from({ length: 7 }, (_, i) => ({
    day: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][i],
    overall: overall_summary.overall_coverage + (Math.random() * 5 - 2.5),
    pci: pci_dss.coverage_percentage + (Math.random() * 5 - 2.5),
    nist: nist_csf.coverage_percentage + (Math.random() * 5 - 2.5),
    iso: iso_27001.coverage_percentage + (Math.random() * 5 - 2.5)
  }))

  // Framework comparison
  const frameworkRadar = frameworks.map(fw => ({
    framework: fw.name,
    coverage: fw.coverage_percentage
  }))

  // Priority gaps
  const allMissingControls = frameworks.flatMap(fw => 
    (fw.missing_controls || []).map(control => ({
      framework: fw.name,
      ...control,
      priority: (control.control_id && (control.control_id.includes('1.') || control.control_id.includes('2.'))) ? 'high' : 'medium'
    }))
  )
  const priorityGaps = allMissingControls.filter(c => c.priority === 'high').length

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Compliance Framework Analysis</h1>
          <p className="text-gray-400">Track compliance with industry standards</p>
        </div>
        <TimeFilter value={timeFilter} onChange={setTimeFilter} />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <MetricCard
          title="Overall Coverage"
          value={`${overall_summary.overall_coverage.toFixed(1)}%`}
          icon={CheckCircle}
          color="green"
          subtitle="Across all frameworks"
        />
        <MetricCard
          title="Compliant Controls"
          value={`${overall_summary.total_compliant}/${overall_summary.total_controls}`}
          icon={FileText}
          color="blue"
          subtitle="Total implemented"
        />
        <MetricCard
          title="Missing Controls"
          value={overall_summary.total_missing}
          icon={AlertCircle}
          color="red"
          subtitle="Requires action"
        />
        <MetricCard
          title="Priority Gaps"
          value={priorityGaps}
          icon={Shield}
          color="orange"
          subtitle="High priority"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Compliance Trend */}
        <Card title="Compliance Trend (7 Days)">
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={complianceTrend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="day" stroke="#9ca3af" />
              <YAxis domain={[0, 100]} stroke="#9ca3af" />
              <Tooltip {...darkTooltipStyle} />
              <Legend />
              <Line 
                type="monotone" 
                dataKey="overall" 
                stroke="#22c55e" 
                strokeWidth={2}
                name="Overall"
                dot={{ fill: '#22c55e', r: 3 }}
              />
              <Line 
                type="monotone" 
                dataKey="pci" 
                stroke="#3b82f6" 
                strokeWidth={1.5}
                name="PCI DSS"
                dot={{ fill: '#3b82f6', r: 2 }}
              />
              <Line 
                type="monotone" 
                dataKey="nist" 
                stroke="#8b5cf6" 
                strokeWidth={1.5}
                name="NIST"
                dot={{ fill: '#8b5cf6', r: 2 }}
              />
              <Line 
                type="monotone" 
                dataKey="iso" 
                stroke="#f59e0b" 
                strokeWidth={1.5}
                name="ISO"
                dot={{ fill: '#f59e0b', r: 2 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </Card>

        {/* Framework Comparison */}
        <Card title="Framework Coverage">
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={frameworkRadar}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="framework" stroke="#9ca3af" />
              <YAxis domain={[0, 100]} stroke="#9ca3af" />
              <Tooltip {...darkTooltipStyle} />
              <Bar dataKey="coverage" fill="#22c55e" />
            </BarChart>
          </ResponsiveContainer>
        </Card>
      </div>

      {/* Framework Details */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {frameworks.map((framework, index) => (
          <Card key={index} title={framework.name}>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-gray-400">Coverage</span>
                <span className="text-2xl font-bold text-white">
                  {framework.coverage_percentage.toFixed(1)}%
                </span>
              </div>
              
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-gray-400">Compliant</span>
                  <span className="text-green-500 font-semibold">{framework.compliant_controls}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-gray-400">Missing</span>
                  <span className="text-red-500 font-semibold">{framework.missing_controls?.length || 0}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-gray-400">Total Controls</span>
                  <span className="text-white font-semibold">{framework.total_controls}</span>
                </div>
              </div>

              {framework.missing_controls && framework.missing_controls.length > 0 && (
                <div className="mt-4 pt-4 border-t border-gray-700">
                  <h4 className="text-sm font-semibold text-white mb-2">Top Missing Controls</h4>
                  <div className="space-y-2">
                    {framework.missing_controls.slice(0, 3).map((control, idx) => (
                      <div key={idx} className="text-xs">
                        <div className="flex items-center gap-2">
                          <Badge variant="critical">{control.control_id}</Badge>
                          <span className="text-gray-400 truncate">{control.description}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </Card>
        ))}
      </div>

      {/* All Missing Controls */}
      {allMissingControls.length > 0 && (
        <Card title="All Missing Controls">
          <div className="space-y-3">
            {allMissingControls.map((control, index) => (
              <div key={index} className="flex items-start justify-between p-3 bg-gray-800/50 rounded-lg border border-gray-700">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <Badge variant={control.priority === 'high' ? 'critical' : 'medium'}>
                      {control.framework}
                    </Badge>
                    <span className="text-white font-semibold">{control.control_id}</span>
                  </div>
                  <p className="text-sm text-gray-400">{control.description}</p>
                </div>
                <Badge variant={control.priority === 'high' ? 'high' : 'medium'}>
                  {control.priority}
                </Badge>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  )
}
