import { defineConfig } from 'astro/config';
import mdx from '@astrojs/mdx';
import tailwindcss from '@tailwindcss/vite';

// build.format 'file'：每頁輸出成 xxx.html，方便放到任何靜態主機或做預覽
export default defineConfig({
  integrations: [mdx()],
  vite: { plugins: [tailwindcss()] },
  build: { assets: 'assets', format: 'file', inlineStylesheets: 'always' },
});
