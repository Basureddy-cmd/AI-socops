import { useState, useEffect } from 'react'
import { getAssetInventory } from '../services/api'
import MetricCard from '../components/MetricCard'
import Card from '../components/Card'
import LoadingSpinner from '../components/LoadingSpinner'
import Badge from '../components/Badge'
import { darkTooltipStyle } from '../components/CustomTooltip'
import { Server, CheckCircle, XCircle } from 'lucide-react'
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from 'recharts'

export default function Assets() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [searchTerm, setSearchTerm] = useState('')

  useEffect(() => {
    fetchData()
  }, [])

  const fetchData = async () => {
    try {
      const response = await getAssetInventory()
      setData(response.data.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  if (loading) return <LoadingSpinner size="lg" />
  if (!data) return null

  const { total_agents, agent_status, os_distribution, agents } = data

  const osData = os_distribution.map(os => ({
    name: os.os,
    value: os.count,
    color: os.os.toLowerCase().includes('windows') ? '#0078d4' :
           os.os.toLowerCase().includes('linux') ? '#f7931e' :
           os.os.toLowerCase().includes('ubuntu') ? '#e95420' : '#64748b'
  }))

  const filteredAgents = agents.filter(agent =>
    agent.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    agent.ip.includes(searchTerm)
  )

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-white mb-2">Asset Inventory</h1>
        <p className="text-gray-400">Monitor and manage all connected agents</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <MetricCard
          title="Total Agents"
          value={total_agents}
          icon={Server}
          color="blue"
        />
        <MetricCard
          title="Active"
          value={agent_status.active}
          icon={CheckCircle}
          color="green"
        />
        <MetricCard
          title="Disconnected"
          value={agent_status.disconnected}
          icon={XCircle}
          color="red"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card title="OS Distribution">
          <ResponsiveContainer width="100%" height={250}>
            <PieChart>
              <Pie
                data={osData}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                outerRadius={80}
                fill="#3b82f6"
                dataKey="value"
              >
                {osData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip {...darkTooltipStyle} />
            </PieChart>
          </ResponsiveContainer>
        </Card>

        <div className="lg:col-span-2">
          <Card title="Agent Status">
            <div className="grid grid-cols-2 gap-4 mb-4">
              <div className="text-center p-4 bg-green-500/10 rounded-lg border border-green-500/30">
                <div className="text-3xl font-bold text-green-500">{agent_status.active}</div>
                <div className="text-sm text-gray-400 mt-1">Active Agents</div>
              </div>
              <div className="text-center p-4 bg-red-500/10 rounded-lg border border-red-500/30">
                <div className="text-3xl font-bold text-red-500">{agent_status.disconnected}</div>
                <div className="text-sm text-gray-400 mt-1">Disconnected</div>
              </div>
            </div>
            <div className="text-sm text-gray-400">
              <p>Active agents are reporting normally. Disconnected agents may require attention.</p>
            </div>
          </Card>
        </div>
      </div>

      <Card title="All Agents">
        <div className="mb-4">
          <input
            type="text"
            placeholder="Search by name or IP..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="ms-input w-full"
          />
        </div>

        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-700">
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Agent</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">IP Address</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">OS</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Version</th>
                <th className="text-center py-3 px-4 text-gray-400 font-medium">Status</th>
                <th className="text-left py-3 px-4 text-gray-400 font-medium">Last Seen</th>
              </tr>
            </thead>
            <tbody>
              {filteredAgents.map((agent, index) => (
                <tr key={index} className="border-b border-gray-800 hover:bg-gray-800/50">
                  <td className="py-3 px-4 text-white font-medium">{agent.name}</td>
                  <td className="py-3 px-4 text-gray-300">{agent.ip}</td>
                  <td className="py-3 px-4 text-gray-300">{agent.os}</td>
                  <td className="py-3 px-4 text-gray-300">{agent.version}</td>
                  <td className="py-3 px-4 text-center">
                    <Badge variant={agent.status === 'active' ? 'success' : 'critical'}>
                      {agent.status}
                    </Badge>
                  </td>
                  <td className="py-3 px-4 text-gray-400">
                    {new Date(agent.last_keep_alive).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {filteredAgents.length === 0 && (
          <div className="text-center text-gray-400 py-8">
            No agents found matching your search
          </div>
        )}
      </Card>
    </div>
  )
}
