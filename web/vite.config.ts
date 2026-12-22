import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  base: './',
  plugins: [react()],
  publicDir: '../build/atlas-assets',
  build: {
    outDir: '../build/site',
    emptyOutDir: true,
    rollupOptions: { output: { manualChunks: { cytoscape: ['cytoscape'] } } },
  },
})
