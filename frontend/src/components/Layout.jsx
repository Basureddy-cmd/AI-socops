import { useEffect, useState } from 'react'
import Sidebar from './Sidebar'
import Header from './Header'
import { API_BASE_URL } from '../config/api'

export default function Layout({ children }) {
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [health, setHealth] = useState({
    status: 'healthy',
    services: { backend: { ok: true }, rag: { ok: true } },
    checkedAt: null,
    lastSuccessAt: null,
  })

  useEffect(() => {
    let mounted = true
    const poll = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/api/system/health`)
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        const payload = await res.json()
        if (!mounted) return
        const nowIso = new Date().toISOString()
        setHealth((prev) => ({
          status: payload?.status || 'healthy',
          services: payload?.services || prev.services,
          checkedAt: payload?.checked_at || nowIso,
          lastSuccessAt: (payload?.status === 'healthy') ? (payload?.checked_at || nowIso) : prev.lastSuccessAt,
        }))
      } catch (_) {
        if (!mounted) return
        setHealth((prev) => ({
          ...prev,
          status: 'degraded',
          checkedAt: new Date().toISOString(),
        }))
      }
    }
    poll()
    const id = window.setInterval(poll, 10000)
    return () => {
      mounted = false
      window.clearInterval(id)
    }
  }, [])

  return (
    <div className="flex h-screen bg-dark overflow-hidden">
      <Sidebar isOpen={sidebarOpen} />
      <div className="relative flex-1 flex flex-col overflow-hidden">
        <div className="pointer-events-none absolute inset-0 opacity-60">
          <div className="absolute inset-x-0 top-0 h-48 bg-gradient-to-b from-blue-900/20 via-sky-900/10 to-transparent" />
          <div className="absolute right-0 top-16 h-64 w-64 rounded-full bg-purple-900/10 blur-3xl" />
        </div>
        <Header toggleSidebar={() => setSidebarOpen(!sidebarOpen)} />
        {health.status !== 'healthy' && (
          <div className="relative z-10 px-6 py-2 border-b border-amber-700 bg-amber-900/30">
            <p className="text-xs text-amber-200">
              System degraded: backend {health.services?.backend?.ok ? 'online' : 'offline'}, RAG {health.services?.rag?.ok ? 'online' : 'offline'}.
              {health.lastSuccessAt ? ` Last healthy: ${new Date(health.lastSuccessAt).toLocaleTimeString()}.` : ''}
            </p>
          </div>
        )}
        <main className="relative z-10 flex-1 overflow-y-auto p-6">
          <div className="mx-auto w-full max-w-[1600px]">
            {children}
          </div>
        </main>
      </div>
    </div>
  )
}
