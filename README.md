# NoteBook · 技术笔记与文章归档

纯静态、零构建、全相对路径的个人技术笔记站点（全小写目录结构），支持随时绑定自定义域名与 HTTPS。

## 目录结构

```text
notebook/
├── index.html                  # 首页：文章列表、分类筛选、关键词搜索
├── favicon.svg                 # 站点图标
├── .nojekyll                    # 禁用 Jekyll，原样输出静态文件
├── assets/
│   ├── css/style.css           # 浅色/深色/自动主题与阅读排版样式
│   ├── js/main.js              # 首页渲染、TOC 高亮与图片灯箱预览
│   └── images/<slug>/          # 各篇文章的本地图片（WebP 等）
├── data/
│   └── articles.json           # 首页文章索引清单
└── articles/
    └── <slug>/index.html       # 独立文章页面
```

## 本地预览

```bash
python3 -m http.server 8766 --bind 127.0.0.1
```

## 绑定自定义域名与 HTTPS 步骤

1. **DNS 配置**：在域名服务商（如 Cloudflare）添加一条 `CNAME` 记录，指向 `zhouzong97.github.io`；建议在证书签发完成前先关闭橙色云代理（DNS Only）。
2. **GitHub Pages 设置**：进入仓库 `Settings -> Pages -> Custom domain` 填入域名并保存（仓库根目录会自动生成 `CNAME` 文件）。
3. **强制 HTTPS**：等待 GitHub 签发 Let's Encrypt 证书后，勾选 **Enforce HTTPS**；若使用 Cloudflare 代理，再开启橙色云并设置 SSL 模式为 `Full (Strict)` + `Always Use HTTPS`。

## 回滚说明

仓库已保留阶段性标签：
- `v0-init`：仅包含基础站点框架（无文章）
- `v1-contextlure`：包含首篇文章《Agent 的正常历史对话，也能成为攻击武器》
