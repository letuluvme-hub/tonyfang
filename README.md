# 方拓个人工作室官网

移动端优先的静态网站，设计稿来自 Claude Design 项目「方同学个人品牌网站」，已转换为无框架依赖的纯 HTML + 原生 JS。

**线上地址**：https://letuluvme-hub.github.io/tonyfang/ （GitHub Actions 自动部署，push 到本分支即上线）

## 页面

| 文件 | 页面 |
|---|---|
| `index.html` | 首页（导航菜单、四站服务、关于我、评价轮播、文章列表） |
| `tutoring.html` | 拓基 · 初中全科辅导 |
| `thesis.html` | 拓题 · 论文写作指导 |
| `website.html` | 拓站 · 网站全栈开发 |
| `research.html` | 拓市 · 数据调研 |
| `blog/index.html` | 边做边写 · 博客列表（4 篇文章，覆盖四项服务的实操方法） |
| `404.html` | 品牌化 404 页（GitHub Pages 自动启用） |

## SEO / AI 搜索

- `robots.txt`、`sitemap.xml`、`llms.txt`（AI 爬虫友好的站点摘要）
- 每页：canonical、Open Graph（含 `assets/og-cover.png` 分享图）、语义化 h1/h2
- 结构化数据：首页 Person + WebSite；服务页 Service + FAQPage（JSON-LD）

## 本地预览

```bash
python3 -m http.server 8000
# 浏览器打开 http://localhost:8000
```

无构建步骤、无外部 JS 依赖，页面自包含（内联样式 + 页尾少量原生 JS）。

## 访问统计与转化漏斗

全站已埋点（`assets/analytics.js`），漏斗：访问 → 点击加微信按钮（cta_click）→ 触达二维码区（wechat_view）→ 复制微信号（wechat_copy）；另有博客读完率（article_read）与导航点击。

**启用方法**：到 [百度统计](https://tongji.baidu.com) 注册并新增站点，把代码中 `hm.js?` 后的 32 位 ID 填入 `assets/analytics.js` 顶部的 `BAIDU_ID`；可选热力图/会话回放填 `CLARITY_ID`（[Microsoft Clarity](https://clarity.microsoft.com)）。未填 ID 时埋点自动休眠，不发任何请求。

## 说明

- 联系方式：微信 15900858511（`assets/wechat-qr.png` 为真实二维码）；邮箱 115900858511@163.com
- 标题字体 Noto Serif SC（Google Fonts）配 `Songti SC`/`SimSun` 系统兜底
- 博客文章位于 `blog/`，新增文章后记得同步 `sitemap.xml` 与 `llms.txt`
