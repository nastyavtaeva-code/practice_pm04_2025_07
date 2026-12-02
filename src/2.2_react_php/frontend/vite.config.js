import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// base './' — чтобы собранный проект открывался из любой папки
export default defineConfig({
  plugins: [react()],
  base: './',
  server: { proxy: { '/api': 'http://localhost:8081' } }
})
