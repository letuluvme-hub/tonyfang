# 方拓个人工作室官网

移动端优先的静态网站，设计稿来自 Claude Design 项目「方同学个人品牌网站」，已转换为无框架依赖的纯 HTML + 原生 JS。

**线上地址**：https://tonyfang.top/ （自定义域名，Cloudflare Pages 托管，push 到 `claude/tonyfang-top-deployment-j1ogbk` 分支即自动构建上线）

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

## 访问统计与转化漏斗（免注册，已启用）

**看数据**：打开 [`stats.html`](https://tonyfang.top/stats.html)（未收录进搜索引擎，建议收藏）。

数据链路（不依赖任何需注册的服务）：

1. **不蒜子**：全站累计 UV/PV，stats.html 顶部两个数字
2. **自建漏斗**：`assets/analytics.js` 把匿名事件（访问 pv → 点加微信 cta_click → 见二维码 wechat_view → 复制微信号 wechat_copy，另有博客读完率 article_read）发到 ntfy.sh 公共通道；GitHub Actions（`.github/workflows/collect-stats.yml`）每 6 小时拉取聚合到 `data/stats.json` 并自动重新部署；stats.html 读取渲染漏斗、近 14 天明细、页面排行与来源域名
3. **可选叠加**：注册百度统计 / Clarity 后把 ID 填入 `assets/analytics.js` 顶部即可同时启用

手动立即更新数据：仓库 → Actions → 「Collect stats」→ Run workflow。

## 说明

- 联系方式：微信 15900858511（`assets/wechat-qr.png` 为真实二维码）；邮箱 115900858511@163.com
- 标题字体 Noto Serif SC（Google Fonts）配 `Songti SC`/`SimSun` 系统兜底
- 博客文章位于 `blog/`，新增文章后记得同步 `sitemap.xml` 与 `llms.txt`
