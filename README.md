# NoteBook · 文章目录

> 在线站点：[https://note.cqcet.vip/](https://note.cqcet.vip/) ｜ 索引数据：[data/articles.json](./data/articles.json)

纯静态、零构建的个人技术笔记与文章归档仓库，按分类维护文章目录与本地图片资源。

## 目录

### AI安全

| 文章标题 | 仓库路径 | 作者 | 日期 | 简介 |
| :--- | :--- | :--- | :--- | :--- |
| [Agent 的正常历史对话，也能成为攻击武器](https://note.cqcet.vip/articles/contextlure/index.html) | [articles/contextlure/index.html](./articles/contextlure/index.html) | 模安局 | 2026-12-15 | 解读 ContextLure 攻击框架：如何在不投毒的前提下利用正常历史对话实施间接提示注入，以及上下文使用治理思路。 |

---

## 仓库结构

```text
notebook/
├── CNAME                       # 自定义域名配置 (note.cqcet.vip)
├── README.md                   # 仓库文章目录（本页）
├── index.html                  # 站点首页：文章列表、分类筛选、关键词搜索
├── favicon.svg                 # 站点图标
├── .nojekyll                   # 禁用 Jekyll，原样输出静态文件
├── assets/
│   ├── css/style.css           # 浅色/深色/自动主题与阅读排版样式
│   ├── js/main.js              # 首页渲染、TOC 高亮与图片灯箱预览
│   └── images/<slug>/          # 各篇文章的本地图片（WebP 等）
├── data/
│   └── articles.json           # 首页文章索引清单
└── articles/
    └── <slug>/index.html       # 独立文章页面
```

## 本地预览与回滚

- **本地预览**：`python3 -m http.server 8766 --bind 127.0.0.1`
- **阶段标签**：
  - `v0-init`：仅包含基础站点框架（无文章）
  - `v1-contextlure`：包含首篇文章《Agent 的正常历史对话，也能成为攻击武器》
  - `v2-github-link-readme`：顶部新增 GitHub 入口并配置 README 目录
