"""Build static GitHub Pages files from editorial entries (stdlib only)."""
import datetime
import html
import json
import re
import shutil
from pathlib import Path
from urllib.parse import urlencode, urlsplit

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs"
E = html.escape


def write(path, text):
    target = OUT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def page(title, intro, body, prefix="./", script=False):
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(intro)}">
<link rel="stylesheet" href="{prefix}styles.css">{"<script src='./filter.js' defer></script>" if script else ""}
</head><body><a class="skip" href="#main">跳到正文</a><header class="mast"><div class="shell mast-inner"><a class="brand" href="{prefix}"><span aria-hidden="true">↗</span> 开源热榜</a><nav aria-label="站点导航"><a href="{prefix}#archive">文章与标签</a><a href="https://github.com/shangqin/github-trending-analysis">GitHub ↗</a></nav></div></header>
<main id="main" class="shell">{body}</main>
<footer class="shell foot">开源热榜　·　中文源码导读　·　非 GitHub 官方站点</footer></body></html>
"""


def visual(p):
    steps = "".join(f"<li><span>0{i}</span><strong>{E(name)}</strong><small>{E(detail)}</small></li>" for i, (name, detail) in enumerate(p["diagram"], 1))
    return f"<figure class='process'><figcaption>一张图看懂 · 工作流程</figcaption><ol>{steps}</ol></figure>"


def article(p):
    tags = "".join(f"<a class='tag' href='../?{E(urlencode({'tag':t}))}#archive'>{E(t)}</a>" for t in p["tags"])
    sections = "".join(f'<section id="part-{i}"><h2>{i:02d}　{E(h)}</h2><p>{E(t)}</p></section>' for i, (h,t) in enumerate(p["sections"],1))
    toc = "".join(f'<li><a href="#part-{i}">{E(h)}</a></li>' for i, (h,_) in enumerate(p["sections"],1))
    sources = "".join(f'<li><a href="{E(url)}">{E(label)}</a></li>' for label,url in p["sources"])
    return page(p["title"]+" · 开源热榜",p["summary"],f"""<article class="reading">
<a class="back" href="../#archive">← 返回文章列表</a><header class="post-head"><p class="kicker">{E(p['date'])} / 源码拆解</p><h1>{E(p['title'])}</h1><p class="intro">{E(p['summary'])}</p><div class="tags">{tags}</div></header>
<aside class="snapshot"><a href="https://github.com/{E(p['repo'])}">{E(p['repo'])} ↗</a><br><a href="{E(p['trending'])}">GitHub Trending 日榜</a> · 榜单显示 +{p['starsToday']:,} stars today · 取样 {E(p['observed'])}。热度不代表质量。</aside>
{visual(p)}<details class="toc" open><summary>阅读路线</summary><ul>{toc}</ul></details>
{sections}<section class="sources"><h2>证据与延伸阅读</h2><ul>{sources}</ul><p>动手前请核对上游版本及文档；图为本文按公开资料绘制的概念图。</p></section>
</article>""","../")


def card(p):
    tags = "".join(f"<span class='tag'>{E(t)}</span>" for t in p["tags"])
    search = " ".join([p["repo"],p["title"],p["date"],p["summary"],*p["tags"],*(x for s in p["sections"] for x in s)])
    return f"""<article class="card" data-search="{E(search)}" data-tags="{E(json.dumps(p['tags'],ensure_ascii=False))}">
<div class="card-meta"><time datetime="{E(p['date'])}">{E(p['date'])}</time><span>+{p['starsToday']:,} 热度快照</span></div>
<p class="repo">{E(p['repo'])}</p><h3><a href="posts/{E(p['slug'])}.html">{E(p['title'])}</a></h3><p>{E(p['summary'])}</p><div class="tags">{tags}</div></article>"""


def home(posts):
    featured = posts[0]
    cards = "".join(map(card,posts))
    tags = sorted({t for p in posts for t in p["tags"]},key=str.casefold)
    buttons = "".join(f'<button type="button" aria-pressed="false" data-tag="{E(t)}">{E(t)}</button>' for t in tags)
    return page("开源热榜 · GitHub Trending 中文导读","每天选读 GitHub 热门项目。先懂用途，再看架构、源码和适用边界。",f"""
<section class="hero"><div class="hero-copy"><p class="kicker">THE OPEN SOURCE FIELD NOTES</p><h1>读懂 GitHub<br>热门项目<span>。</span></h1><p class="intro">不只看 Star。先看它解决什么问题，再跟着一张图读到架构和源码。</p><a class="cta" href="posts/{E(featured['slug'])}.html">读最新拆解 <span aria-hidden="true">↗</span></a></div>
<div class="feature"><p class="kicker">最新一期 / {E(featured['date'])}</p><p class="repo">{E(featured['repo'])}</p><h2><a href="posts/{E(featured['slug'])}.html">{E(featured['title'])}</a></h2>{visual(featured)}</div></section>
<section id="archive"><header class="archive-head"><div><p class="kicker">THE ARCHIVE</p><h2>搜项目，找专题</h2></div><p>选题来自 <a href="https://github.com/trending">GitHub Trending</a>，不是榜单转载。</p></header>
<div id="filter" hidden><label for="q">搜索文章</label><div class="search-row"><input type="search" id="q" placeholder="例如 GPU、SQLite、客服…" autocomplete="off"><button type="button" id="reset">清空</button></div><div class="filters" aria-label="按标签筛选"><button type="button" data-tag="" aria-pressed="true">全部</button>{buttons}</div></div>
<p id="count" aria-live="polite">共 {len(posts)} 篇</p><p id="empty" hidden>没有符合条件的文章。试试少输一个关键词，或换一个标签。</p>
<div class="cards">{cards}</div></section>""",script=True)


def main():
    posts = []
    seen = set()
    for f in sorted((ROOT / "content").glob("*.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        datetime.date.fromisoformat(p["date"])
        if f.name != f'{p["slug"]}.json' or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}",p["slug"]) or p["slug"] in seen:
            raise ValueError(f"invalid or repeated slug: {f.name}")
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", p["repo"], flags=re.ASCII):
            raise ValueError("invalid repo handle")
        if not isinstance(p["starsToday"],int) or p["starsToday"] < 0 or not p["tags"] or len(p["sources"]) < 2 or len(p["diagram"]) != 3 or len(p["sections"]) < 4:
            raise ValueError(f"missing editorial fields: {f.name}")
        for url in [p["trending"], *(u for _,u in p["sources"])]:
            q = urlsplit(url)
            if q.scheme != "https" or not q.hostname or q.username or q.password:
                raise ValueError(f"invalid source: {url}")
        seen.add(p["slug"])
        posts.append(p)
    posts.sort(key=lambda p: p["date"],reverse=True)
    if not posts:
        raise ValueError("Need at least one article")
    for p in posts:
        write('posts/'+p["slug"]+'.html',article(p))
    write('index.html',home(posts))
    write('.nojekyll','')
    for name in ['styles.css','filter.js']:
        shutil.copyfile(ROOT/'assets'/name,OUT/name)
    print(f"Generated {len(posts)} editorial pages")


if __name__ == '__main__':
    main()
