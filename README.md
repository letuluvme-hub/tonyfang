# 方拓个人工作室官网

移动端优先的静态网站，设计稿来自 Claude Design 项目「方同学个人品牌网站」，已转换为无框架依赖的纯 HTML + 原生 JS。

> ## ⚠️ 这个分支不是线上代码
>
> **线上站点是 https://fangtuo.top/ ，由 Cloudflare Pages 从 `claude/tonyfang-top-deployment-j1ogbk` 分支构建。**
>
> 本分支（`claude/design-project-import-yqglix`）只是仓库的**默认分支**，**不参与部署** —— 往这里推代码，线上不会有任何变化。（README 里原先写的 `letuluvme-hub.github.io/tonyfang/` 现在返回 404，GitHub Pages 早已不再是部署方式。）
>
> 默认分支现在只剩一个用途：GitHub Actions 的 `schedule` 只在默认分支触发，所以 `.github/workflows/collect-stats.yml` 放在这里定时跑，但它 `checkout` 的是**生产分支**，聚合结果也提交回生产分支。因此**本分支的 `data/stats.json` 已停止更新**，看数据请看生产分支 / https://fangtuo.top/stats 。
>
> ⚠️ **不要把本分支合进生产分支。** 本分支上的 `assets/analytics.js`、各页面 HTML 都是旧版（没有 utm/来源识别、`service_click` 正则还要求 `.html` 结尾、链接还是 `.html` 而非 clean URL），整分支合并会把生产分支的改动覆盖回去。要移植改动请逐项重新落到生产分支。
>
> **改代码请切到 `claude/tonyfang-top-deployment-j1ogbk`，那边的 README 才是当前状态。**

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

`assets/cta-bar.js`：全站底部悬浮「价格 + 免费咨询」条（滚过 40% 屏高出现、到二维码区自动隐藏），点击自动计入漏斗 `cta_click`（label=`bar`），无需额外配置。

`assets/contact.js`：全站联系区（`#wechat`）的转化增强，运行时统一改造 11 个页面 —— 「复制微信号」升级为整行主按钮、复制后就地展开「去微信怎么加」四步指引、非微信环境补「打开微信 / 直接打电话」、备注词按页面自动生成（辅导 / 论文 / 建站 / 调研）。**改联系区文案在这一个文件里改，不要逐页改 HTML。**

二维码提示按环境给「真能走通」的那条路：

| 环境 | 提示 |
|---|---|
| 微信内置浏览器 | 长按二维码 → 识别图中二维码 |
| 手机浏览器（非微信） | 手机扫不了自己屏幕，走「复制微信号搜索」，或长按二维码存到相册 → 微信「扫一扫」→ 右上角相册 → 选图识别 |
| 电脑 | 手机微信「扫一扫」扫屏幕上的码 |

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

**看数据**：打开 [线上看板 fangtuo.top/stats](https://fangtuo.top/stats)（未收录进搜索引擎，建议收藏）。注意它读的是**生产分支**的 `data/stats.json`，本分支那份已停更。

数据链路（不依赖任何需注册的服务）：

1. **不蒜子**：全站累计 UV/PV，stats.html 顶部两个数字
2. **自建漏斗**：`assets/analytics.js` 把匿名事件发到 ntfy.sh 公共通道；GitHub Actions（`.github/workflows/collect-stats.yml`）每 6 小时拉取聚合到 `data/stats.json` 并自动重新部署；stats.html 读取渲染漏斗、近 14 天明细、页面排行与来源域名

   主漏斗：`pv` → `scroll_50`（看到页面一半）→ `cta_click`（label 区分 hero/bar/nav/price）→ `wechat_view`（见二维码）→ `wechat_copy`（复制微信号，最强线索信号）
   补充事件：`scroll_90`、`qr_press`（长按二维码）、`wechat_open`、`tel_click`、`share_click`、`service_click`、`blog_click`、`article_read`

   **新增事件必须同步加进 `scripts/collect_stats.py` 的 `KNOWN` 集合**，否则聚合时会被当未知事件丢弃。
3. **可选叠加**：注册百度统计 / Clarity 后把 ID 填入 `assets/analytics.js` 顶部即可同时启用

手动立即更新数据：仓库 → Actions → 「Collect stats」→ Run workflow。

## 转化诊断与改版依据（2026-08-02）

基于 `data/stats.json` 头 14 天（07-20 ~ 08-02）的真实数据：121 次访问、20 次看到二维码（16.5%）、**0 次复制微信号**，且 `cta_click` / `service_click` / `blog_click` / `article_read` 全为 0 —— 即整段时间**没有记录到任何一次主动点击**。已用 Playwright 逐个事件验证埋点本身正常（点击、滚动、复制都能正常上报），所以这些 0 是真实行为，不是埋点坏了。

三个结论和对应改动：

| 问题 | 数据 | 改动 |
|---|---|---|
| 到了联系区也加不上 | 20 次见码 → 0 次复制 | 手机看不了自己屏幕上的码，微信号又是小字。`contact.js`：复制升级为主按钮 + 复制后给四步指引 + 打电话兜底 + 微信内外提示分流 |
| 首页是死胡同 | 首页吃掉 108/121 PV，服务页合计 13，博客 0 | CTA 文案从「加微信」改为「免费咨询」（降低承诺）；新增 `scroll_50/90`，先测出是「没看到 CTA」还是「看到了不点」再动版式 |
| 获客只有一次性微信转发 | 107/121 无 referrer（微信内打开会剥离），搜索引擎合计 2 次 | 首页加转发钩子（微信内引导点「···」，微信外走系统分享 / 复制链接），记 `share_click` |

下一轮看数：重点看 `wechat_copy` 是否从 0 起来、`scroll_50` 和 `cta_click` 的比值（判断是曝光问题还是文案问题）、`cta_click` 的 label 分布（hero / bar / nav / price 哪个位置有效）。

## 说明

- 联系方式：微信 15900858511（`assets/wechat-qr.png` 为真实二维码）；邮箱 115900858511@163.com
- 标题字体 Noto Serif SC（Google Fonts）配 `Songti SC`/`SimSun` 系统兜底
- 博客文章位于 `blog/`，新增文章后记得同步 `sitemap.xml` 与 `llms.txt`
