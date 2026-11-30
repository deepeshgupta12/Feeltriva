import { fileURLToPath, URL } from 'node:url';

import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

// Only VITE_-prefixed variables reach the browser bundle. Every one of them is public:
// never put a secret, provider key or service-role credential in a VITE_ variable.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    port: 5173,
    strictPort: true,
  },
  build: {
    rolldownOptions: {
      output: {
        // Keep long-lived framework code in its own cacheable chunks.
        codeSplitting: {
          groups: [
            { name: 'react', test: /node_modules[\\/](react|react-dom|scheduler)[\\/]/, priority: 20 },
            { name: 'vendor', test: /node_modules[\\/]/, priority: 10 },
          ],
        },
      },
    },
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    include: ['src/**/*.test.{ts,tsx}'],
    css: false,
    restoreMocks: true,
    // The first test of a file that renders the whole review workspace has taken longer than the default of
    // five seconds on a busy machine (BUG-039, seen again in M3.10a). A test that hangs still fails.
    testTimeout: 15_000,
    // Tests always run against the in-memory mock unless a test builds its own adapter.
    env: {
      VITE_SERVICE_MODE: 'mock',
      VITE_DEV_AUTH: 'false',
    },
  },
});
