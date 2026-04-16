import { Menu, RefreshCw, Bot } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { API_BASE_URL } from '../config/api'
import { useState } from 'react'
import { getCurrentUser, logout } from '../utils/auth'

export default function Header({ toggleSidebar }) {
  const navigate = useNavigate()
  const [refreshing, setRefreshing] = useState(false)
  const user = getCurrentUser()

  const handleRefresh = async () => {
    if (refreshing) return
    setRefreshing(true)
    try {
      await fetch(`${API_BASE_URL}/api/system/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({}),
      })
      // Notify pages to re-fetch without a hard page reload.
      window.dispatchEvent(new Event('app:backend-refreshed'))
    } catch (_) {
      // Fallback: keep current UI; degraded banner will guide the user.
    } finally {
      setRefreshing(false)
    }
  }

  return (
    <header className="bg-dark-light border-b border-neutral-primary px-6 py-3 shadow-ms-depth-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <button
            onClick={toggleSidebar}
            className="p-2 hover:bg-neutral-primary rounded-ms transition-colors"
            aria-label="Toggle sidebar"
          >
            <Menu size={20} />
          </button>
          <div>
            <h2 className="text-base font-semibold text-white">
              Security Operations Center
            </h2>
            <p className="ms-text-caption">Real-time threat intelligence</p>
          </div>
        </div>
        
        <div className="flex items-center gap-3">
          {user && (
            <div className="hidden md:flex items-center text-xs text-gray-300 border border-gray-700 rounded px-2 py-1">
              {user.name} • {user.level || user.role}
            </div>
          )}
          <button
            onClick={() => navigate('/settings#rag')}
            className="ms-button flex items-center gap-2 bg-gradient-to-r from-ms-purple to-primary hover:from-purple-700 hover:to-primary-dark"
          >
            <Bot size={16} />
            <span className="text-sm font-semibold">AI Workspace</span>
          </button>
          <button
            onClick={handleRefresh}
            className="case-toolbar-btn-primary"
            aria-label="Refresh data"
          >
            <RefreshCw size={16} />
            <span className="text-sm">{refreshing ? 'Refreshing...' : 'Refresh'}</span>
          </button>
          <button
            onClick={() => {
              logout()
              navigate('/login')
            }}
            className="case-toolbar-btn"
            aria-label="Logout"
          >
            <span className="text-sm">Logout</span>
          </button>
        </div>
      </div>
    </header>
  )
}
