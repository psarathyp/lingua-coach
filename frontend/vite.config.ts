import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Where to send /api requests. Docker Compose sets API_TARGET to the backend
// container; running on your Mac without Docker, it falls back to localhost.
const apiTarget = process.env.API_TARGET ?? 'http://127.0.0.1:8000'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': apiTarget,
    },
  },
})
