"""把網站的 8 篇主題文章和名詞辭典切成小段，存成 server/data/chunks.json。

用法（在 repo 根目錄）：python server/build_index.py

每一段都記得自己來自哪一篇、哪一個區塊，問問小老師回答時才能附上出處。
只用 Python 標準庫，不需要額外套件。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOPICS_DIR = ROOT / "src" / "pages" / "topics"
SITE_TS = ROOT / "src" / "data" / "site.ts"
OUT = Path(__file__).resolve().parent / "data" / "chunks.json"
# Agent 體驗館的工具要用的結構化資料：主題、測驗、學習路線、名詞
SITE_OUT = Path(__file__).resolve().parent / "data" / "site_data.json"

SECTION_NAMES = {
    "Analogy": "生活比喻",
    "Misconceptions": "常見誤解",
    "Uses": "生活中的應用",
    "Engineer": "工程師版",
    "ChoiceCards": "練習題",
}
# 互動示範的內容寫在元件裡，不在文章文字中，所以略過
SKIP = {"NextWord", "OpenBook", "FruitSorter", "TokenSplitter", "PromptBuilder", "AgentSteps"}


def split_frontmatter(text: str) -> tuple[str, str]:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return "", text
    return m.group(1), text[m.end():]


def fm_value(fm: str, key: str) -> str:
    m = re.search(rf"^{key}:\s*(.+)$", fm, re.M)
    return m.group(1).strip().strip('"') if m else ""


def parse_quiz(fm: str) -> list[dict]:
    """frontmatter 裡的測驗：q 題目、o 選項、a 答案索引、w 解說。"""
    out = []
    for block in re.split(r"\n  - q: ", "\n" + fm.split("quiz:", 1)[-1].split("\nrefs:", 1)[0])[1:]:
        q = block.split("\n", 1)[0].strip()
        o = re.search(r"o:\s*\[(.*)\]", block)
        a = re.search(r"a:\s*(\d+)", block)
        w = re.search(r"w:\s*(.+)", block)
        opts = re.findall(r'"([^"]*)"', o.group(1)) if o else []
        ans = opts[int(a.group(1))] if a and opts and int(a.group(1)) < len(opts) else ""
        out.append({"q": q, "a": ans, "w": w.group(1).strip() if w else ""})
    return out


def clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text)          # HTML 標籤
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)   # 粗體
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"^\s*-\s+", "", text, flags=re.M)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()


def blocks(body: str):
    """把 MDX 內文切成最上層的區塊：元件或 HTML。"""
    lines = [l for l in body.split("\n") if not l.startswith("import ")]
    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r"^<([A-Za-z]+)", line)
        if not m:
            i += 1
            continue
        tag = m.group(1)
        j = i
        if tag[0].isupper():
            # 自己關閉的元件：找到「/>」；有內文的元件：找到 </Tag>
            while j < len(lines):
                if lines[j].rstrip().endswith("/>") or lines[j].startswith(f"</{tag}>"):
                    break
                j += 1
        else:
            depth = 0
            while j < len(lines):
                depth += len(re.findall(rf"<{tag}\b", lines[j])) - len(re.findall(rf"</{tag}>", lines[j]))
                if depth <= 0 and j > i:
                    break
                j += 1
        yield tag, "\n".join(lines[i:j + 1])
        i = j + 1


def attr(src: str, name: str) -> str:
    m = re.search(rf'\b{name}="([^"]*)"', src)
    return m.group(1) if m else ""


def items(src: str) -> list[dict]:
    out = []
    for obj in re.findall(r"\{\s*([a-z]+\s*:.*?)\s*\}(?=\s*[,\]])", src, re.S):
        pairs = dict(re.findall(r"([a-z]+)\s*:\s*'((?:[^'\\]|\\.)*)'", obj))
        if pairs:
            out.append(pairs)
    return out


def topic_chunks(path: Path) -> list[dict]:
    fm, body = split_frontmatter(path.read_text(encoding="utf-8"))
    slug = fm_value(fm, "slug") or path.stem
    title = fm_value(fm, "title")
    base = {"slug": slug, "title": title, "url": f"topics/{slug}.html"}
    chunks = [{**base, "section": "一句話解釋", "text": fm_value(fm, "oneliner")}]

    for tag, src in blocks(body):
        if tag in SKIP:
            continue
        if tag == "Analogy":
            inner = re.sub(r"^<Analogy[^>]*>|</Analogy>$", "", src.strip(), flags=re.S)
            text = f"{attr(src, 'title')}\n{clean(inner)}\n比喻不準的地方：{attr(src, 'miss')}"
        elif tag == "Misconceptions":
            text = "\n".join(f"誤解：{it.get('wrong','')} 其實：{it.get('right','')}" for it in items(src))
        elif tag == "Uses":
            text = "\n".join(f"{it.get('t','')}：{it.get('d','')}" for it in items(src))
        elif tag == "Engineer":
            text = clean(re.sub(r"^<Engineer[^>]*>|</Engineer>$", "", src.strip(), flags=re.S))
        elif tag == "ChoiceCards":
            text = attr(src, "intro") + "\n" + "\n".join(
                f"{it.get('text','')} 說明：{it.get('why','')}" for it in items(src)
            ) + "\n" + attr(src, "note")
        else:
            h2 = re.search(r"<h2>(.*?)</h2>", src)
            text = clean(src)
            chunks.append({**base, "section": h2.group(1) if h2 else "內文", "text": text})
            continue
        chunks.append({**base, "section": SECTION_NAMES.get(tag, tag), "text": text.strip()})

    quiz = parse_quiz(fm)
    if quiz:
        text = "\n".join(f"問：{q['q']} 答：{q['a']}。{q['w']}" for q in quiz)
        chunks.append({**base, "section": "小測驗", "text": text})
    return [c for c in chunks if c["text"]]


def full_quiz(fm: str) -> list[dict]:
    """和 parse_quiz 一樣，但保留全部選項和答案編號，給出題工具用。"""
    out = []
    for block in re.split(r"\n  - q: ", "\n" + fm.split("quiz:", 1)[-1].split("\nrefs:", 1)[0])[1:]:
        o = re.search(r"o:\s*\[(.*)\]", block)
        a = re.search(r"a:\s*(\d+)", block)
        w = re.search(r"w:\s*(.+)", block)
        opts = re.findall(r'"([^"]*)"', o.group(1)) if o else []
        if opts and a and int(a.group(1)) < len(opts):
            out.append({"q": block.split("\n", 1)[0].strip(), "options": opts,
                        "answer": int(a.group(1)), "why": w.group(1).strip() if w else ""})
    return out


def site_data() -> dict:
    src = SITE_TS.read_text(encoding="utf-8")
    topics = []
    for slug, title, desc, level, minutes in re.findall(
        r"\{\s*slug:\s*'([^']+)',\s*title:\s*'([^']+)',\s*desc:\s*'([^']+)',\s*level:\s*'([^']+)',\s*minutes:\s*(\d+)", src
    ):
        path = TOPICS_DIR / f"{slug}.mdx"
        fm = split_frontmatter(path.read_text(encoding="utf-8"))[0] if path.exists() else ""
        topics.append({"slug": slug, "title": title, "desc": desc, "level": level, "minutes": int(minutes),
                       "oneliner": fm_value(fm, "oneliner"), "url": f"topics/{slug}.html", "quiz": full_quiz(fm)})
    routes = []
    for title, who, items_src in re.findall(r"\{\s*title:\s*'([^']+)',\s*who:\s*'([^']+)',\s*items:\s*\[([^\]]*)\]", src):
        routes.append({"title": title, "who": who, "items": re.findall(r"'([^']+)'", items_src)})
    glossary = [{"term": t, "plain": p, "topic": tp or None} for t, p, tp in re.findall(
        r"\{\s*term:\s*'([^']+)',\s*plain:\s*'([^']+)'(?:,\s*topic:\s*'([^']+)')?", src)]
    return {"topics": topics, "routes": routes, "glossary": glossary}


def glossary_chunks() -> list[dict]:
    src = SITE_TS.read_text(encoding="utf-8")
    titles = dict(re.findall(r"slug:\s*'([^']+)',\s*title:\s*'([^']+)'", src))
    out = []
    for term, plain, topic in re.findall(
        r"\{\s*term:\s*'([^']+)',\s*plain:\s*'([^']+)'(?:,\s*topic:\s*'([^']+)')?", src
    ):
        out.append({
            "slug": topic or "glossary",
            "title": titles.get(topic, "名詞辭典"),
            "url": "glossary.html",
            "section": "名詞辭典",
            "text": f"{term}：{plain}",
        })
    return out


def main() -> None:
    chunks = []
    for path in sorted(TOPICS_DIR.glob("*.mdx")):
        chunks.extend(topic_chunks(path))
    chunks.extend(glossary_chunks())
    for i, c in enumerate(chunks):
        c["id"] = i
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(chunks, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"寫入 {len(chunks)} 段 → {OUT.relative_to(ROOT)}")
    data = site_data()
    SITE_OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"寫入 {len(data['topics'])} 個主題、{len(data['routes'])} 條路線、{len(data['glossary'])} 個名詞 → {SITE_OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
