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


def mermaid_source(rows):
    labels=[str(n).replace('"',"”").replace("\n"," ") for n,_ in rows]
    tokens=[chr(65+i) for i in range(len(labels))]
    nodes=[f'  {key}["{name}"]' for key,name in zip(tokens,labels)]
    arrows=['  '+' --> '.join(tokens)]
    return E("\n".join(['flowchart TD',*nodes,*arrows]))


def flow_svg(rows, caption):
    """No network/script at read time. Static counterpart of the Mermaid source."""
    h=len(rows)*90-8
    shape=[]
    for i,(title,desc) in enumerate(rows):
        y=6+i*90
        if i:
            shape.append(f'<path d="M210 {y-32}v24m-5-6 5 6 5-6" fill="none" stroke="#568270" stroke-width="2.5"/>')
        shape.append(f'<rect x="24" y="{y}" width="372" height="58" rx="14" fill="#f9fcf5" stroke="#9ab2a1"/>'
                     f'<circle cx="58" cy="{y+29}" r="15" fill="#d3f37b"/>'
                     f'<text x="58" y="{y+34}" text-anchor="middle" font-size="13" fill="#214538">{i+1:02d}</text>'
                     f'<text x="85" y="{y+37}" font-size="21" font-weight="700" fill="#18372d">{E(title)}</text>')
    desc=E("；".join(f"{a}：{b}" for a,b in rows))
    return f'<svg class="mermaid-svg" viewBox="0 0 420 {h}" role="img" aria-label="{E(caption)}"><desc>{desc}</desc>{"".join(shape)}</svg>'


def mermaid_block(rows, caption):
    notes="".join(f'<li><strong>{E(a)}：</strong>{E(b)}</li>' for a,b in rows)
    return (flow_svg(rows,caption)+f'<ol class="flow-notes">{notes}</ol>'
            f'<details class="mermaid-code"><summary>展开 Mermaid 源码</summary><pre><code>{mermaid_source(rows)}</code></pre></details>')


def visual(p, detail=False):
    if detail and p.get("format")=="deep":
        title="一张图看懂 · 工作流程"
        return f'<figure class="process expanded"><figcaption>{title}</figcaption>{mermaid_block(p["diagram"],title)}</figure>'
    steps = "".join(f"<li><span>0{i}</span><strong>{E(name)}</strong><small>{E(detail)}</small></li>" for i, (name, detail) in enumerate(p["diagram"], 1))
    return f"<figure class='process'><figcaption>一张图看懂 · 工作流程</figcaption><ol>{steps}</ol></figure>"


def para_list(content):
    return [content] if isinstance(content,str) else content


def site_link(url):
    u=urlsplit(url)
    if u.scheme!="https" or not u.hostname or u.username or u.password:
        raise ValueError(f"invalid source: {url}")
    return E(url)


def cell(value):
    if isinstance(value,list):
        name,url=value
        return f'<a href="{site_link(url)}">{E(name)}</a>'
    return E(str(value))


def exhibit(fig,i,comparison=False):
    cap=E(fig["caption"])
    desc=f'<p class="exhibit-note">{E(fig["note"])}</p>' if fig.get("note") else ""
    kind=fig["kind"]
    if kind=="flow":
        payload=mermaid_block(fig["rows"],fig["caption"])

    elif kind=="table":
        headers="".join(f'<th scope="col">{E(h)}</th>' for h in fig["headers"])
        if any(len(row)!=len(fig["headers"]) for row in fig["rows"]):
            raise ValueError("table row widths differ")
        rows="".join("<tr>"+''.join(f'<td>{cell(v)}</td>' for v in row)+"</tr>" for row in fig["rows"])
        payload=f'<div class="scrolltable" tabindex="0" role="region" aria-labelledby="fig-{i}"><table><thead><tr>{headers}</tr></thead><tbody>{rows}</tbody></table></div>'
    else:
        raise ValueError(f"unknown exhibit type: {kind}")
    title=cap if comparison else f"图解 {i+1:02d} · {cap}"
    return f'<figure class="exhibit"><figcaption id="fig-{i}">{title}</figcaption>{payload}{desc}</figure>'


def article(p):
    tags = "".join(f"<a class='tag' href='../?{E(urlencode({'tag':t}))}#archive'>{E(t)}</a>" for t in p["tags"])
    sections = []
    for i,(h,t) in enumerate(p["sections"],1):
        prose="".join(f'<p>{E(line)}</p>' for line in para_list(t))
        figures="".join(exhibit(f,j) for j,f in enumerate(p.get("figures",[])) if f["after"]==i)
        sections.append(f'<section id="part-{i}"><h2>{i:02d}　{E(h)}</h2>{prose}{figures}</section>')
    sections="".join(sections)
    chars=sum(len(t) for _,body in p["sections"] for t in para_list(body))
    minutes=max(3,(chars+449)//450)
    deep=p.get("format")=="deep"
    badge=f'全仓导读 · 约 {minutes} 分钟' if deep else '源码拆解'
    verdict=p.get("verdict",[])
    if verdict:
        facts="".join(f'<div><dt>{E(k)}</dt><dd>{E(v)}</dd></div>' for k,v in verdict)
        comp=exhibit(p["comparison"],0,comparison=True).replace('fig-0','fig-comparison')
        opening=f'<section class="verdict" aria-labelledby="verdict-title"><h2 id="verdict-title">先说结论</h2><dl>{facts}</dl>{comp}</section>'
    else:
        opening=""
    keyline=f'<p class="keyline"><strong>读完能回答：</strong>{E(p["takeaway"])}</p>' if p.get("takeaway") else ""
    toc = "".join(f'<li><a href="#part-{i}">{E(h)}</a></li>' for i, (h,_) in enumerate(p["sections"],1))
    sources = "".join(f'<li><a href="{site_link(url)}">{E(label)}</a></li>' for label,url in p["sources"])
    return page(p["title"]+" · 开源热榜",p["summary"],f"""<article class="reading">
<a class="back" href="../#archive">← 返回文章列表</a><header class="post-head"><p class="kicker">{E(p['date'])} / {badge}</p><h1>{E(p['title'])}</h1><p class="intro">{E(p['summary'])}</p><div class="tags">{tags}</div></header>{opening}{keyline}
<aside class="snapshot"><a href="https://github.com/{E(p['repo'])}">{E(p['repo'])} ↗</a><br><a href="{E(p['trending'])}">GitHub Trending 日榜</a> · 榜单显示 +{p['starsToday']:,} stars today · 取样 {E(p['observed'])}。热度不代表质量。</aside>
{visual(p,True)}<details class="toc" open><summary>阅读路线</summary><ul>{toc}</ul></details>
{sections}<section class="sources"><h2>证据与延伸阅读</h2><ul>{sources}</ul><p>动手前请核对上游版本及文档；图为本文按公开资料绘制的概念图。</p></section>
</article>""","../")


def card(p):
    tags = "".join(f"<span class='tag'>{E(t)}</span>" for t in p["tags"])
    verdict = [term for pair in p.get("verdict", []) for term in pair]
    comparison = p.get("comparison", {})
    cells = [str(value[0] if isinstance(value, list) else value)
             for row in comparison.get("rows", []) for value in row]
    search = " ".join([p["repo"],p["title"],p["date"],p["summary"],*p["tags"],
                       p.get("takeaway",""),*verdict,comparison.get("caption",""),*comparison.get("headers",[]),*cells,
                       *(x for h,t in p["sections"] for x in [h,*para_list(t)])])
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
        if p.get("format")=="deep":
            required=["它做什么","解决什么问题","实用价值"]
            if [k for k,_ in p.get("verdict",[])]!=required or len(p.get("comparison",{}).get("rows",[]))<3:
                raise ValueError(f"deep dive needs an early verdict and two meaningful comparisons: {f.name}")
            if len(p["sections"])<8 or len(p["sources"])<5 or len(p.get("figures",[]))<2 or not p.get("takeaway"):
                raise ValueError(f"deep dive has incomplete sections/sources/exhibits: {f.name}")
            body=[x for _,t in p["sections"] for x in para_list(t)]
            if sum(len(x) for x in body)<1750 or any(not isinstance(t,list) or len(t)<2 for _,t in p["sections"]):
                raise ValueError(f"deep dive needs at least two paragraphs per section and substantial body: {f.name}")
            if any(not (1<=fig["after"]<=len(p["sections"])) for fig in p["figures"]):
                raise ValueError(f"exhibit placement out of range: {f.name}")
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
