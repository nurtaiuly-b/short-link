import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // in dev, forward /api to FastAPI so the browser sees one origin (no CORS)
  server: { proxy: { '/api': 'http://localhost:8000' } },
});
