import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:7860',
        changeOrigin: true,
        secure: false,
      },
      '/ws': {
        target: 'ws://localhost:7860',
        ws: true,
        changeOrigin: true
      }
    }
  }
})
