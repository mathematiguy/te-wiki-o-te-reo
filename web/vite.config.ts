import { readFileSync } from 'node:fs';
import { defineConfig, type Plugin } from 'vitest/config';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import { parse } from 'yaml';

const TEXT = new URL('./src/content/text.yaml', import.meta.url);

/**
 * The site's text lives in src/content/text.yaml: turn YAML imports into plain data at build time
 * (so the browser downloads no YAML parser), and fill index.html's %page.title% and
 * %page.description% from it.
 */
function siteText(): Plugin {
  const escape = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
  return {
    name: 'site-text',
    transform(code, id) {
      if (!id.endsWith('.yaml')) return null;
      return { code: `export default ${JSON.stringify(parse(code))};`, map: null };
    },
    transformIndexHtml(html) {
      const page = parse(readFileSync(TEXT, 'utf-8')).page as Record<string, string>;
      return html.replace(/%page\.(\w+)%/g, (whole, key: string) => (key in page ? escape(page[key]) : whole));
    },
    configureServer(server) {
      // Editing the text reloads the preview, including the page title.
      server.watcher.add(TEXT.pathname);
    },
  };
}

export default defineConfig({
  // Relative base so the built site works from any subpath or static host.
  base: './',
  plugins: [siteText(), svelte()],
  server: { host: true, port: 5173 },
  test: { include: ['src/**/*.test.ts'] },
});
