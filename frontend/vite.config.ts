import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      '/api': { target: 'http://localhost:8000', rewrite: (p) => p.replace(/^\/api/, '') },
      '/chat': 'http://localhost:8000',
      '/files': 'http://localhost:8000',
      '/search': 'http://localhost:8000',
      '/events': 'http://localhost:8000',
      '/todos': 'http://localhost:8000',
      '/index': 'http://localhost:8000',
      '/health': 'http://localhost:8000',
      '/history': 'http://localhost:8000',
    },
  },
})
