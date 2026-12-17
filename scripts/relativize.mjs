// 建置後處理：把 dist 裡的絕對路徑（/topics/llm、/_astro/x.js）改成相對路徑和 .html 檔名。
// 原因：Claude 的 artifact 預覽和直接開檔案時，網站不在網域根目錄，絕對路徑會找不到。
// 正式部署到自己的網域時不需要這一步，用 npm run build 即可。
import { readdirSync, readFileSync, writeFileSync, statSync } from 'node:fs';
import { join, relative, dirname, posix } from 'node:path';

const DIST = new URL('../dist/', import.meta.url).pathname;

function walk(dir) {
  return readdirSync(dir).flatMap(n => {
    const p = join(dir, n);
    return statSync(p).isDirectory() ? walk(p) : [p];
  });
}

let changed = 0;
for (const file of walk(DIST).filter(f => f.endsWith('.html'))) {
  const fromDir = dirname(relative(DIST, file)).split('\\').join('/');
  const rel = target => {
    let r = posix.relative(fromDir === '.' ? '' : fromDir, target);
    return r === '' ? './' : r.startsWith('.') ? r : './' + r;
  };
  const html = readFileSync(file, 'utf8').replace(/(href|src)="\/(?!\/)([^"#?]*)([#?][^"]*)?"/g, (_, attr, path, tail = '') => {
    let target;
    if (path === '') target = 'index.html';
    else if (path.startsWith('assets/') || path.startsWith('_astro/') || /\.[a-z0-9]+$/i.test(path)) target = path;
    else target = path.replace(/\/$/, '') + '.html';
    changed++;
    return `${attr}="${rel(target)}${tail}"`;
  });
  writeFileSync(file, html);
}
console.log(`relativize: 改寫了 ${changed} 個連結`);
