import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  build: {
    outDir: 'dist',
    sourcemap: false,
    chunkSizeWarningLimit: 600,
  },
  server: {
    // 本地开发时把 /api 代理到后端（生产由 Nginx 反代）
    proxy: { '/api': 'http://127.0.0.1:8001' },
  },
})
