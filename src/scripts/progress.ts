// 學習進度只存在讀者自己的瀏覽器（localStorage），不需要登入；瀏覽器不允許時就安靜略過。
const KEY = 'aiplain.read';
export function readList(): string[] {
  try { return JSON.parse(localStorage.getItem(KEY) || '[]'); } catch { return []; }
}
export function markRead(slug: string) {
  try {
    const a = readList();
    if (!a.includes(slug)) { a.push(slug); localStorage.setItem(KEY, JSON.stringify(a)); }
  } catch { /* 無痕模式或被封鎖時略過 */ }
}
export const esc = (s: unknown) => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]!));
