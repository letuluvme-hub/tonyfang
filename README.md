# 方拓个人工作室官网

移动端优先的静态网站，设计稿来自 Claude Design 项目「方同学个人品牌网站」，已转换为无框架依赖的纯 HTML + 原生 JS。

**线上地址**：https://letuluvme-hub.github.io/tonyfang/ （GitHub Actions 自动部署，push 到本分支即上线）

## 页面

| 文件 | 页面 |
|---|---|
| `index.html` | 首页（导航菜单、四站服务、关于我、评价轮播、文章列表） |
| `tutoring.html` | 初中全科辅导 |
| `thesis.html` | 论文写作指导 |
| `website.html` | 网站全栈开发 |
| `research.html` | 数据调研 |
| `blog/index.html` | 边做边写 · 博客列表（4 篇文章，覆盖四项服务的实操方法） |
| `404.html` | 品牌化 404 页（GitHub Pages 自动启用） |

## 变现设计（明码标价 + 悬浮咨询条）

四个服务页都有「明码标价」区，价格策略：**低门槛付费入口**（辅导 ¥99 体验课、论文 ¥299 单次咨询）+ **主力套餐**（课时包 / 开题包 / 标准官网 / 深度报告）+ **持续性收入**（建站维护托管 ¥599/年、数据月度监测 ¥899/月）。

当前参考价（**调价时全局搜 `¥` 逐处改**，注意同一价格出现在多处）：

| 服务 | 入门 | 主力 | 持续 |
|---|---|---|---|
| 初中辅导 | 诊断免费 / 体验课 ¥99（不满意全退） | 正课 ¥300/时；12 次包 ¥3240 | 续包 |
| 论文指导 | 单次咨询 ¥299 | 开题包 ¥1499；全程 ¥4999 起 | — |
| 网站开发 | 落地页 ¥1999 起 | 标准官网 ¥4999 起 | 维护托管 ¥599/年 |
| 数据调研 | 快报 ¥1999 起 | 深度报告 ¥4999 起 | 月度监测 ¥899/月 |

同一价格要同步改的位置：① 服务页「明码标价」区；② 各页 `<meta name="description">` 与头部 JSON-LD 的 `offers`；③ 首页服务列表的价格提示；④ `assets/cta-bar.js` 顶部文案表；⑤ `llms.txt` / `llms-full.txt` 价格段；⑥ 本表。

`assets/cta-bar.js`：全站底部悬浮「价格 + 加微信」咨询条（滚过 40% 屏高出现、到二维码区自动隐藏），点击自动计入漏斗 `cta_click`，无需额外配置。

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

**看数据**：打开 [`stats.html`](https://letuluvme-hub.github.io/tonyfang/stats.html)（未收录进搜索引擎，建议收藏）。

数据链路（不依赖任何需注册的服务）：

1. **不蒜子**：全站累计 UV/PV，stats.html 顶部两个数字
2. **自建漏斗**：`assets/analytics.js` 把匿名事件（访问 pv → 点加微信 cta_click → 见二维码 wechat_view → 复制微信号 wechat_copy，另有博客读完率 article_read）发到 ntfy.sh 公共通道；GitHub Actions（`.github/workflows/collect-stats.yml`）每 6 小时拉取聚合到 `data/stats.json` 并自动重新部署；stats.html 读取渲染漏斗、近 14 天明细、页面排行与来源域名
3. **可选叠加**：注册百度统计 / Clarity 后把 ID 填入 `assets/analytics.js` 顶部即可同时启用

手动立即更新数据：仓库 → Actions → 「Collect stats」→ Run workflow。

## 说明

- 联系方式：微信 15900858511（`assets/wechat-qr.png` 为真实二维码）；邮箱 115900858511@163.com
- 标题字体 Noto Serif SC（Google Fonts）配 `Songti SC`/`SimSun` 系统兜底
- 博客文章位于 `blog/`，新增文章后记得同步 `sitemap.xml` 与 `llms.txt`
