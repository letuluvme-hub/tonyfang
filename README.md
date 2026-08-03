# 方拓个人工作室官网

移动端优先的静态网站，设计稿来自 Claude Design 项目「方同学个人品牌网站」，已转换为无框架依赖的纯 HTML + 原生 JS。

**线上地址**：https://fangtuo.top/ （Cloudflare Pages 自动部署，push 到生产分支即上线）

线上是无扩展名的干净 URL（`/tutoring`），`tutoring.html` 会 308 跳转过去。站内链接仍写 `xxx.html`，本地 `python3 -m http.server` 预览才能正常跳；只有 canonical / og:url / sitemap 这类对外声明用干净 URL。

> 早期这些对外声明指向的是 `letuluvme-hub.github.io/tonyfang/`，而该地址现在已 404（站点搬到了 Cloudflare Pages）。搜索引擎按 canonical 找过去只会撞到 404，页面基本收不进去 —— 这是自然搜索流量一直起不来的直接原因，已全站改为 `fangtuo.top`。**以后换域名，记得全局搜一遍旧域名。**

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

### 关键词布局（2026-08 起）

每页主攻的搜索词（都已写进 title / description / h1 / 正文，改文案时别把词改丢）：

| 页面 | 主攻词（交易型） | 长尾（靠 FAQ / 博客接住） |
|---|---|---|
| `index` + `tutoring` | 上海初中一对一辅导、上海中考辅导、一对一辅导多少钱 | 名额分配到校/到区、自主招生、中考志愿填报、学情诊断 |
| `thesis` | 毕业论文一对一指导、论文辅导（不代写） | 开题报告怎么写、论文选题、盲审没过怎么办、答辩准备 |
| `website` | 做网站多少钱、企业官网制作、建站费用 | 官网和小程序区别、小生意要不要做网站 |
| `research` | 小红书数据分析、竞品监测、赛道调研报告 | 小红书选题怎么找、爆款笔记怎么分析 |

渠道现实（决定内容往哪发）：主机在 Cloudflare Pages（海外、无备案），**百度收录会很慢很少，别指望它**；实际能来的自然流量是 Bing/Edge、Google、夸克/神马，以及 AI 搜索（豆包/Kimi/元宝等读 llms.txt）。微信搜一搜基本只收公众号 —— 博客文章值得同步发一份到公众号；`research` 的客群主要在小红书站内搜，笔记比 SEO 有用。

## 本地预览

```bash
python3 -m http.server 8000
# 浏览器打开 http://localhost:8000
```

无构建步骤、无外部 JS 依赖，页面自包含（内联样式 + 页尾少量原生 JS）。

## 访问统计与转化漏斗（免注册，已启用）

**看数据**：打开 [`stats.html`](https://fangtuo.top/stats.html)（未收录进搜索引擎，建议收藏）。

数据链路（不依赖任何需注册的服务）：

1. **不蒜子**：全站累计 UV/PV，stats.html 顶部两个数字
2. **自建漏斗**：`assets/analytics.js` 把匿名事件（访问 pv → 点加微信 cta_click → 见二维码 wechat_view → 复制微信号 wechat_copy，另有博客读完率 article_read）发到 ntfy.sh 公共通道；GitHub Actions（`.github/workflows/collect-stats.yml`）每 6 小时拉取聚合到 `data/stats.json` 并自动重新部署；stats.html 读取渲染漏斗、近 14 天明细、页面排行、流量来源与访客构成
3. **可选叠加**：注册百度统计 / Clarity 后把 ID 填入 `assets/analytics.js` 顶部即可同时启用

手动立即更新数据：仓库 → Actions → 「Collect stats」→ Run workflow。

### 不统计自己（很重要）

早期数据里最大的一块其实是自己反复预览，得先摘掉它，来源才有意义：

- **本地预览**（`localhost` / `127.0.0.1` / 内网 IP）和 **Cloudflare 预览域名**（`*.pages.dev`）自动不上报
- **自己的手机和电脑**：各用浏览器打开一次 `https://fangtuo.top/?notrack=1`，该设备之后永久不计入（存在 localStorage）；想恢复统计打开 `?notrack=0`
- 换手机、清了浏览器数据之后要重新打一次

### 来源怎么认（sources）

每次会话的第一个页面会带上来源，按优先级判定：

| 优先级 | 判定依据 | 记成 |
|---|---|---|
| 1 | 链接带 `?s=xxx` 或 `?utm_source=xxx` | `xxx`（渠道标记） |
| 2 | App 内置浏览器（UA 识别） | `app-wechat` / `app-xiaohongshu` / `app-douyin` … |
| 3 | referrer 是搜索引擎 | `se-baidu` / `se-google` / `se-bing` … |
| 4 | referrer 是别的网站 | 该域名 |
| 5 | 什么都没有 | `direct`（直接输网址 / 扫码 / 收藏夹 / 客户端剥掉了 referrer） |

要点：**微信、小红书这类 App 打开外链基本不带 referrer**，所以「没有 referrer」不等于「直接访问」，得先用 UA 认出 App。来源在整个会话内固定，站内翻页不会把来源冲掉，统计也只按会话计一次。

### 渠道链接（想知道哪个渠道有效，就用带标记的链接）

自动识别只能认到「微信内打开」这一层，认不出是朋友圈、群、还是名片。**发出去的链接手动加个 `?s=`，来源就精确了**：

| 发在哪 | 用这个链接 |
|---|---|
| 微信个人名片 / 签名 | `https://fangtuo.top/?s=wxcard` |
| 朋友圈 | `https://fangtuo.top/?s=moments` |
| 微信群 | `https://fangtuo.top/?s=wxgroup` |
| 小红书主页 / 笔记 | `https://fangtuo.top/?s=xhs` |
| 简历 / 邮件签名 | `https://fangtuo.top/?s=cv` |
| 线下二维码（传单、名片） | `https://fangtuo.top/?s=qr` |

标记可以自己起名（只保留字母数字和 `-_`，最长 24 字符），也可以直接指到某个服务页，如 `https://fangtuo.top/tutoring?s=moments`。stats.html 里会显示成「渠道标记 · moments」。

## 说明

- 联系方式：微信 15900858511（`assets/wechat-qr.png` 为真实二维码）；邮箱 115900858511@163.com
- 标题字体 Noto Serif SC（Google Fonts）配 `Songti SC`/`SimSun` 系统兜底
- 博客文章位于 `blog/`，新增文章后记得同步 `sitemap.xml` 与 `llms.txt`
