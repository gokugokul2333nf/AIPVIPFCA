import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// In development Vite serves the UI on :5173 and forwards API/file requests to Flask on :5050.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:5050',
      '/files': 'http://127.0.0.1:5050',
    },
  },
  build: { outDir: 'dist', emptyOutDir: true },
});
