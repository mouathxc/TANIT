import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

export default defineConfig({
  server: {
    proxy: { '/api': { target: 'http://127.0.0.1:8765', changeOrigin: true } },
  },
  devtools: {
    apply: 'serve',
  },
  // Lazy scenes must not import the entry URL after an interrupted launch.
  build: {
    rolldownOptions: {
      output: {
        codeSplitting: {
          groups: [
            {
              name: 'shared-runtime',
              test: /(?:rolldown:runtime|vite\/preload-helper|node_modules\/(?:react|react-dom|scheduler)\/|src\/mission\.ts)/,
            },
          ],
        },
      },
    },
  },
  plugins: [react(), tailwindcss()],
})
