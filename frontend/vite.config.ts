/// <reference types="vitest" />
import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
import { seoPlugin } from './seoPlugin.ts';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, '.', '');
  const proxyTarget = env.VITE_PROXY_TARGET || 'http://127.0.0.1:8000';

  return {
    plugins: [react(), seoPlugin(proxyTarget)],
    preview: {
      headers: {
        'Content-Security-Policy': "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com data:; img-src 'self' data: blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self';",
        'X-Content-Type-Options': 'nosniff',
      },
      proxy: {
        '/api': { target: proxyTarget, changeOrigin: true },
        '/admin': { target: proxyTarget, changeOrigin: true },
        '/static': { target: proxyTarget, changeOrigin: true },
        '/robots.txt': { target: proxyTarget }, '/sitemap.xml': { target: proxyTarget },
      },
    },
    server: {
      port: 5173,
      host: true,
      proxy: {
        '/robots.txt': { target: proxyTarget },
        '/sitemap.xml': { target: proxyTarget },
        '/api': {
          target: proxyTarget,
          changeOrigin: true,
        },
        '/admin': {
          target: proxyTarget,
          changeOrigin: true,
        },
        '/static': {
          target: proxyTarget,
          changeOrigin: true,
        },
      },
    },
    test: {
      globals: true,
      environment: 'jsdom',
      setupFiles: ['./src/test/setup.ts'],
      exclude: ['e2e/**', 'e2e-empty/**', 'node_modules/**'],
      css: false,
    },
  };
});
