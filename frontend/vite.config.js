import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const proxyTarget = env.VITE_API_PROXY_TARGET || env.VITE_API_BASE_URL || 'http://localhost:5000'
  const allowedHost = env.VITE_ALLOWED_HOST || 'lanell-peccant-gnawingly.ngrok-free.dev'

  return {
    plugins: [react()],
    server: {
      port: 3000,
      host: true,
      allowedHosts: [allowedHost],
      proxy: {
        '/api': {
          target: proxyTarget,
          changeOrigin: true,
          secure: false
        }
      }
    }
  }
})
