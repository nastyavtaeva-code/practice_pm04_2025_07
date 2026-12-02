import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// base './' — сборка открывается из любой папки;
// /submit.php проксируется на PHP-сервер при разработке (npm run dev)
export default defineConfig({
  plugins: [react()],
  base: './',
  server: { proxy: { '/submit.php': 'http://localhost:8085' } }
})
