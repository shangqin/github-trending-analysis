# 开源热榜 · GitHub Trending

[打开公开博客](https://shangqin.github.io/github-trending-analysis/) · 中文源码导读

- 榜单决定候选，不决定好坏。文章用例子、流程图、源码和边界来解释，不照搬 README。
- 榜单数字按取样时间记录，是页面显示的 stars today，不是本站独立测量的 24 小时新增量。
- 数据来自 GitHub Trending 和上游仓库、项目文档。未复现的基准或未部署的环境会注明。

## 本地预览和发布

1. 每篇文章是独立的 `content/<slug>.json`。以现有文章为例，新增日期、分类标签、榜单取样、原创流程图文字、四节解析和至少两个一手来源。
2. 运行 `python3 build.py`（仅标准库），再执行 `python3 -m http.server 8080 --directory docs`。
3. 将内容与对应的生成文件同批次提交到 `main`。公开站点使用 GitHub Pages 的 `main /docs`，无需服务端或访问令牌。
4. 搜索和标签在浏览器本地运行，不提交搜索词到服务器（可分享的筛选条件保存在地址栏）。关闭 JavaScript 仍可打开文章和来源。
