import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Relative base so GitHub Pages works under any /<repo-name>/ subpath or custom domain
export default defineConfig({
  base: './',
  plugins: [react()],
  build: {
    outDir: 'dist',
    assetsDir: 'assets',
  },
});
