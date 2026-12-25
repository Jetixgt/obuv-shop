import { defineConfig } from 'vite'

// запросы /api во время разработки перенаправляются на FastAPI
export default defineConfig({
  server: {
    host: 'localhost',
    port: 5173,
    strictPort: true,
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
})
