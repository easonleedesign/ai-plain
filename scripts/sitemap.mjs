// 建置後產生 dist/sitemap.xml，讓搜尋引擎知道有哪些頁面。
import { readdirSync, statSync, writeFileSync } from 'node:fs';
import { join, relative } from 'node:path';

const SITE = 'https://easonleedesign.github.io/ai-plain';
const DIST = new URL('../dist/', import.meta.url).pathname;
const walk = dir => readdirSync(dir).flatMap(n => {
  const p = join(dir, n);
  return statSync(p).isDirectory() ? walk(p) : [p];
});
const today = new Date().toISOString().slice(0, 10);
const urls = walk(DIST)
  .filter(f => f.endsWith('.html') && !f.endsWith('404.html'))
  .map(f => relative(DIST, f).split('\\').join('/'))
  .map(p => (p === 'index.html' ? '/' : '/' + p))
  .sort();
const xml = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls.map(u => `  <url><loc>${SITE}${u}</loc><lastmod>${today}</lastmod></url>`).join('\n')}
</urlset>
`;
writeFileSync(join(DIST, 'sitemap.xml'), xml);
console.log(`sitemap: ${urls.length} 頁`);
