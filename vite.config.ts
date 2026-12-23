import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import VueDevTools from 'vite-plugin-vue-devtools'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [vue(), VueDevTools()],
  build: {
    assetsDir: "static",
  },
  server: {
    // 開発時は `python main.py --dev` で起動したAPIへ中継する
    proxy: {
      '/api': { target: 'http://localhost:5000', changeOrigin: true }
    }
  },

  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    }
  }
})
