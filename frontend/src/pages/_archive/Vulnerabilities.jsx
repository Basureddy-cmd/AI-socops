import { useState, useEffect } from 'react'
import { getActiveVulnerabilities, getVulnerabilitySummary, getVulnerabilityStatistics, getTopCVEs } from '../services/api'
import MetricCard from '../components/MetricCard'
import Card from '../components/Card'
import LoadingSpinner from '../components/LoadingSpinner'
import Badge from '../components/Badge'
import { darkTooltipStyle } from '../components/CustomTooltip'
import { AlertTriangle, Server, TrendingUp, Shield, Clock, Zap, Download, ChevronLeft, ChevronRight, Info } from 'lucide-react'
import { LineChart, Line, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'

export default function Vulnerabilities() {
  const [activeVulns, setActiveVulns] = useState(null)
  const [summary, setSummary] = useState(null)
  const [statistics, setStatistics] = useState(null)
  const [topCVEs, setTopCVEs] = useState(null)
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState({ severity: 'all', host: '', cve: '', exploitability: 'all' })
  const [sortBy, setSortBy] = useState('priority')
  const [currentPage, setCurrentPage] = useState(1)
  const itemsPerPage = 20

  useEffect(() => {
    fetchData()
  }, [])

  const fetchData = async () => {
    try {
      setLoading(true)
      const [vulnsRes, summaryRes, statsRes, cvesRes] = await Promise.all([
        getActiveVulnerabilities(1000),
        getVulnerabilitySummary(),
        getVulnerabilityStatistics(30),
        getTopCVEs(10)
      ])
      
      setActiveVulns(vulnsRes.data.data)
      setSummary(summaryRes.data.data)
      setStatistics(statsRes.data.data)
      setTopCVEs(cvesRes.data.data)
    } catch (err) {
      console.error('Error fetching vulnerability data:', err)
    } finally {
      setLoading(false)
    }
  }

  const exportToCSV = () => {
    if (!vulnerabilities.length) return
    
    const headers = ['Host', 'CVE', 'Severity', 'CVSS', 'Package', 'Version', 'Age (days)', 'Exploitability', 'Priority']
    const rows = filteredVulns.map(v => [
      v.host, v.cve, v.severity, v.cvss_score, v.package_name, 
      v.package_version, v.age_days, v.exploitability, v.priority_score
    ])
    
    const csv = [headers, ...rows].map(row => row.join(',')).join('\n')
    const blob = new Blob([csv], { type: 'text/csv' })
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `vulnerabilities_${new Date().toISOString().split('T')[0]}.csv`
    a.click()
  }

  if (loading) return <LoadingSpinner size="lg" />
  
  // Better null checks
  if (!activeVulns || !summary || !statistics || !topCVEs) return (
    <div className="text-center text-gray-400 p-8">
      <AlertTriangle size={48} className="mx-auto mb-4 opacity-50" />
      <p className="text-lg">No vulnerability data available</p>
      <p className="text-sm mt-2">The vulnerability scanner may not have detected any issues yet</p>
      <button onClick={fetchData} className="mt-4 px-4 py-2 bg-primary rounded-lg hover:bg-blue-600 transition-colors">
        Retry
      </button>
    </div>
  )

  const severityCounts = activeVulns.severity_counts || { critical: 0, high: 0, medium: 0, low: 0 }
  const totalVulnerabilities = activeVulns.total_vulnerabilities || 0
  const affectedHosts = activeVulns.affected_hosts || 0
  const avgAge = activeVulns.average_age_days || 0
  const highExploitability = activeVulns.high_exploitability_count || 0
  const trends = activeVulns.trends || []
  const hostSummary = summary.host_summary || []
  const topCVEsList = topCVEs.top_cves || []
  const vulnerabilities = activeVulns.vulnerabilities || []
  
  // If no vulnerabilities found, show empty state
  if (totalVulnerabilities === 0) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Vulnerability Management</h1>
          <p className="text-gray-400">Active CVE tracking and remediation</p>
        </div>
        
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <MetricCard title="Critical" value="0" icon={AlertTriangle} color="red" />
          <MetricCard title="High" value="0" icon={Shield} color="orange" />
          <MetricCard title="Affected Hosts" value="0" icon={Server} color="blue" />
          <MetricCard title="Total Active" value="0" icon={TrendingUp} color="green" />
        </div>
        
        <Card title="No Vulnerabilities Detected">
          <div className="text-center text-gray-400 py-12">
            <Shield size={64} className="mx-auto mb-4 opacity-50 text-green-500" />
            <p className="text-lg text-white mb-2">All systems are secure</p>
            <p className="text-sm">No active vulnerabilities detected in your environment</p>
            <button onClick={fetchData} className="mt-6 px-6 py-2 bg-primary rounded-lg hover:bg-blue-600 transition-colors">
              Refresh Data
            </button>
          </div>
        </Card>
      </div>
    )
  }

  // Severity distribution for pie chart
  const severityData = [
    { name: 'Critical', value: severityCounts.critical, color: '#ef4444' },
    { name: 'High', value: severityCounts.high, color: '#f97316' },
    { name: 'Medium', value: severityCounts.medium, color: '#eab308' },
    { name: 'Low', value: severityCounts.low, color: '#3b82f6' },
  ].filter(item => item.value > 0)

  // Filter and sort vulnerabilities
  let filteredVulns = vulnerabilities.filter(vuln => {
    if (filter.severity !== 'all' && vuln.severity !== filter.severity) return false
    if (filter.host && !vuln.host.toLowerCase().includes(filter.host.toLowerCase())) return false
    if (filter.cve && !vuln.cve.toLowerCase().includes(filter.cve.toLowerCase())) return false
    if (filter.exploitability === 'high' && vuln.exploitability < 70) return false
    if (filter.exploitability === 'medium' && (vuln.exploitability < 40 || vuln.exploitability >= 70)) return false
    if (filter.exploitability === 'low' && vuln.exploitability >= 40) return false
    return true
  })

  // Sort vulnerabilities
  filteredVulns = [...filteredVulns].sort((a, b) => {
    if (sortBy === 'priority') return b.priority_score - a.priority_score
    if (sortBy === 'cvss') return b.cvss_score - a.cvss_score
    if (sortBy === 'age') return b.age_days - a.age_days
    if (sortBy === 'exploitability') return b.exploitability - a.exploitability
    return 0
  })

  // Pagination
  const totalPages = Math.ceil(filteredVulns.length / itemsPerPage)
  const startIndex = (currentPage - 1) * itemsPerPage
  const endIndex = startIndex + itemsPerPage
  const paginatedVulns = filteredVulns.slice(startIndex, endIndex)

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Vulnerability Management</h1>
          <p className="text-gray-400">Active vulnerabilities and remediation tracking</p>
        </div>
        <button
          onClick={exportToCSV}
          className="flex items-center gap-2 px-4 py-2 bg-primary hover:bg-blue-600 rounded-lg transition-colors"
        >
          <Download size={18} />
          <span>Export CSV</span>
        </button>
      </div>

      {/* Enhanced Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-6 gap-4">
        <MetricCard
          title="Critical"
          value={severityCounts.critical}
          icon={AlertTriangle}
          color="red"
        />
        <MetricCard
          title="High"
          value={severityCounts.high}
          icon={AlertTriangle}
          color="yellow"
        />
        <MetricCard
          title="Affected Hosts"
          value={affectedHosts}
          icon={Server}
          color="blue"
        />
        <MetricCard
          title="Total Active"
          value={totalVulnerabilities}
          icon={Shield}
          color="purple"
        />
        <MetricCard
          title="Avg Age (days)"
          value={Math.round(avgAge)}
          icon={Clock}
          color="yellow"
        />
        <MetricCard
          title="High Exploit Risk"
          value={highExploitability}
          icon={Zap}
          color="red"
        />
      </div>

      {/* Remediation Statistics with Explanations */}
      <Card title="Remediation Statistics (Last 30 Days)">
        <div className="mb-4 p-3 bg-blue-500/10 border border-blue-500/30 rounded-lg flex items-start gap-2">
          <Info size={18} className="text-blue-400 mt-0.5 flex-shrink-0" />
          <div className="text-sm text-gray-300">
            <p className="font-semibold text-blue-400 mb-1">How Remediation Works:</p>
            <p>Tracks vulnerabilities patched in the last 30 days. Closure Rate = Resolved / (Active + Resolved). Higher closure rate indicates better patch management.</p>
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
          <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-4 text-center">
            <p className="text-gray-400 text-sm mb-1">Resolved</p>
            <p className="text-3xl font-bold text-green-500">{statistics.resolved_this_period}</p>
            <p className="text-xs text-neutral-tertiary mt-1">Patched vulnerabilities</p>
          </div>
          <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-4 text-center">
            <p className="text-gray-400 text-sm mb-1">Closure Rate</p>
            <p className="text-3xl font-bold text-white">{statistics.closure_rate.toFixed(1)}%</p>
            <p className="text-xs text-neutral-tertiary mt-1">
              {statistics.closure_rate >= 70 ? '✓ Excellent' : statistics.closure_rate >= 50 ? '⚠ Good' : '✗ Needs improvement'}
            </p>
          </div>
          <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-4 text-center">
            <p className="text-gray-400 text-sm mb-1">Critical Resolved</p>
            <p className="text-3xl font-bold text-white">{statistics.resolved_by_severity.critical}</p>
            <p className="text-xs text-neutral-tertiary mt-1">Highest priority</p>
          </div>
          <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-4 text-center">
            <p className="text-gray-400 text-sm mb-1">High Resolved</p>
            <p className="text-3xl font-bold text-white">{statistics.resolved_by_severity.high}</p>
            <p className="text-xs text-neutral-tertiary mt-1">High priority</p>
          </div>
          <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-4 text-center">
            <p className="text-gray-400 text-sm mb-1">Medium Resolved</p>
            <p className="text-3xl font-bold text-white">{statistics.resolved_by_severity.medium}</p>
            <p className="text-xs text-neutral-tertiary mt-1">Medium priority</p>
          </div>
        </div>
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Vulnerability Trends */}
        <Card title="Vulnerability Trends (30 Days)">
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={trends}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="date" stroke="#9ca3af" tick={{ fontSize: 12 }} />
              <YAxis stroke="#9ca3af" />
              <Tooltip 
                {...darkTooltipStyle}
              />
              <Legend />
              <Line type="monotone" dataKey="new" stroke="#ef4444" strokeWidth={2} name="New Vulnerabilities" />
              <Line type="monotone" dataKey="resolved" stroke="#10b981" strokeWidth={2} name="Resolved" />
            </LineChart>
          </ResponsiveContainer>
        </Card>

        {/* Severity Distribution */}
        <Card title="Severity Distribution">
          <ResponsiveContainer width="100%" height={250}>
            <PieChart>
              <Pie
                data={severityData}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                outerRadius={80}
                fill="#8884d8"
                dataKey="value"
              >
                {severityData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip {...darkTooltipStyle} />
            </PieChart>
          </ResponsiveContainer>
        </Card>
      </div>

      {/* Host Vulnerability Summary */}
      <Card title="Host Vulnerability Summary">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-700">
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Host</th>
                <th className="text-center py-3 px-4 text-gray-400 font-medium">Critical</th>
                <th className="text-center py-3 px-4 text-gray-400 font-medium">High</th>
                <th className="text-center py-3 px-4 text-gray-400 font-medium">Medium</th>
                <th className="text-center py-3 px-4 text-gray-400 font-medium">Low</th>
                <th className="text-center py-3 px-4 text-gray-400 font-medium">Total</th>
              </tr>
            </thead>
            <tbody>
              {hostSummary.map((host, index) => (
                <tr key={index} className="border-b border-gray-800 hover:bg-gray-800/50">
                  <td className="py-3 px-4 text-white font-medium">{host.host}</td>
                  <td className="py-3 px-4 text-center">
                    {host.critical > 0 ? (
                      <span className="px-2 py-1 bg-red-500/20 text-red-400 rounded font-bold">
                        {host.critical}
                      </span>
                    ) : (
                      <span className="text-gray-500">0</span>
                    )}
                  </td>
                  <td className="py-3 px-4 text-center">
                    {host.high > 0 ? (
                      <span className="px-2 py-1 bg-orange-500/20 text-orange-400 rounded font-bold">
                        {host.high}
                      </span>
                    ) : (
                      <span className="text-gray-500">0</span>
                    )}
                  </td>
                  <td className="py-3 px-4 text-center">
                    {host.medium > 0 ? (
                      <span className="px-2 py-1 bg-yellow-500/20 text-yellow-400 rounded">
                        {host.medium}
                      </span>
                    ) : (
                      <span className="text-gray-500">0</span>
                    )}
                  </td>
                  <td className="py-3 px-4 text-center text-gray-400">{host.low}</td>
                  <td className="py-3 px-4 text-center text-white font-bold">{host.total}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Top CVEs */}
      <Card title="Most Common CVEs">
        <div className="space-y-3">
          {topCVEsList.map((cve, index) => (
            <div key={index} className="bg-gray-800/50 border border-gray-700 rounded-lg p-4">
              <div className="flex items-start justify-between mb-2">
                <div>
                  <h4 className="text-white font-semibold">{cve.cve}</h4>
                  <p className="text-sm text-gray-400 mt-1">
                    CVSS: {cve.cvss_score} | Affects {cve.host_count} host(s)
                  </p>
                </div>
                <Badge variant={cve.severity}>{cve.severity.toUpperCase()}</Badge>
              </div>
              <div className="flex flex-wrap gap-2 mt-2">
                {cve.affected_hosts.slice(0, 5).map((host, idx) => (
                  <span key={idx} className="px-2 py-1 bg-gray-700 rounded text-xs text-gray-300">
                    {host}
                  </span>
                ))}
                {cve.affected_hosts.length > 5 && (
                  <span className="px-2 py-1 bg-gray-700 rounded text-xs text-gray-400">
                    +{cve.affected_hosts.length - 5} more
                  </span>
                )}
              </div>
            </div>
          ))}
        </div>
      </Card>

      {/* All Vulnerabilities Table */}
      <Card title={`All Active Vulnerabilities (${filteredVulns.length})`}>
        {/* Filters */}
        <div className="grid grid-cols-1 md:grid-cols-5 gap-4 mb-4">
          <select
            value={filter.severity}
            onChange={(e) => setFilter({ ...filter, severity: e.target.value })}
            className="bg-gray-800 border border-gray-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-primary"
          >
            <option value="all">All Severities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
          <select
            value={filter.exploitability}
            onChange={(e) => setFilter({ ...filter, exploitability: e.target.value })}
            className="bg-gray-800 border border-gray-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-primary"
          >
            <option value="all">All Exploitability</option>
            <option value="high">High (70%+)</option>
            <option value="medium">Medium (40-70%)</option>
            <option value="low">Low (&lt;40%)</option>
          </select>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            className="bg-gray-800 border border-gray-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-primary"
          >
            <option value="priority">Sort by Priority</option>
            <option value="cvss">Sort by CVSS</option>
            <option value="age">Sort by Age</option>
            <option value="exploitability">Sort by Exploitability</option>
          </select>
          <input
            type="text"
            placeholder="Filter by host..."
            value={filter.host}
            onChange={(e) => setFilter({ ...filter, host: e.target.value })}
            className="bg-gray-800 border border-gray-700 rounded-lg px-4 py-2 text-white placeholder-gray-500 focus:outline-none focus:border-primary"
          />
          <input
            type="text"
            placeholder="Filter by CVE..."
            value={filter.cve}
            onChange={(e) => setFilter({ ...filter, cve: e.target.value })}
            className="bg-gray-800 border border-gray-700 rounded-lg px-4 py-2 text-white placeholder-gray-500 focus:outline-none focus:border-primary"
          />
        </div>

        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-700">
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Priority</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Host</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">CVE</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Severity</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">CVSS</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Package</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Age</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Exploit</th>
              </tr>
            </thead>
            <tbody>
              {paginatedVulns.map((vuln, index) => (
                <tr key={index} className="border-b border-gray-800 hover:bg-gray-800/50">
                  <td className="py-3 px-4">
                    <span className={`px-2 py-1 rounded text-xs font-bold ${
                      vuln.priority_score >= 80 ? 'bg-red-500/20 text-red-400' :
                      vuln.priority_score >= 60 ? 'bg-orange-500/20 text-orange-400' :
                      vuln.priority_score >= 40 ? 'bg-yellow-500/20 text-yellow-400' :
                      'bg-blue-500/20 text-blue-400'
                    }`}>
                      {vuln.priority_score}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-white font-medium">{vuln.host}</td>
                  <td className="py-3 px-4 text-gray-300">{vuln.cve}</td>
                  <td className="py-3 px-4">
                    <Badge variant={vuln.severity}>{vuln.severity.toUpperCase()}</Badge>
                  </td>
                  <td className="py-3 px-4 text-gray-300 font-bold">{vuln.cvss_score}</td>
                  <td className="py-3 px-4 text-gray-400 text-sm">{vuln.package_name}</td>
                  <td className="py-3 px-4 text-gray-300">{vuln.age_days}d</td>
                  <td className="py-3 px-4">
                    <span className={`px-2 py-1 rounded text-xs ${
                      vuln.exploitability >= 70 ? 'bg-red-500/20 text-red-400' :
                      vuln.exploitability >= 40 ? 'bg-yellow-500/20 text-yellow-400' :
                      'bg-green-500/20 text-green-400'
                    }`}>
                      {vuln.exploitability}%
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          
          {/* Pagination Controls */}
          {totalPages > 1 && (
            <div className="flex items-center justify-between mt-4 pt-4 border-t border-gray-700">
              <div className="text-sm text-gray-400">
                Showing {startIndex + 1}-{Math.min(endIndex, filteredVulns.length)} of {filteredVulns.length} vulnerabilities
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setCurrentPage(prev => Math.max(1, prev - 1))}
                  disabled={currentPage === 1}
                  className={`flex items-center gap-1 px-3 py-2 rounded-lg transition-colors ${
                    currentPage === 1
                      ? 'bg-gray-800 text-gray-500 cursor-not-allowed'
                      : 'bg-gray-800 text-white hover:bg-gray-700'
                  }`}
                >
                  <ChevronLeft size={16} />
                  Previous
                </button>
                
                <div className="flex items-center gap-1">
                  {[...Array(totalPages)].map((_, i) => {
                    const page = i + 1
                    // Show first page, last page, current page, and pages around current
                    if (
                      page === 1 ||
                      page === totalPages ||
                      (page >= currentPage - 1 && page <= currentPage + 1)
                    ) {
                      return (
                        <button
                          key={page}
                          onClick={() => setCurrentPage(page)}
                          className={`px-3 py-2 rounded-lg transition-colors ${
                            currentPage === page
                              ? 'bg-primary text-white'
                              : 'bg-gray-800 text-gray-300 hover:bg-gray-700'
                          }`}
                        >
                          {page}
                        </button>
                      )
                    } else if (page === currentPage - 2 || page === currentPage + 2) {
                      return <span key={page} className="text-gray-500">...</span>
                    }
                    return null
                  })}
                </div>
                
                <button
                  onClick={() => setCurrentPage(prev => Math.min(totalPages, prev + 1))}
                  disabled={currentPage === totalPages}
                  className={`flex items-center gap-1 px-3 py-2 rounded-lg transition-colors ${
                    currentPage === totalPages
                      ? 'bg-gray-800 text-gray-500 cursor-not-allowed'
                      : 'bg-gray-800 text-white hover:bg-gray-700'
                  }`}
                >
                  Next
                  <ChevronRight size={16} />
                </button>
              </div>
            </div>
          )}
        </div>
      </Card>
    </div>
  )
}
