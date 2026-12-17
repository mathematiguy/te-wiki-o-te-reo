import { defineConfig } from 'vitest/config';
import { svelte } from '@sveltejs/vite-plugin-svelte';

export default defineConfig({
  // Relative base so the built site works from any subpath or static host.
  base: './',
  plugins: [svelte()],
  server: { host: true, port: 5173 },
  test: { include: ['src/**/*.test.ts'] },
});
