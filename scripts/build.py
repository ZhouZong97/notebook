#!/usr/bin/env python3
"""Static site generator for NoteBook (Route A: Page Bundle Markdown -> Static HTML + JSON + README)."""

from __future__ import annotations

import html
import json
import os
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
POSTS_DIR = ROOT / "posts"
ARTICLES_DIR = ROOT / "articles"
DATA_FILE = ROOT / "data" / "articles.json"
README_FILE = ROOT / "README.md"
ASSET_VERSION = "20261215d"
GITHUB_REPO_URL = "https://github.com/ZhouZong97/notebook"

GITHUB_SVG = (
    '<svg viewBox="0 0 16 16" width="17" height="17" fill="currentColor" aria-hidden="true">'
    '<path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 '
    '0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53'
    '.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 '
    '0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27'
    's1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 '
    '0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38'
    'A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8"/>'
    "</svg>"
)


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return {}, text

    meta: dict[str, Any] = {}
    for line in lines[1:end_idx]:
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip()
        val = val.strip()
        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            meta[key] = [item.strip().strip("\"'") for item in inner.split(",") if item.strip()] if inner else []
        else:
            if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
                val = val[1:-1]
            meta[key] = val
    body = "\n".join(lines[end_idx + 1 :])
    return meta, body


def render_inline(text: str) -> str:
    """Safely render inline code, bold, markdown links, and bare https:// URLs."""
    tokens: list[str] = []

    def stash(html_fragment: str) -> str:
        idx = len(tokens)
        tokens.append(html_fragment)
        return f"\x00TOK{idx}\x00"

    def repl_code(m: re.Match[str]) -> str:
        return stash(f'<code class="inline-code">{html.escape(m.group(1))}</code>')

    work = re.sub(r"`([^`]+)`", repl_code, text)

    def repl_md_link(m: re.Match[str]) -> str:
        label = html.escape(m.group(1))
        url = m.group(2).strip()
        if url.startswith("https://"):
            return stash(
                f'<a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{label}</a>'
            )
        return label

    work = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl_md_link, work)

    work = html.escape(work)
    work = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", work)

    def repl_bare_url(m: re.Match[str]) -> str:
        raw = m.group(0)
        clean = raw.rstrip(".,;:!?。，；：！？")
        suf = raw[len(clean) :]
        return f'<a href="{clean}" target="_blank" rel="noopener noreferrer">{clean}</a>{suf}'

    work = re.sub(r'https://[^\s<>"\'()\x00]+', repl_bare_url, work)

    for idx, frag in enumerate(tokens):
        work = work.replace(f"\x00TOK{idx}\x00", frag)
    return work


def split_table_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    cells: list[str] = []
    cur: list[str] = []
    esc = False
    for ch in stripped:
        if esc:
            cur.append(ch)
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == "|":
            cells.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    cells.append("".join(cur).strip())
    return cells


def is_table_sep(line: str) -> bool:
    s = line.strip()
    if "|" not in s:
        return False
    cells = split_table_row(s)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", c) for c in cells)


def resolve_image_src(raw_src: str, bundle_rel_dir: str) -> str:
    src = raw_src.strip()
    if src.startswith("https://"):
        return src
    clean = src[2:] if src.startswith("./") else src
    return f"../../posts/{bundle_rel_dir}/{clean}"


def render_markdown(md_body: str, bundle_rel_dir: str) -> tuple[str, list[dict[str, str]]]:
    lines = md_body.splitlines()
    i = 0
    n = len(lines)
    html_parts: list[str] = []
    toc: list[dict[str, str]] = []
    h3_idx = 0
    h4_idx = 0

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < n:
                i += 1
            cls = f' class="language-{html.escape(lang, quote=True)}"' if lang else ""
            html_parts.append(f"<pre><code{cls}>{html.escape(chr(10).join(code_lines))}</code></pre>")
            continue

        # Headings (##, ###, ####)
        m_head = re.match(r"^(#{2,4})\s+(.+)$", stripped)
        if m_head:
            level = len(m_head.group(1))
            title = m_head.group(2).strip()
            if level <= 3:
                h3_idx += 1
                h4_idx = 0
                sec_id = f"sec-{h3_idx}"
                tag = "h3"
            else:
                h4_idx += 1
                sec_id = f"sec-{h3_idx}-{h4_idx}"
                tag = "h4"
            toc.append({"id": sec_id, "text": title, "level": tag})
            html_parts.append(f'<{tag} id="{sec_id}">{render_inline(title)}</{tag}>')
            i += 1
            continue

        # Standalone image line
        m_img = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", stripped)
        if m_img:
            alt = m_img.group(1).strip() or "文章配图"
            src = resolve_image_src(m_img.group(2), bundle_rel_dir)
            html_parts.append(
                f'<figure class="doc-figure"><img src="{html.escape(src, quote=True)}" '
                f'alt="{html.escape(alt, quote=True)}" loading="lazy" decoding="async" /></figure>'
            )
            i += 1
            continue

        # GFM Table
        if "|" in stripped and i + 1 < n and is_table_sep(lines[i + 1]):
            headers = split_table_row(line)
            i += 2
            rows: list[list[str]] = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                rows.append(split_table_row(lines[i]))
                i += 1
            ths = "".join(f"<th>{render_inline(h)}</th>" for h in headers)
            trs = "".join(
                "<tr>" + "".join(f"<td>{render_inline(c)}</td>" for c in r) + "</tr>"
                for r in rows
            )
            html_parts.append(
                f'<div class="doc-table-wrap"><table class="doc-table"><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table></div>'
            )
            continue

        # Blockquote
        if stripped.startswith(">"):
            q_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(lines[i].strip()[1:].strip())
                i += 1
            html_parts.append(f"<blockquote><p>{render_inline(' '.join(q_lines))}</p></blockquote>")
            continue

        # Unordered list
        if re.match(r"^[-*]\s+", stripped):
            items: list[str] = []
            while i < n and re.match(r"^\s*[-*]\s+", lines[i]):
                items.append(re.sub(r"^\s*[-*]\s+", "", lines[i]).strip())
                i += 1
            lis = "".join(f"<li>{render_inline(it)}</li>" for it in items)
            html_parts.append(f"<ul>{lis}</ul>")
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\s*\d+\.\s+", lines[i]):
                items.append(re.sub(r"^\s*\d+\.\s+", "", lines[i]).strip())
                i += 1
            lis = "".join(f"<li>{render_inline(it)}</li>" for it in items)
            html_parts.append(f"<ol>{lis}</ol>")
            continue

        # Paragraph
        p_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt.startswith("#")
                or nxt.startswith("```")
                or nxt.startswith(">")
                or re.match(r"^[-*]\s+", nxt)
                or re.match(r"^\d+\.\s+", nxt)
                or re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", nxt)
                or ("|" in nxt and i + 1 < n and is_table_sep(lines[i + 1]))
            ):
                break
            p_lines.append(nxt)
            i += 1
        html_parts.append(f"<p>{render_inline(' '.join(p_lines))}</p>")

    return "\n          ".join(html_parts), toc


def render_article_page(meta: dict[str, Any], content_html: str, toc: list[dict[str, str]]) -> str:
    title_esc = html.escape(str(meta.get("title", "未命名文章")))
    summary_esc = html.escape(str(meta.get("summary", "")))
    category_esc = html.escape(str(meta.get("category", "技术文档")))
    tags = meta.get("tags") or []
    badge_text = f"{category_esc} · {html.escape(str(tags[1]))}" if len(tags) > 1 else category_esc

    author = str(meta.get("author", "")).strip()
    published = str(meta.get("publishedAt") or meta.get("date") or "").strip()
    source_name = str(meta.get("sourceName", "原文")).strip()
    source_url = str(meta.get("sourceUrl", "")).strip()

    meta_spans: list[str] = []
    if author:
        meta_spans.append(f"<span>作者：{html.escape(author)}</span>")
    if published:
        meta_spans.append(f"<span>发布时间：{html.escape(published)}</span>")
    if source_url.startswith("https://"):
        meta_spans.append(
            f'<span>来源：<a href="{html.escape(source_url, quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(source_name)} 原文</a></span>'
        )
    meta_html = "\n            ".join(meta_spans)

    toc_html = "\n          ".join(
        f'<li><a class="toc-link{" toc-sub" if t["level"] == "h4" else ""}" href="#{t["id"]}">{html.escape(t["text"])}</a></li>'
        for t in toc
    )

    source_footer = ""
    if source_url.startswith("https://"):
        author_part = f"本文作者「{html.escape(author)}」，" if author else ""
        source_footer = f"""
        <footer class="source-notice">
          <div><strong>出处声明：</strong>{author_part}首发于 <a href="{html.escape(source_url, quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(source_name)}</a>（{html.escape(source_url)}）。</div>
          <div>本页面仅保留文章正文与原始配图用于个人学习归档，版权归原作者及原平台所有。</div>
        </footer>"""

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title_esc} · NoteBook</title>
  <meta name="description" content="{summary_esc}" />
  <link rel="icon" type="image/svg+xml" href="../../favicon.svg" />
  <script>
    (function () {{
      try {{
        var mode = localStorage.getItem("notebook_theme_mode") || "auto";
        var hour = new Date().getHours();
        var resolved = mode === "auto" ? (hour >= 6 && hour < 19 ? "light" : "dark") : mode;
        document.documentElement.dataset.theme = resolved;
        document.documentElement.dataset.themeMode = mode;
      }} catch (e) {{
        document.documentElement.dataset.theme = "dark";
        document.documentElement.dataset.themeMode = "auto";
      }}
    }})();
  </script>
  <link rel="stylesheet" href="../../assets/css/style.css?v={ASSET_VERSION}" />
</head>
<body data-page="article">
  <header class="topbar">
    <div class="container topbar-inner">
      <a href="../../index.html" class="brand">
        <span class="brand-badge">NB</span>
        <span class="brand-text">
          <strong>NoteBook</strong>
          <small>TECH DOCS &amp; NOTES</small>
        </span>
      </a>

      <div class="topbar-actions">
        <a href="../../index.html" class="back-link">← 返回首页</a>
        <a
          href="{GITHUB_REPO_URL}"
          class="github-link"
          target="_blank"
          rel="noopener noreferrer"
          aria-label="访问 GitHub 仓库"
          title="GitHub 仓库"
        >
          {GITHUB_SVG}
          <span>GitHub</span>
        </a>
        <div class="theme-switcher" role="group" aria-label="主题模式切换">
          <button type="button" class="theme-opt" data-mode="auto" title="按本地时间自动切换 (06:00-18:59 浅色 / 19:00-05:59 深色)">自动</button>
          <button type="button" class="theme-opt" data-mode="light" title="浅色模式">浅色</button>
          <button type="button" class="theme-opt" data-mode="dark" title="黑夜模式">黑夜</button>
        </div>
      </div>
    </div>
  </header>

  <main class="container main-shell">
    <details class="toc-mobile">
      <summary>章节目录</summary>
      <ul class="toc-list" style="margin-top: 10px;">
        {toc_html}
      </ul>
    </details>

    <div class="article-layout">
      <aside class="toc-sidebar" aria-label="文章目录">
        <h2 class="toc-title">On This Page</h2>
        <ul class="toc-list">
          {toc_html}
        </ul>
      </aside>

      <article class="article-body-card">
        <header class="article-header">
          <span class="badge">{badge_text}</span>
          <h1>{title_esc}</h1>
          <div class="article-meta">
            {meta_html}
          </div>
          {f'<p class="article-summary">{summary_esc}</p>' if summary_esc else ''}
        </header>

        <div class="article-content">
          {content_html}
        </div>
{source_footer}
      </article>
    </div>
  </main>

  <footer class="footer">
    <div class="container footer-inner">
      <span>NoteBook · Technical Documentation Archive</span>
      <a href="https://nipw.cn/ipv6webcheck/?site=note.cqcet.vip" title="本站支持 IPv6访问" target="_blank" rel="noopener noreferrer">
        <img style="display:inline-block;vertical-align:middle" alt="本站支持 IPv6访问" src="https://nipw.cn/ipv6-certified-s1.svg" />
      </a>
    </div>
  </footer>

  <script data-cfasync="false" type="module" src="../../assets/js/main.js?v={ASSET_VERSION}"></script>
</body>
</html>
"""


def build_readme(articles: list[dict[str, Any]]) -> str:
    lines = [
        "# NoteBook · 文章目录",
        "",
        "> 在线站点：[https://note.cqcet.vip/](https://note.cqcet.vip/) ｜ 索引数据：[data/articles.json](./data/articles.json)",
        "",
        "纯静态、零构建的个人技术文档与文章归档仓库，按分类维护文章目录与本地图文资源。",
        "",
        "## 目录",
        "",
    ]

    groups: dict[str, list[dict[str, Any]]] = {}
    for a in articles:
        groups.setdefault(a["category"], []).append(a)

    for cat, items in groups.items():
        lines.append(f"### {cat}")
        lines.append("")
        lines.append("| 文章标题 | 仓库路径 | 作者 | 日期 | 简介 |")
        lines.append("| :--- | :--- | :--- | :--- | :--- |")
        for item in items:
            live_url = f"https://note.cqcet.vip/articles/{item['id']}/index.html"
            src_path = item["sourcePath"].lstrip("./")
            summary = item["summary"].replace("|", "\\|")
            author = (item.get("author") or "-").replace("|", "\\|")
            lines.append(
                f"| [{item['title']}]({live_url}) | [{src_path}](./{src_path}) | {author} | {item['date']} | {summary} |"
            )
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    if not POSTS_DIR.exists():
        raise SystemExit(f"Missing posts directory: {POSTS_DIR}")

    md_files = sorted(POSTS_DIR.rglob("index.md"))
    articles: list[dict[str, Any]] = []

    for md_path in md_files:
        raw = md_path.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(raw)
        slug = str(meta.get("id") or md_path.parent.name).strip().lower()
        assert slug == slug.lower() and re.fullmatch(r"[a-z0-9_-]+", slug), f"Invalid lowercase slug: {slug}"

        bundle_rel_dir = md_path.parent.relative_to(POSTS_DIR).as_posix()
        content_html, toc = render_markdown(body, bundle_rel_dir)
        out_dir = ARTICLES_DIR / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(render_article_page(meta, content_html, toc), encoding="utf-8")

        articles.append(
            {
                "id": slug,
                "title": str(meta.get("title", slug)),
                "category": str(meta.get("category", "技术文档")),
                "tags": meta.get("tags") or [],
                "author": str(meta.get("author", "")),
                "date": str(meta.get("date", "")),
                "readTime": str(meta.get("readTime", "")),
                "summary": str(meta.get("summary", "")),
                "url": f"./articles/{slug}/index.html",
                "sourcePath": f"./posts/{bundle_rel_dir}/index.md",
            }
        )

    articles.sort(key=lambda x: (x.get("date", ""), x["id"]), reverse=True)
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(articles, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    README_FILE.write_text(build_readme(articles), encoding="utf-8")
    print(f"Built {len(articles)} article(s): {[a['id'] for a in articles]}")


if __name__ == "__main__":
    main()
