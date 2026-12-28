# -*- coding: utf-8 -*-
"""构建《深入浅出服务器内存条》GitHub Pages 静态网页版与打印版 HTML。

用法：python build_site.py
输出：仓库根目录下的 index.html / chapters/ / assets/ / _print.html；
      PDF 位于 pdf/server-memory-in-depth.pdf（由 Chrome 打印 _print.html 生成）。
"""
import html
import os
import re
from datetime import datetime, timedelta, timezone
import markdown

ROOT = os.path.dirname(os.path.abspath(__file__))
DOCS = ROOT
CHAP_DIR = os.path.join(ROOT, "chapters")
ASSET_DIR = os.path.join(ROOT, "assets")
PDF_DIR = os.path.join(ROOT, "pdf")
PDF_NAME = "server-memory-in-depth.pdf"
PDF_REL = "pdf/" + PDF_NAME


def _pdf_pages():
    """读取现有全书 PDF 页数，用于下载按钮标注；不可用时不显示页数。"""
    path = os.path.join(ROOT, PDF_REL)
    if not os.path.exists(path):
        return None
    try:
        from pypdf import PdfReader
        return len(PdfReader(path).pages)
    except Exception:
        return None


PDF_PAGES = _pdf_pages()
PDF_PAGES_LABEL = f"（{PDF_PAGES} 页）" if PDF_PAGES else ""

BEIJING_TZ = timezone(timedelta(hours=8))


def last_updated():
    """最新更新时间：北京时间，年月日 + 24 小时制时分。"""
    return datetime.now(BEIJING_TZ).strftime("%Y年%m月%d日 %H:%M")

GROUPS = [
    ("第一篇　产品与市场篇", [
        ("ch01", "第1章　服务器内存综述", "第1章-服务器内存综述.md"),
        ("ch02", "第2章　产品形态与分类", "第2章-产品形态与分类.md"),
    ]),
    ("第二篇　核心技术篇", [
        ("ch03", "第3章　DRAM 颗粒原理", "第3章-DRAM颗粒原理.md"),
        ("ch04", "第4章　内存模组硬件解剖", "第4章-内存模组硬件解剖.md"),
        ("ch05", "第5章　ECC 与 RAS 体系", "第5章-ECC与RAS体系.md"),
    ]),
    ("第三篇　系统与架构篇", [
        ("ch06", "第6章　服务器内存子系统架构", "第6章-服务器内存子系统架构.md"),
        ("ch07", "第7章　HBM 与 AI 服务器内存", "第7章-HBM与AI服务器内存.md"),
        ("ch08", "第8章　CXL 与内存解耦", "第8章-CXL与内存解耦.md"),
    ]),
    ("第四篇　测试与实践篇", [
        ("ch09", "第9章　选型与配置", "第9章-选型与配置.md"),
        ("ch10", "第10章　性能测试与基准", "第10章-性能测试与基准.md"),
        ("ch11", "第11章　故障诊断与运维", "第11章-故障诊断与运维.md"),
        ("ch12", "第12章　动手实验", "第12章-动手实验.md"),
    ]),
    ("第五篇　扩展篇", [
        ("ch13", "第13章　持久化内存与新兴方向", "第13章-持久化内存与新兴方向.md"),
        ("ch14", "第14章　案例集", "第14章-案例集.md"),
    ]),
    ("附录", [
        ("appendix", "附录A～E　术语表与速查资料", "附录-术语表与速查资料.md"),
    ]),
]

FLAT = [(sid, title, fname) for _, items in GROUPS for sid, title, fname in items]
MD_TO_HTML = {fname[:-3]: f"chapters/{sid}.html" for sid, _, fname in FLAT}
MD_TO_HTML.update({
    "README": "index.html",
    "SUMMARY": "chapters/toc.html",
    "深入浅出服务器内存-目录与主要内容": "chapters/outline.html",
})

EXTRA_PAGES = [
    ("toc", "全书目录", "SUMMARY.md"),
    ("outline", "目录与主要内容", "深入浅出服务器内存-目录与主要内容.md"),
]


def book_stats():
    """从书稿与 PDF 实时统计状态行所需数据，避免数字过期。"""
    texts = [(sid, title, read_md(fname)) for sid, title, fname in FLAT]
    chapters = sum(1 for _, _, t in texts if t.lstrip().startswith("# 第"))
    chars = sum(len(t) for _, _, t in texts)
    mermaid = sum(len(re.findall(r"^```mermaid", t, re.M)) for _, _, t in texts)
    return {
        "chapters": chapters,
        "chars_wan": f"{round(chars / 10000)}",
        "mermaid": mermaid,
        "pdf_pages": PDF_PAGES or 0,
    }


def sync_readme_stats(stats):
    """同步 README 的当前状态行与 PDF 页数标注。"""
    path = os.path.join(ROOT, "README.md")
    s = open(path, encoding="utf-8").read()
    status = (
        f"**当前状态**：全书初版尚未完成，补充修订中。"
        f"目前共{stats['chapters']} 章 + 附录 A～E，"
        f"约{stats['chars_wan']}万字符、{stats['mermaid']} 张 Mermaid 图，"
        f"PDF{stats['pdf_pages']}页。"
    )
    s2 = re.sub(r"^\*\*当前状态\*\*：.*$", status, s, count=1, flags=re.M)
    if stats["pdf_pages"]:
        s2 = re.sub(
            r"点击下载全书 PDF（\d+ 页）",
            f"点击下载全书 PDF（{stats['pdf_pages']} 页）",
            s2,
        )
    if s2 != s:
        with open(path, "w", encoding="utf-8") as f:
            f.write(s2)


def read_md(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


def chapter_sections(fname):
    """提取章内二级标题（即目录第三级：节）。"""
    return re.findall(r"^## (.+)$", read_md(fname), re.M)


def gh_anchor(text, sep="-"):
    """生成 GitHub Markdown 标题锚点，用于 SUMMARY.md 与网页目录的节级跳转。"""
    s = text.strip().lower()
    s = re.sub(r"[^\w\u4e00-\u9fff\- ]", "", s, flags=re.UNICODE)
    return s.replace(" ", sep)


def section_label(text):
    """从节标题提取右侧编号（如 1.1 / 附录A），无编号时留空。"""
    m = re.match(r"^(\d+(?:\.\d+)*|附录[A-Z])\b", text)
    return m.group(1) if m else ""


def sync_summary():
    """从书稿自动生成三级目录 SUMMARY.md，保证网页、GitHub 与 PDF 目录层级一致。"""
    lines = [
        "# 深入浅出服务器内存条",
        "",
        "> 从 DRAM 颗粒到数据中心：原理、架构、选型与实战",
        "",
        "## 前言",
        "",
        "- [全书目录与主要内容](深入浅出服务器内存-目录与主要内容.md)",
        "",
    ]
    for gname, items in GROUPS:
        lines += [f"## {gname}", ""]
        for _, title, fname in items:
            lines.append(f"- [{title}]({fname})")
            for sec in chapter_sections(fname):
                lines.append(f"  - [{sec}]({fname}#{gh_anchor(sec)})")
            lines.append("")
    lines += [
        "---",
        "",
        f"> 在线阅读：[网页版全书](https://ningwg.github.io/server-memory-in-depth/)　｜　一键下载：[全书 PDF（{PDF_PAGES} 页）](https://ningwg.github.io/server-memory-in-depth/pdf/server-memory-in-depth.pdf)",
        "> 本文图表使用 Mermaid 编写，GitHub / GitBook 可直接渲染；发布公众号时导出为静态图片。",
        "> 文中数据均来自公开标准、厂商资料与公开技术文献，具体产品规格以官方最新文档与平台 QVL 为准。",
        "",
    ]
    path = os.path.join(ROOT, "SUMMARY.md")
    content = "\n".join(lines)
    if read_md("SUMMARY.md") != content:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)


def readme_section(title):
    """从 README.md 提取指定二级标题下的正文，供 PDF 前言复用，避免两处维护。"""
    text = read_md("README.md")
    m = re.search(
        r"^## " + re.escape(title) + r"\s*\n(.*?)(?=^---\s*$|^## |\Z)",
        text, re.M | re.S,
    )
    return m.group(1).strip() if m else ""


def render_md(text, in_chapters=False, asset_prefix=""):
    def repl(m):
        target = MD_TO_HTML.get(m.group(1), m.group(1) + ".html")
        if in_chapters and target.startswith("chapters/"):
            target = target[len("chapters/"):]
        return "](" + target + (m.group(2) or "") + ")"

    text = re.sub(r"\]\(([^)]+)\.md(#[^)]*)?\)", repl, text)
    if asset_prefix:
        text = re.sub(r"(!\[[^\]]*\]\()assets/", r"\1" + asset_prefix + "assets/", text)
        text = re.sub(r"(<img\b[^>]*\bsrc=\")assets/", r"\1" + asset_prefix + "assets/", text)
    body = markdown.markdown(
        text,
        extensions=["tables", "fenced_code", "toc", "sane_lists", "attr_list"],
        extension_configs={"toc": {"slugify": gh_anchor}},
        output_format="html5",
    )
    body = re.sub(
        r"<pre><code class=\"language-mermaid\">(.*?)</code></pre>",
        lambda m: '<div class="mermaid">' + html.unescape(m.group(1)) + "</div>",
        body,
        flags=re.S,
    )
    return body


def sidebar(active_sid, root_prefix=""):
    """root_prefix: 从当前页面到仓库根目录的相对路径；chap_prefix: 到 chapters/ 的路径。"""
    chap_prefix = "chapters/" if root_prefix == "" else ""
    root = lambda p: root_prefix + p
    chap = lambda p: chap_prefix + p
    parts = ['<nav class="side" aria-label="章节导航">']
    parts.append(f'<a class="side-brand" href="{root("index.html")}"><span class="brand-mark">记</span><span>深入浅出服务器内存条</span></a>')
    parts.append('<div class="side-links">')
    parts.append(f'<a class="side-top{" active" if active_sid == "index" else ""}" href="{root("index.html")}">首页 · 简介</a>')
    parts.append(f'<a class="side-top{" active" if active_sid == "toc" else ""}" href="{chap("toc.html")}">全书目录</a>')
    parts.append(f'<a class="side-top{" active" if active_sid == "outline" else ""}" href="{chap("outline.html")}">节级大纲</a>')
    for gname, items in GROUPS:
        parts.append(f'<div class="side-group">{html.escape(gname)}</div>')
        for sid, title, _ in items:
            parts.append(f'<a class="side-item{" active" if sid == active_sid else ""}" href="{chap(sid + ".html")}">{html.escape(title)}</a>')
    parts.append("</div>")
    parts.append(f'<a class="side-pdf" href="{root(PDF_REL)}" download>下载全书 PDF{PDF_PAGES_LABEL}</a>')
    parts.append("</nav>")
    return "\n".join(parts)


def page_html(title, body, active_sid, depth=1, hero_html=""):
    root_prefix = "../" if depth == 1 else ""
    nav = sidebar(active_sid, root_prefix)
    prefix = root_prefix
    hero_block = f'<div class="hero-shell">\n{hero_html}\n</div>\n' if hero_html else ""
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · 深入浅出服务器内存条</title>
<link rel="stylesheet" href="{prefix}assets/style.css">
</head>
<body>
<div class="mobile-bar">
  <button class="nav-toggle" type="button" aria-label="打开章节目录" aria-expanded="false"><span aria-hidden="true">☰</span> 目录</button>
  <a class="mobile-brand" href="{prefix}index.html">深入浅出服务器内存条</a>
  <a class="mobile-pdf" href="{prefix}{PDF_REL}" download>PDF</a>
</div>
<div class="nav-mask" aria-hidden="true"></div>
<div class="layout">
{nav}
<main class="content">
<div class="topbar">
  <span class="crumb">公众号「存储观察员」连载 · GitHub 开源书稿</span>
  <div class="topbar-actions">
    <a class="btn-pdf" href="{prefix}{PDF_REL}" download>下载 PDF{PDF_PAGES_LABEL}</a>
    <a class="btn-gh" href="https://github.com/ningwg/server-memory-in-depth" target="_blank" rel="noopener">GitHub</a>
  </div>
</div>
{hero_block}<article class="markdown-body">
{body}
</article>
<footer class="footer">
  <span>深入浅出服务器内存条 · 公众号「存储观察员」连载 · 以 CC BY-NC-SA 4.0 发布</span>
  <a href="https://github.com/ningwg/server-memory-in-depth" target="_blank" rel="noopener">仓库地址</a>
</footer>
</main>
</div>
<script src="{prefix}assets/mermaid.min.js"></script>
<script>
if (window.mermaid) {{
  mermaid.initialize({{ startOnLoad: true, theme: 'neutral', securityLevel: 'loose',
    flowchart: {{ htmlLabels: true, useMaxWidth: true }} }});
}}
(function () {{
  var btn = document.querySelector('.nav-toggle');
  var mask = document.querySelector('.nav-mask');
  function closeNav() {{
    document.body.classList.remove('nav-open');
    if (btn) btn.setAttribute('aria-expanded', 'false');
  }}
  if (btn) {{
    btn.addEventListener('click', function () {{
      var open = document.body.classList.toggle('nav-open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    }});
  }}
  if (mask) mask.addEventListener('click', closeNav);
  document.querySelectorAll('.side a').forEach(function (a) {{ a.addEventListener('click', closeNav); }});
  document.addEventListener('keydown', function (e) {{ if (e.key === 'Escape') closeNav(); }});
}})();
</script>
</body>
</html>
"""


def prev_next(sid):
    idx = [x[0] for x in FLAT].index(sid)
    prev = FLAT[idx - 1] if idx > 0 else None
    nxt = FLAT[idx + 1] if idx < len(FLAT) - 1 else None
    parts = ['<div class="pager">']
    if prev:
        parts.append(f'<a class="pager-link" href="{prev[0]}.html">← {html.escape(prev[1])}</a>')
    else:
        parts.append("<span></span>")
    if nxt:
        parts.append(f'<a class="pager-link next" href="{nxt[0]}.html">{html.escape(nxt[1])} →</a>')
    parts.append("</div>")
    return "\n".join(parts)


def build_site():
    os.makedirs(CHAP_DIR, exist_ok=True)
    os.makedirs(ASSET_DIR, exist_ok=True)
    os.makedirs(PDF_DIR, exist_ok=True)

    stats = book_stats()
    sync_readme_stats(stats)
    sync_summary()

    # 首页：README 渲染 + 醒目的下载入口
    readme_body = render_md(read_md("README.md"))
    hero = f"""<div class="hero">
  <div class="hero-main">
    <div class="hero-tag">公众号「存储观察员」连载 · 书稿修订中</div>
    <h1>深入浅出服务器内存条</h1>
    <p>从 DRAM 颗粒到数据中心：原理、架构、选型与实战</p>
    <div class="hero-actions">
      <a class="hero-btn primary" href="chapters/ch01.html">开始阅读</a>
      <a class="hero-btn" href="{PDF_REL}" download>一键下载全书 PDF{PDF_PAGES_LABEL}</a>
      <a class="hero-btn ghost" href="https://github.com/ningwg/server-memory-in-depth" target="_blank" rel="noopener">查看 GitHub 仓库</a>
    </div>
    <div class="hero-meta">{stats['chapters']} 章 + 附录 A～E · 约{stats['chars_wan']}万字符 · {stats['mermaid']} 张原理图 · PDF{stats['pdf_pages']}页 · 可离线阅读</div>
    <div class="hero-updated">最新更新时间：{last_updated()}</div>
  </div>
  <div class="hero-qr">
    <img src="assets/wechat-qrcode.jpg" alt="公众号二维码">
    <div>微信公众号：存储观察员</div>
  </div>
</div>
"""
    with open(os.path.join(DOCS, "index.html"), "w", encoding="utf-8") as f:
        f.write(page_html("深入浅出服务器内存条", readme_body, "index", depth=0, hero_html=hero))

    # 目录页与节级大纲
    for sid, title, fname in EXTRA_PAGES:
        body = render_md(read_md(fname), in_chapters=True, asset_prefix="../")
        with open(os.path.join(CHAP_DIR, f"{sid}.html"), "w", encoding="utf-8") as f:
            f.write(page_html(title, body, sid))

    # 全部章节
    print_html_parts = []
    for sid, title, fname in FLAT:
        raw = read_md(fname)
        body = render_md(raw, asset_prefix="../")
        with open(os.path.join(CHAP_DIR, f"{sid}.html"), "w", encoding="utf-8") as f:
            f.write(page_html(title, body + prev_next(sid), sid))
        print_html_parts.append(f'<section class="print-chapter" id="{sid}">{render_md(raw)}</section>')

    # 打印版：封面 + 目录 + 前言（与 README 同步）+ 全部章节
    toc_items = [
        '<div class="ptoc-group">前言</div>',
        '<div class="ptoc-item"><span>为什么写这本书</span><span class="dots"></span><span>序</span></div>',
        '<div class="ptoc-item"><span>如何支持作者</span><span class="dots"></span><span>序</span></div>',
    ]
    for gname, items in GROUPS:
        toc_items.append(f'<div class="ptoc-group">{html.escape(gname)}</div>')
        for sid, title, fname in items:
            toc_items.append(f'<div class="ptoc-item"><span>{html.escape(title)}</span><span class="dots"></span><span>{sid.upper()}</span></div>')
            for sec in chapter_sections(fname):
                label = section_label(sec)
                toc_items.append(
                    f'<div class="ptoc-sub"><span>{html.escape(sec)}</span>'
                    f'<span class="dots"></span><span>{html.escape(label)}</span></div>'
                )

    preface = "".join(
        f'<section class="print-preface-block"><h1>{html.escape(t)}</h1>'
        f'{render_md(readme_section(t))}</section>'
        for t in ("为什么写这本书", "如何支持作者")
    )

    cover = """<div class="cover">
  <div class="cover-kicker">公众号「存储观察员」连载 · 书稿修订中</div>
  <h1>深入浅出服务器内存条</h1>
  <div class="cover-sub">从 DRAM 颗粒到数据中心：原理、架构、选型与实战</div>
  <img class="cover-image" src="assets/ebook-cover.jpg" alt="手持服务器内存条">
  <div class="cover-line"></div>
  <div class="cover-note">从颗粒到系统，从原理到实战</div>
  <div class="cover-meta">全书 14 章 + 附录 A～E<br>公众号「存储观察员」连载汇编<br>https://github.com/ningwg/server-memory-in-depth</div>
</div>
<div class="ptoc">
  <h2>目　录</h2>
  <div class="ptoc-intro">本书在公众号「存储观察员」以连载形式发表，现汇编为 PDF 便于离线阅读与打印。图表使用 Mermaid 绘制，GitHub 仓库中可查看可编辑源文件。</div>
  """ + "\n".join(toc_items) + """
</div>
<div class="print-preface">
  """ + preface + """
</div>
"""
    print_doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>深入浅出服务器内存条 · 全书 PDF</title>
<link rel="stylesheet" href="assets/print.css">
</head>
<body>
{cover}
<main class="print-body">
{''.join(print_html_parts)}
</main>
<script src="assets/mermaid.min.js"></script>
<script>
mermaid.initialize({{ startOnLoad: true, theme: 'neutral', securityLevel: 'loose',
  flowchart: {{ htmlLabels: true, useMaxWidth: true }} }});
</script>
</body>
</html>
"""
    with open(os.path.join(DOCS, "_print.html"), "w", encoding="utf-8") as f:
        f.write(print_doc)
    print("站点生成完成：", len(FLAT) + 3, "个页面 + 打印版 _print.html")


def build_css():
    os.makedirs(ASSET_DIR, exist_ok=True)
    style = """/* 深入浅出服务器内存条 · 网页版样式 */
:root {
  --bg: #ffffff; --surface: #f7f8fa; --ink: #1f2329; --muted: #646a73;
  --line: #e5e6eb; --brand: #1f6feb; --brand-soft: #eaf2ff; --code-bg: #f5f6f8;
}
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: var(--surface); color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
  font-size: 16px; line-height: 1.75; }
a { color: var(--brand); text-decoration: none; }
a:hover { text-decoration: underline; }
.layout { display: flex; min-height: 100vh; }
.side { width: 268px; flex: 0 0 268px; background: var(--bg); border-right: 1px solid var(--line);
  position: sticky; top: 0; height: 100vh; overflow-y: auto; padding: 20px 14px; display: flex; flex-direction: column; }
.side-brand { display: flex; align-items: center; gap: 10px; font-weight: 600; font-size: 15px;
  color: var(--ink); padding: 4px 8px 18px; border-bottom: 1px solid var(--line); }
.side-brand:hover { text-decoration: none; }
.brand-mark { display: inline-flex; align-items: center; justify-content: center; width: 28px; height: 28px;
  border-radius: 7px; background: var(--brand); color: #fff; font-size: 14px; flex: 0 0 28px; }
.side-links { flex: 1; padding-top: 12px; }
.side-group { font-size: 12px; color: var(--muted); font-weight: 600; letter-spacing: .04em;
  margin: 18px 8px 6px; }
.side-top, .side-item { display: block; padding: 6px 10px; border-radius: 6px; color: var(--ink); font-size: 13.5px; }
.side-top:hover, .side-item:hover { background: var(--surface); text-decoration: none; }
.side-item.active, .side-top.active { background: var(--brand-soft); color: var(--brand); font-weight: 600; }
.side-pdf { display: block; text-align: center; margin-top: 14px; padding: 9px 10px; border-radius: 8px;
  background: var(--brand); color: #fff; font-size: 13.5px; font-weight: 600; }
.side-pdf:hover { text-decoration: none; opacity: .92; }
.content { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.topbar { position: sticky; top: 0; z-index: 5; background: rgba(255,255,255,.92); backdrop-filter: blur(6px);
  border-bottom: 1px solid var(--line); padding: 10px 36px; display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.crumb { font-size: 12.5px; color: var(--muted); }
.topbar-actions { display: flex; gap: 8px; }
.btn-pdf, .btn-gh { font-size: 12.5px; padding: 5px 12px; border-radius: 6px; border: 1px solid var(--line); }
.btn-pdf { background: var(--brand); border-color: var(--brand); color: #fff; font-weight: 600; }
.btn-gh { background: var(--bg); color: var(--ink); }
.btn-pdf:hover, .btn-gh:hover { text-decoration: none; opacity: .9; }
.markdown-body { max-width: 760px; margin: 0 auto; padding: 36px 44px 48px; background: var(--bg);
  flex: 1; width: 100%; }
.markdown-body > :first-child { margin-top: 0; }
.hero-shell { max-width: 1020px; margin: 0 auto; padding: 30px 44px 0; }
.hero-shell + .markdown-body { padding-top: 24px; }
.hero { background: linear-gradient(135deg, #0d3b8e, #1f6feb); color: #fff; border-radius: 14px;
  padding: 34px 36px; margin-bottom: 0; display: flex; align-items: flex-end; justify-content: space-between; gap: 24px; }
.hero-main { flex: 1; min-width: 0; }
.hero-qr { flex: 0 0 auto; width: 146px; background: #fff; border-radius: 10px; padding: 8px 8px 7px;
  text-align: center; color: #33435c; box-shadow: 0 4px 14px rgba(0, 0, 0, .14); }
.hero-qr img { display: block; width: 118px; height: 118px; object-fit: contain; margin: 0 auto; }
.hero-qr div { font-size: 10.5px; line-height: 1.35; margin-top: 5px; white-space: nowrap; }
.hero-tag { font-size: 12px; opacity: .85; letter-spacing: .06em; }
.hero h1 { color: #fff; font-size: 30px; margin: 10px 0 6px; border: 0; padding: 0; }
.hero p { opacity: .92; margin: 0 0 20px; font-size: 15px; }
.hero-actions { display: flex; flex-wrap: nowrap; gap: 8px; }
.hero-btn { padding: 8px 14px; border-radius: 8px; border: 1px solid rgba(255,255,255,.45);
  color: #fff; font-size: 14px; font-weight: 500; white-space: nowrap; }
.hero-btn.primary { background: #fff; color: #0d3b8e; border-color: #fff; font-weight: 600; }
.hero-btn.ghost { background: rgba(255,255,255,.1); }
.hero-btn:hover { text-decoration: none; opacity: .92; }
.hero-meta { margin-top: 18px; font-size: 12.5px; opacity: .8; }
.hero-updated { margin-top: 6px; font-size: 12.5px; opacity: .75; }
.markdown-body h1 { font-size: 28px; border-bottom: 1px solid var(--line); padding-bottom: 10px; margin: 34px 0 20px; line-height: 1.4; }
.markdown-body h2 { font-size: 23px; margin: 36px 0 16px; padding-bottom: 6px; border-bottom: 1px solid var(--line); line-height: 1.4; }
.markdown-body h3 { font-size: 19px; margin: 28px 0 12px; line-height: 1.45; }
.markdown-body h4 { font-size: 16.5px; margin: 22px 0 8px; }
.markdown-body p { margin: 0 0 16px; }
.markdown-body ul, .markdown-body ol { padding-left: 26px; margin: 0 0 18px; }
.markdown-body li { margin: 5px 0; }
.markdown-body ul ul { padding-left: 22px; margin: 4px 0 10px; font-size: 13.5px; }
.markdown-body ul ul li { margin: 2px 0; }
.markdown-body blockquote { margin: 18px 0; padding: 10px 18px; border-left: 3px solid var(--brand);
  background: var(--brand-soft); color: #33435c; border-radius: 0 6px 6px 0; }
.markdown-body blockquote p:last-child { margin-bottom: 0; }
.markdown-body code { background: var(--code-bg); padding: 2px 5px; border-radius: 4px;
  font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 14px; }
.markdown-body pre { background: var(--code-bg); border: 1px solid var(--line); border-radius: 8px;
  padding: 14px 16px; overflow-x: auto; line-height: 1.65; }
.markdown-body pre code { background: none; padding: 0; font-size: 13.5px; }
.markdown-body table { border-collapse: collapse; width: 100%; margin: 20px 0; font-size: 14.5px; display: block; overflow-x: auto; }
.markdown-body th, .markdown-body td { border: 1px solid var(--line); padding: 9px 13px; text-align: left; }
.markdown-body th { background: var(--surface); font-weight: 600; }
.markdown-body hr { border: 0; border-top: 1px solid var(--line); margin: 30px 0; }
.mermaid { margin: 22px 0; text-align: center; background: var(--bg); border: 1px solid var(--line);
  border-radius: 8px; padding: 14px; overflow-x: auto; }
.mermaid svg { max-width: 100%; height: auto; }
.book-figure { margin: 22px 0; text-align: center; }
.book-figure img { max-width: 100%; height: auto; border: 1px solid var(--line);
  border-radius: 8px; display: block; margin: 0 auto; }
.book-figure figcaption { margin-top: 8px; font-size: 13.5px; color: var(--muted); line-height: 1.65; }
.pager { display: flex; justify-content: space-between; gap: 16px; margin-top: 40px;
  padding-top: 18px; border-top: 1px solid var(--line); font-size: 14.5px; }
.pager-link { padding: 8px 14px; border: 1px solid var(--line); border-radius: 8px; background: var(--surface); }
.pager-link.next { background: var(--brand-soft); border-color: #cfe0ff; }
.footer { border-top: 1px solid var(--line); padding: 18px 36px; font-size: 12px; color: var(--muted);
  display: flex; justify-content: space-between; gap: 12px; background: var(--bg); }
.mobile-bar, .nav-mask { display: none; }
@media (min-width: 961px) and (max-width: 1240px) {
  .hero-shell { padding: 26px 24px 0; }
  .hero { padding: 26px 24px; gap: 16px; }
  .hero-qr { width: 128px; padding: 6px; }
  .hero-qr img { width: 102px; height: 102px; }
  .hero-actions { gap: 6px; }
  .hero-btn { padding: 8px 10px; font-size: 12.5px; }
}
@media (max-width: 960px) {
  .hero-shell { padding: 20px 16px 0; }
  .hero-shell + .markdown-body { padding-top: 18px; }
  .hero { padding: 24px 22px; gap: 16px; }
  .hero-qr { width: 128px; padding: 6px; }
  .hero-qr img { width: 102px; height: 102px; }
  .hero-actions { gap: 6px; }
  .hero-btn { padding: 7px 9px; font-size: 12px; }
  .mobile-bar { display: flex; position: sticky; top: 0; z-index: 30; align-items: center; gap: 10px;
    height: 50px; padding: 0 12px; background: var(--brand); color: #fff; }
  .nav-toggle { appearance: none; border: 0; background: rgba(255,255,255,.18); color: #fff;
    border-radius: 7px; padding: 7px 11px; font-size: 13px; font-weight: 600; cursor: pointer; white-space: nowrap; }
  .nav-toggle:active { background: rgba(255,255,255,.3); }
  .mobile-brand { flex: 1; min-width: 0; color: #fff; font-size: 14px; font-weight: 600;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .mobile-brand:hover { text-decoration: none; }
  .mobile-pdf { flex: 0 0 auto; color: #fff; font-size: 12.5px; font-weight: 600;
    border: 1px solid rgba(255,255,255,.55); border-radius: 7px; padding: 5px 9px; }
  .mobile-pdf:hover { text-decoration: none; }
  .nav-mask { display: none; position: fixed; inset: 0; z-index: 38; background: rgba(15, 23, 42, .45); }
  body.nav-open .nav-mask { display: block; }
  .layout { flex-direction: column; }
  .side { position: fixed; z-index: 40; top: 0; left: 0; bottom: 0; width: min(84vw, 300px);
    height: 100vh; border-right: 1px solid var(--line); border-bottom: 0;
    padding: 18px 14px calc(18px + env(safe-area-inset-bottom));
    transform: translateX(-102%); transition: transform .22s ease; box-shadow: 4px 0 24px rgba(0, 0, 0, .12); }
  body.nav-open .side { transform: translateX(0); }
  .side-links { max-height: none; overflow-y: auto; padding-bottom: 10px; }
  .side-pdf { margin-top: 10px; }
  .topbar { display: none; }
  .markdown-body { padding: 20px 16px 32px; }
  .footer { padding: 16px; flex-direction: column; gap: 6px; }
}
@media (max-width: 720px) {
  .hero { flex-direction: column; align-items: stretch; padding: 22px 18px; margin-bottom: 0;
    gap: 18px; border-radius: 12px; }
  .hero-tag { font-size: 11px; }
  .hero h1 { font-size: 23px; line-height: 1.35; margin: 8px 0 6px; }
  .hero p { font-size: 13.5px; margin-bottom: 16px; }
  .hero-actions { flex-direction: column; gap: 8px; }
  .hero-btn { display: block; text-align: center; padding: 10px 14px; font-size: 14px; }
  .hero-meta { margin-top: 14px; font-size: 12px; line-height: 1.65; }
  .hero-updated { margin-top: 4px; font-size: 12px; }
  .hero-qr { align-self: center; margin: 0 auto; width: 130px; padding: 7px 7px 6px; }
  .hero-qr img { width: 104px; height: 104px; }
  .hero-qr div { font-size: 10px; white-space: normal; }
  .markdown-body h1 { font-size: 23px; margin: 26px 0 14px; }
  .markdown-body h2 { font-size: 19px; margin: 26px 0 12px; }
  .markdown-body h3 { font-size: 17px; }
  .markdown-body h4 { font-size: 16px; }
  .markdown-body p, .markdown-body li { overflow-wrap: anywhere; }
  .markdown-body p img { max-width: 180px; height: auto; }
  .markdown-body table { -webkit-overflow-scrolling: touch; font-size: 13.5px; }
  .markdown-body th, .markdown-body td { padding: 7px 10px; min-width: 88px; }
  .mermaid { padding: 10px 6px; overflow-x: auto; -webkit-overflow-scrolling: touch; }
  .mermaid svg { min-width: 460px; max-width: none; }
  .mermaid::after { content: "左右滑动查看完整图"; display: block; font-size: 11px;
    color: var(--muted); text-align: center; margin-top: 4px; }
  .book-figure figcaption { font-size: 13px; }
  .pager { flex-direction: column; gap: 10px; }
  .pager-link { text-align: center; }
}
"""
    with open(os.path.join(ASSET_DIR, "style.css"), "w", encoding="utf-8") as f:
        f.write(style)

    printer = """/* 全书 PDF 打印样式 · 正文小四 12pt / 1.7 倍行距，版心 166mm（每行约 38 字） */
@page { size: A4; margin: 20mm 22mm 22mm 22mm;
  @bottom-center { content: counter(page); font-family: "Noto Sans CJK SC", "Microsoft YaHei", sans-serif;
    font-size: 9.5pt; color: #646a73; }
}
@page cover { @bottom-center { content: none; } }
* { box-sizing: border-box; }
body { margin: 0; color: #1f2329; font-family: "Noto Sans CJK SC", "Microsoft YaHei", "PingFang SC", "Segoe UI", sans-serif;
  font-size: 12pt; line-height: 1.7; }
a { color: #1f6feb; text-decoration: none; }
.cover { page: cover; height: 255mm; display: flex; flex-direction: column; justify-content: center; align-items: center;
  text-align: center; page-break-after: always; }
.cover-kicker { font-size: 12pt; color: #1f6feb; letter-spacing: .12em; margin-bottom: 24px; }
.cover h1 { font-size: 34pt; margin: 0 0 14px; font-weight: 600; }
.cover-sub { font-size: 15.5pt; color: #4b5563; margin-bottom: 24px; }
.cover-image { display: block; width: 146mm; height: 66mm; object-fit: cover; object-position: center;
  border-radius: 5mm; margin: 0 auto 24px; box-shadow: 0 3mm 8mm rgba(31, 41, 55, .16); }
.cover-line { width: 70mm; height: 3px; background: #1f6feb; margin-bottom: 22px; }
.cover-note { font-size: 11.5pt; color: #646a73; margin-bottom: 60px; }
.cover-meta { font-size: 11pt; color: #646a73; line-height: 2; }
.ptoc { page-break-after: always; }
.ptoc h2 { font-size: 20pt; text-align: center; border: 0; margin: 0 0 14px; }
.ptoc-intro { font-size: 10.5pt; color: #646a73; border-bottom: 1px solid #e5e6eb; padding-bottom: 10px; margin-bottom: 12px; }
.ptoc-group { font-size: 12pt; font-weight: 600; color: #1f6feb; margin: 11px 0 4px; }
.ptoc-item { display: flex; align-items: baseline; font-size: 10.5pt; padding: 2.5px 0;
  page-break-inside: avoid; }
.ptoc-item .dots { flex: 1; border-bottom: 1px dotted #c9cdd4; margin: 0 8px; }
.ptoc-sub { display: flex; align-items: baseline; font-size: 9.2pt; color: #4b5563;
  padding: 1px 0 1px 7mm; line-height: 1.35; page-break-inside: avoid; }
.ptoc-sub .dots { flex: 1; min-width: 8mm; border-bottom: 1px dotted #dcdfe4; margin: 0 8px; }
.ptoc-sub span:last-child { font-size: 8.8pt; color: #8a9099; min-width: 7mm; text-align: right; }
.print-chapter { page-break-before: always; }
h1 { font-size: 22pt; border-bottom: 1.5px solid #1f6feb; padding-bottom: 8px; margin: 0 0 20px; line-height: 1.4; }
h2 { font-size: 16pt; border-bottom: 1px solid #e5e6eb; padding-bottom: 6px; margin: 24px 0 12px;
  page-break-after: avoid; }
h3 { font-size: 13.5pt; margin: 18px 0 8px; page-break-after: avoid; }
h4 { font-size: 12pt; font-weight: 600; margin: 14px 0 6px; page-break-after: avoid; }
p { margin: 0 0 10px; }
ul, ol { padding-left: 22px; margin: 0 0 12px; }
li { margin: 4px 0; }
blockquote { margin: 14px 0; padding: 8px 14px; border-left: 3px solid #1f6feb;
  background: #f2f6fd; color: #33435c; }
blockquote p:last-child { margin-bottom: 0; }
code { background: #f5f6f8; padding: 1px 4px; border-radius: 3px; font-family: Consolas, monospace; font-size: 10pt; }
pre { background: #f5f6f8; border: 1px solid #e5e6eb; border-radius: 6px; padding: 12px 14px;
  overflow-x: auto; white-space: pre-wrap; word-break: break-all; page-break-inside: avoid; }
pre code { background: none; padding: 0; font-size: 9.5pt; }
table { border-collapse: collapse; width: 100%; margin: 14px 0; font-size: 10pt; page-break-inside: avoid; }
th, td { border: 1px solid #d9dce1; padding: 6px 9px; text-align: left; }
th { background: #f2f4f7; font-weight: 600; }
hr { border: 0; border-top: 1px solid #e5e6eb; margin: 20px 0; }
.mermaid { margin: 14px 0; text-align: center; page-break-inside: avoid; }
.mermaid svg { max-width: 100%; height: auto; }
.book-figure { margin: 16px 0; text-align: center; page-break-inside: avoid; }
.book-figure img { max-width: 86%; height: auto; border: 1px solid #d9dce1;
  border-radius: 4px; display: block; margin: 0 auto; }
.book-figure figcaption { margin-top: 7px; font-size: 9.5pt; color: #646a73; line-height: 1.55; }
.print-preface { page-break-before: always; }
.print-preface-block { page-break-inside: avoid; }
.print-preface-block + .print-preface-block { margin-top: 14px; }
.print-preface h1 { font-size: 18pt; margin: 0 0 10px; }
.print-preface p { margin: 0 0 8px; }
.print-preface th, .print-preface td { padding: 4px 8px; }
.print-preface p img { display: block; max-width: 28mm; height: auto; margin: 8px auto 4px;
  border: 1px solid #d9dce1; border-radius: 4px; }
.print-preface p:has(img) + p { text-align: center; font-size: 10.5pt; color: #646a73; margin-top: 0; }
"""
    with open(os.path.join(ASSET_DIR, "print.css"), "w", encoding="utf-8") as f:
        f.write(printer)


if __name__ == "__main__":
    build_css()
    build_site()
