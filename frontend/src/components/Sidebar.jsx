import { Link, useLocation } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { AlertTriangle, Shield, Settings } from 'lucide-react'

const menuItems = [
  { path: '/alerts', icon: AlertTriangle, label: 'Alert Triage' },
  { path: '/incidents', icon: Shield, label: 'Incidents' },
  { path: '/settings', icon: Settings, label: 'Settings' },
]

export default function Sidebar({ isOpen }) {
  const location = useLocation()
  const [now, setNow] = useState(() => new Date())

  useEffect(() => {
    const timer = window.setInterval(() => setNow(new Date()), 1000)
    return () => window.clearInterval(timer)
  }, [])

  if (!isOpen) return null

  return (
    <div className="w-64 bg-dark-light border-r border-neutral-primary flex flex-col shadow-ms-depth-8">
      <div className="p-6 border-b border-neutral-primary">
        <h1 className="ms-text-subtitle text-white">SOC Intelligence</h1>
        <p className="ms-text-caption mt-1">Platform v1.0</p>
      </div>

      <nav className="flex-1 overflow-y-auto p-3">
        {menuItems.map((item) => {
          const Icon = item.icon
          const isActive =
            location.pathname === item.path ||
            (item.path === '/alerts' && (location.pathname === '/' || location.pathname.startsWith('/alerts'))) ||
            (item.path === '/incidents' && location.pathname.startsWith('/incidents')) ||
            (item.path === '/settings' && location.pathname.startsWith('/settings'))

          return (
            <Link
              key={item.path}
              to={item.path}
              className={`flex items-center gap-3 px-4 py-2.5 rounded-ms mb-1 transition-all ${
                isActive
                  ? 'bg-primary text-white shadow-ms-depth-4'
                  : 'text-gray-300 hover:bg-neutral-primary hover:text-white'
              }`}
            >
              <Icon size={18} />
              <span className="text-sm font-medium">{item.label}</span>
            </Link>
          )
        })}
      </nav>

      <div className="p-4 border-t border-neutral-primary">
        <div className="ms-text-caption">
          <div className="flex items-center gap-2 mb-2">
            <div className="w-2 h-2 bg-success rounded-full animate-pulse"></div>
            <span className="text-gray-300">System Online</span>
          </div>
          <div className="text-neutral-tertiary">
            {now.toLocaleTimeString()}
          </div>
        </div>
      </div>
    </div>
  )
}
