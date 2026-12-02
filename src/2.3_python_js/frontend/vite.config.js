import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Сборка кладётся в ../static/dist: Flask отдаёт её как есть
// (static_url_path=""), поэтому base должен указывать на /dist/.
export default defineConfig({
  plugins: [react()],
  base: '/dist/',
  build: { outDir: '../static/dist', emptyOutDir: true }
})
