# 方拓个人工作室官网

> ## ⚠️ 这个分支不部署
>
> 线上是 **https://fangtuo.top/** ，由 Cloudflare Pages 从 `claude/tonyfang-top-deployment-j1ogbk` 分支构建。
> **改代码请切到那个分支** —— 推到本分支，线上不会有任何变化。
>
> 本分支（`claude/design-project-import-yqglix`）是仓库默认分支，保留它只为让 GitHub Actions 的
> `schedule` 能触发（schedule 只在默认分支生效）。`collect-stats.yml` 检出并写回生产分支，
> 因此**本分支的 `data/stats.json` 不代表线上数据**，看数据请去 https://fangtuo.top/stats 。
>
> 本分支内容每隔一段时间从生产分支同步一次，两次同步之间会逐渐落后；**一切以生产分支为准**。
> 同步方式：合并生产分支后把文件树对齐过去（`git read-tree -u --reset` 生产分支），冲突一律取生产分支，
> 只保留本段提示。
>
> **待办**：把仓库默认分支改成 `claude/tonyfang-top-deployment-j1ogbk`（Settings → General →
> Default branch）。改完之后 schedule 直接在生产分支触发，本分支和这段提示、以及定期同步都不再需要，
> 可以直接删掉本分支。注意**只设默认、不要重命名分支**——Cloudflare Pages 的构建分支是按名字订阅的。

**线上地址**：https://fangtuo.top/ （自定义域名，Cloudflare Pages 托管，push 到 `claude/tonyfang-top-deployment-j1ogbk` 分支即自动构建上线）

## 页面

| 文件 | 页面 |
|---|---|
| `index.html` | 首页（**主推论文指导**，2026-08 起；导航菜单、四站服务、关于我、评价轮播、文章列表。家长走首屏分流条进 `tutoring`） |
| `tutoring.html` | 拓基 · 初中全科辅导 |
| `thesis.html` | 拓题 · 论文写作指导 |
| `website.html` | 拓站 · 网站全栈开发 |
| `research.html` | 拓市 · 数据调研 |
| `math/index.html` | **上海中考数学练习 App**（考纲知识图谱 + 进度 + 诊断卷入口）。由脚本生成，见下节 |
| `math/<topic>/index.html` | 11 个知识点练习页（88 题，题干静态渲染保 SEO，交互由 `assets/practice.js` 增强） |
| `math/diagnostic/index.html` | 13 题诊断卷 + 五模块薄弱点报告 + 双 CTA（辅导 / 错题管家） |
| `math/review/index.html` | 个人错题本（读 localStorage，noindex） |
| `s/<token>/index.html` | 错题管家订户的私有错题页（noindex + 长随机 token，不出链）。由脚本生成，见下节 |
| `blog/index.html` | 边做边写 · 博客列表（14 篇：中考 6、论文 4、建站 2、数据 2；顶部按分类筛选，支持 `/blog/#zhongkao` 深链）。列表内容由脚本生成，见下节 |
| `404.html` | 品牌化 404 页（Cloudflare Pages 自动启用） |

## 中考数学练习 App（`/math/`）

产品分两部分：**公共题库**（免费，获客）+ **错题管家**（付费订阅）。设计与商业逻辑见
[`docs/practice-app-redesign.md`](docs/practice-app-redesign.md)。

### 题库也是「注册表 + 生成脚本」

题目只写在 `data/questions/<topic>.json`，页面全部由脚本生成，**不要手改 `math/` 下的 HTML**：

```bash
python3 scripts/gen_practice.py     # 改完题库跑这一条，它会顺带调 gen_sitemap.py
```

题目字段：

| 字段 | 说明 |
|---|---|
| `id` | 全局唯一，前缀按知识点（`func-001`）。错题本靠它定位，**不要改已有题的 id** |
| `type` | `fill` 填空（前端自动判分）/ `choice` 选择 / `solve` 解答（不判分，学生自评） |
| `difficulty` | 1 基础 / 2 中档 / 3 压轴。知识点页按这个分节，诊断卷按这个抽题 |
| `stem` / `analysis` | 题干、分步解析（数组，一条一步）。允许 `<br> <b> <sub> <sup>` |
| `answer` / `accept` | `fill` 必填：标准答案 + 可接受写法列表（判分时会做全角转半角、去空格等归一化） |
| `tags` | 技能点，错题本和薄弱点图谱按它聚合 |

跑完会自查：id 唯一、`fill` 有 `accept`、`choice` 有 `options`、每知识点有基础题，有问题非 0 退出。

题库初始的 88 题由 `scripts/extract_questions.py` 从 11 篇博客练习帖一次性抽取而来
（**那是一次性脚本，跑过就不用再跑**；之后改题直接改 JSON）。博客帖保留不删，正文顶部
加了「已升级为可交互练习」提示，`canonical` 指向对应练习页。

> 难度分档是抽取时按题在原帖中的位置粗分的，**需要人工复核**；填空题的答案来自原帖已写明的
> 结论（`extract_questions.py` 里 `MANUAL_ANSWERS` 是逐条人工核对过的补充）。

### 练习器 `assets/practice.js`

页面本身是「题干平铺 + `<details>` 解析」的静态文档（没有 JS 也能读、爬虫也能抓），
脚本把每题升级成可作答卡片。存储都在 localStorage（换设备会丢，这是免费层的边界）：
`ft_progress` 进度、`ft_wrongbook` 错题本、`ft_diag` 诊断结果。

判定完会派发 `ft:answer` 事件——诊断卷靠它统计「本页这一轮」的作答，
**不要改回去读全局进度**，否则学生先在知识点页做过同题，一进诊断卷就会直接弹出旧报告。

### 错题管家：学生私有页

```bash
python3 scripts/gen_student.py          # 全部学生
python3 scripts/gen_student.py demo     # 只生成一个
```

从 `data/students/<编号>.json` 生成 `/s/<token>/`：薄弱点图谱（考纲模块 × 知识点的彩色格子，
红格子点进去就是公共题库对应知识点）、错因分布（概念/方法/计算/审题——这一维是人工标的，
学习机给不出来）、本周重练任务、按试卷分组的全部错题。

**隐私要求**：学生 JSON 只写编号/昵称，**不写真名、不写学校全名**（生成的页面公网可达，
防的是链接意外扩散）。仓库当前为私有仓库，所以数据可以入库；**若将来把仓库转公开，
`data/students/` 必须先迁走**。`robots.txt` 已 `Disallow: /s/`，页面本身也带 `noindex`。

`data/students/demo.json` 是样板数据（虚构学生），用来看产品形态，可随时删。

### 错题录入：线上表单，不用本地表格

收到试卷后**在手机上填 GitHub issue 表单**即可，不用碰代码、不用维护本地表格：

```
Issues → New issue → 「错题录入」/「本周重练」→ 填完提交
        ↓ .github/workflows/student-intake.yml 自动做完剩下的
   写进 data/students/<编号>.json → 重新生成 /s/<token>/ → 推生产分支
        ↓ Cloudflare Pages 自动部署
   机器人在 issue 下回复学生页链接并关闭 issue
```

两张表单（`.github/ISSUE_TEMPLATE/`）：

| 表单 | 用在周节律的哪一步 | 写进哪里 |
|---|---|---|
| 错题录入 | 周日收卷后，一道错题填一次 | `wrong[]` 追加一条，`papers[]` 顺带维护 |
| 本周重练 | 周三派任务，选 3~5 道 | `week.assigned` / `week.note` |

校验不过（学生编号不存在、错题编号找不到、一次派超过 6 道）时机器人会回复原因、
**不关闭 issue**——直接编辑那条 issue 再提交就会重新触发。解析逻辑在
`scripts/apply_intake.py`，可本地跑：

```bash
python3 scripts/apply_intake.py 错题录入 /tmp/body.md
```

两个部署前提，缺一个链路就不通：

1. **工作流文件要在默认分支上**——issue 事件用的是默认分支的工作流版本
2. **数据和页面写到生产分支**（工作流里的 `BRANCH`），因为线上是从生产分支构建的

工作流只处理带 `错题录入` / `本周重练` 标签、且**作者是仓库主人**的 issue，其它一概不动。

### 可分享的单文件 demo

```bash
python3 scripts/gen_demo.py     # → demo/index.html
```

把整个 App（首页 / 知识点 / 诊断卷 / 错题本 / 错题管家示例）打包成一个自包含 HTML：
题库、样板学生、二维码全部内联，**不发任何外部请求**（不外链字体——托管方的 CSP 会拦掉
导致静默降级）。用途是发给家长和学生试用，也可以直接扔到任何静态托管。
改了题库重跑一次即可，数据和判分逻辑与线上多页版同源。

### 新增埋点事件

`q_answer`（每次判定，label=`topic:难度:对错`）、`topic_done`、`diag_start`、`diag_done`。
**已同步加进 `scripts/collect_stats.py` 的 `KNOWN` 集合**——新增事件不加进去会被当未知事件丢弃。

## 博客：注册表 + 生成脚本

一篇文章要出现在 6 个地方（列表卡片、列表页 JSON-LD、sitemap、`llms.txt`、`llms-full.txt`、对应服务页的笔记板块）。以前靠手工同步，漏过一次——三篇择校文只进了列表页和 sitemap，其余四处全漏。现在**文章信息只写在 `data/posts.json`，派生内容一律由脚本生成**。

```bash
python3 scripts/gen_blog.py       # 改完注册表跑这一条，它会顺带调 gen_sitemap.py
```

脚本重写这几处，**不要再手改**（HTML 里有 `posts:start/end`、`series:start/end` 标记）：

| 位置 | 生成内容 |
|---|---|
| `blog/index.html` | 分类筛选条（计数按实际条目算）+ 文章卡片列表 |
| `blog/index.html` `<head>` | Blog / BlogPosting JSON-LD |
| `blog/<slug>.html` | 系列文章正文末尾的系列导航（篇数、当前篇自动标出） |
| `llms.txt` | 「## 实操笔记（博客）」整节 |
| `sitemap.xml` | 全量重新生成（博客部分也读注册表） |

跑完会自查有没有漏的，有问题会列出来并以非 0 退出：正文文件在不在、`llms-full.txt` 的全文摘要补了没、系列序号连不连续。

新增一篇文章的完整流程：

1. 写 `blog/<slug>.html` 正文
2. 在 `data/posts.json` 的 `posts` 里加一条（`slug` / `title` / `date` / `cat` / `catName` / `topic` / `excerpt` / `summary`；成系列的再加 `series` + `seriesIndex` + 可选 `navTitle`）
3. `python3 scripts/gen_blog.py`
4. 按它的提示把 `llms-full.txt` 的全文摘要补上（长文，脚本只提醒不代写）
5. 服务页的「实操笔记」板块是人工挑选的推荐位，需要时手动换（脚本不动它）

## SEO / AI 搜索

- `robots.txt`：**线上生效的是 Cloudflare 托管规则 + 本文件**，托管部分被插在最前面。Cloudflare 面板（AI Crawl Control）当前策略为「可搜索、不可训练」：`Content-Signal: search=yes,ai-train=no`，并对 GPTBot、ClaudeBot、Google-Extended、Bytespider、CCBot、Amazonbot、Applebot-Extended、meta-externalagent 这些**训练类**爬虫 `Disallow: /`。检索类爬虫（OAI-SearchBot、ChatGPT-User、PerplexityBot、Claude-SearchBot、Googlebot、Bingbot、Baiduspider）不受限制——「被 AI 搜索引用」这条路是通的，被切断的只是「进训练集」。**要调整放行范围请改 Cloudflare 面板，不要在仓库文件里加显式 UA 分组**（同名 User-agent 出现多组时各家爬虫的合并行为不一致，会产生歧义）。仓库这份只负责禁止抓取 `/stats` 与 `/data/`
- `sitemap.xml`：由 `scripts/gen_sitemap.py` 按 git 提交时间生成（博客部分读 `data/posts.json`），**改完内容跑一次**，避免 lastmod 长期不更新导致爬虫认为无需回访。动过博客就直接跑 `scripts/gen_blog.py`，它会连着把 sitemap 一起生成
- `llms.txt` / `llms-full.txt`：AI 友好的站点摘要，含「服务事实速查」（周期、形式、交付物、保密条款）—— AI 回答里最常被引用的就是这类具体事实
- 每页：canonical、Open Graph（含 `assets/og-cover.png` 分享图）、语义化 h1/h2
- 结构化数据：首页 Person + WebSite + ProfessionalService（含 areaServed 与四项服务的 OfferCatalog）；服务页 Service + FAQPage；博客 Blog + BlogPosting
- **IndexNow**：`d3b0ba86f1400a1397cb2dbb0cbd9f22.txt` 是校验用的 key 文件（内容必须等于文件名里的 key，且能在 `https://fangtuo.top/<key>.txt` 访问到）。`.github/workflows/indexnow.yml` 在每次推送生产分支后把 sitemap 里的 URL 提交给 Bing / Yandex —— ChatGPT 等 AI 搜索的实时检索建立在 Bing 索引之上，新站靠这个比等自然爬取快得多

```bash
python3 scripts/gen_blog.py      # 改完博客：重生成列表/JSON-LD/系列导航/llms.txt/sitemap 并自查
python3 scripts/gen_sitemap.py   # 只改了固定页面时，单独重新生成 sitemap.xml
python3 scripts/indexnow.py      # 需要时手动推一次 IndexNow
```

### 关键词布局（2026-08 起）

每页主攻的搜索词（已写进 title / description / h1 / 正文，改文案时别把词改丢；除 `thesis` 外各页仍不提具体价格，与「降 CTA 承诺」的改版保持一致，价格口径见下方「价格表」）：

| 页面 | 主攻词（交易型） | 长尾（FAQ / 博客接住） |
|---|---|---|
| `index` + `thesis` | 毕业论文一对一指导、论文辅导 | 开题报告怎么写、论文选题、盲审、答辩准备、MBA论文 |
| `tutoring` | 上海初中一对一辅导、上海中考辅导、初三一对一 | 名额分配到校/到区、自主招生、中考志愿填报、学情诊断 |
| `website` | 企业官网制作、建站、落地页 | 官网和小程序区别、小生意要不要做网站 |
| `research` | 小红书数据分析、竞品监测、赛道调研报告 | 小红书选题怎么找 |

渠道现实：主机在 Cloudflare Pages（海外、无备案），百度收录慢且少；实际能来的自然流量是 Bing/Edge、Google、夸克/神马 和 AI 搜索（IndexNow 已在推 Bing/Yandex）。微信搜一搜基本只收公众号——博客值得同步发公众号；`research` 的客群主要在小红书站内搜，笔记比 SEO 有用。发出去的链接加 `?s=标记`（如 `?s=moments` 朋友圈、`?s=xhs` 小红书、`?s=qr` 线下码），stats 里就能分清渠道（记成 `ref:标记`）。

### 价格表（改价必须七处一起改）

只有 `thesis` 一页明码标价，其余三项服务维持「按需报价、先免费咨询」。

| 档位 | 价格 | 口径 |
|---|---|---|
| 书面开题诊断 | **免费**（每人一次） | 发来题目或现有稿子，48 小时内回一页纸书面意见：题目怎么收、框架怎么搭、下一步先改哪儿 |
| 修改指导 | **¥100 / 千字**，¥300 起 | 按客户稿件字数计，不足 3 千字按 3 千字算。开题 / 单章 / 全稿同一规则，含逐段批注 + 修改方案讲解 + 改后复看 1 轮。示例：开题 5 千字 ¥500、初稿 1 万字 ¥1000、全稿 3 万字 ¥3000 |
| 全程陪跑 | **¥4999 起** | 选题到答辩按周推进、固定过稿，不再单篇算字数 |

2026-08 改版：原「单次咨询」「开题打磨包」两个固定价位已下架（旧价 299 / 1499，站内已无残留），统一改为「免费实物诊断 + 按字数计费」——头 14 天 121 次访问 0 次复制微信号，瓶颈在联系转化环节，所以 CTA 从「聊一聊」改成「领实物」。论文相关 CTA 文案统一为**「免费领书面开题诊断」**。

同一个价格散落在七个地方，**改价时七处一起改，改完全局搜 `¥` 核对**：

| # | 位置 | 内容 |
|---|---|---|
| 1 | `thesis.html` | 「明码标价」三张卡 + `<meta name="description">` + Service JSON-LD 的 `offers` + FAQPage JSON-LD |
| 2 | `index.html` | 「工作室也能帮你做这些」里论文条目的价格提示 |
| 3 | `assets/contact.js` | 论文页备注词（`remark` 映射里的 `thesis`） |
| 4 | `llms.txt` | 页面清单里的 thesis 一行、「服务事实速查 → 论文写作指导」、「常见问题要点」 |
| 5 | `llms-full.txt` | 「服务详情 → 论文写作指导」段 |
| 6 | `assets/cta-bar.js` | 悬浮条论文文案（`msgs.thesis`，跟随「免费领书面开题诊断」口径；不写具体数字） |
| 7 | 本表 | 上面两张表 |

文案一致性：页内 HTML 的 FAQ 与 JSON-LD 的 `FAQPage` 必须一一对应（结构化数据要和可见内容一致，否则富媒体结果会被判违规），改一处必须同步改另一处。

### 还需要手工做的（代码里做不了）

1. **www 跳转**：`www.fangtuo.top` 目前直接返回 200，和主域内容重复。Cloudflare Pages 的 `_redirects` 只能按路径匹配，不能按域名，需要在 Cloudflare 面板加一条 Redirect Rule：`www.fangtuo.top/*` → `https://fangtuo.top/$1`（301）。canonical 已指向主域，属于兜底，但最好还是跳一下。
2. **提交站长平台**：Bing Webmaster Tools 和百度搜索资源平台各提交一次 sitemap。国内多数 AI 搜索产品的检索层就是百度/必应/搜狗的索引，进不了这些索引，AI 里就不可能被召回。
3. **攒站外引用**：这是目前最大的短板——全站没有任何外部链接指向。AI 搜索的召回严重依赖第三方提及，光靠站内优化到不了。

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
2. **自建漏斗**：`assets/analytics.js` 把匿名事件发到 ntfy.sh 公共通道；GitHub Actions（`.github/workflows/collect-stats.yml`）每 6 小时拉取聚合到 `data/stats.json` 并自动重新部署；stats.html 读取渲染漏斗、近 14 天明细、页面排行与来源

   主漏斗：`pv` → `scroll_50`（看到页面一半）→ `cta_click`（label 区分 hero/nav/price/bar）→ `wechat_view`（见二维码）→ `wechat_copy`（复制微信号，最强线索信号）
   补充事件：`scroll_90`、`qr_press`（长按二维码）、`wechat_open`、`tel_click`、`share_click`、`service_click`、`blog_click`、`article_read`

   **新增事件必须同步加进 `scripts/collect_stats.py` 的 `KNOWN` 集合**，否则聚合时会被当未知事件丢弃。
3. **实时兜底**：stats.html 底部的「近 12 小时」直接读 ntfy 事件通道，不受 6 小时聚合间隔影响（通道只保留 12 小时）
4. **可选叠加**：注册百度统计 / Clarity 后把 ID 填入 `assets/analytics.js` 顶部即可同时启用

手动立即更新数据：仓库 → Actions → 「Collect stats」→ Run workflow。

### ⚠️ 解读数据之前：先看够不够解读（2026-08-05 补）

**别对个位数做解读。** 满足下面两条之前，数据只用来判断「渠道有没有跑通」，不要拿来推 UX 结论、更不要据此改版：

- 单周**真实** PV ≥ 100（不含自测；`?notrack=1` 之后的口径）
- 且非 `direct` 来源 ≥ 30%（`direct` 里混着微信转发过来的熟人，全是 direct 说明还没有陌生流量）

**自己的每台设备都要打开一次 `https://fangtuo.top/?notrack=1`**（手机、电脑、iPad 各一次，永久排除，`?notrack=0` 恢复；换设备或清了浏览器数据要重打）。08-03 那次埋点自测就是没排除，10 次访问点满了全站每一类元素，把当天整天的数据废掉了。stats.html 漏斗上方的门槛卡片就是按这两条自动判定的。

复盘详见分析分支 `claude/website-conversion-analysis-emo0ku` 的 `docs/conversion-review-2026-08-05.md`。

### 转化诊断与改版依据（2026-08-03）

> **⚠️ 这一节的前提后来被推翻了，保留只为记录改动来由，不要再当依据用。**
> 08-05 复盘发现：**站点所有的点击事件都是 08-03 那次埋点自测产生的**（全部落在 08-02 22:00 → 08-03 03:37 一个后半夜窗口里，10 次 PV 打出 12 次点击），真实访客的点击 17 天里是 **0 次**。
> 而且 135 次 PV 里 `direct` 占 83%——微信内打开外链会剥掉 referrer，这批基本就是自己转发出去的熟人。**熟人早就有你的微信，本来就不会去点「复制微信号」**，所以下面「27 次见码 → 0 次复制 ⇒ 联系区有问题」的推论站不住，修的可能是不存在的病。同一个「121/131 次访问 0 次复制」也是 08-05 论文定价改版（「瓶颈在联系转化环节」）引用的依据，同样的保留意见适用——改动本身未必错，但验证要等真实流量。
> 真正能读出来的只有一条：一次微信转发带来 111 次访问，10 天衰减到 0——**转发是事件，不是渠道**。现在的瓶颈是没有流量，不是转化。

基于 07-20 ~ 08-03 的数据：131 次访问、27 次看到二维码（20.6%）、0 次复制微信号。头 14 天里 `cta_click` / `service_click` / `blog_click` / `article_read` 全为 0。已用 Playwright 逐个事件验证埋点本身正常（点击、滚动、复制都能正常上报），所以这些 0 不是埋点坏了——但**「不是埋点坏了」不等于「是行为信号」**，见上面那段。

当时的三个结论和对应改动：

| 问题 | 数据 | 改动 |
|---|---|---|
| 到了联系区也加不上 | 27 次见码 → 0 次复制 | 手机看不了自己屏幕上的码，微信号又是小字。`assets/contact.js`：复制升级为主按钮 + 复制后给四步指引 + 打电话兜底 + 二维码提示按环境分流 |
| 首页是死胡同 | 首页吃掉 110/131 PV，服务页合计 16，博客长期为 0 | CTA 文案从「加微信」改为「免费咨询」（降低承诺）；新增 `scroll_50/90`，先测出是「没看到 CTA」还是「看到了不点」再动版式 |
| 获客只有一次性微信转发 | 绝大多数访问无 referrer（微信内打开会剥离），搜索引擎合计个位数 | 首页加转发钩子（微信内引导点「···」，微信外走系统分享 / 复制链接），记 `share_click` |

`assets/contact.js`：全站联系区（`#wechat`）的转化增强，运行时统一改造 17 个内容页（首页 + 4 服务页 + 博客列表 + 11 篇文章） —— 「复制微信号」升级为整行主按钮、复制后就地展开「去微信怎么加」四步指引、非微信环境补「打开微信 / 直接打电话」、备注词按页面自动生成（辅导 / 论文诊断 / 建站 / 调研；首页主推论文，也记「论文诊断」）。**改联系区文案在这一个文件里改，不要逐页改 HTML。**

二维码提示按环境给「真能走通」的那条路：

| 环境 | 提示 |
|---|---|
| 微信内置浏览器 | 长按二维码 → 识别图中二维码 |
| 手机浏览器（非微信） | 手机扫不了自己屏幕，走「复制微信号搜索」，或长按二维码存到相册 → 微信「扫一扫」→ 右上角相册 → 选图识别 |
| 电脑 | 手机微信「扫一扫」扫屏幕上的码 |

下一轮看数：重点看 `wechat_copy` 是否从 0 起来、`scroll_50` 和 `cta_click` 的比值（判断是曝光问题还是文案问题）、`cta_click` 的 label 分布（hero / nav / price / bar 哪个位置有效）。

### 底部悬浮咨询条（2026-08-05 移植上线）

`assets/cta-bar.js`：全站底部常驻的「一句话 + 免费咨询」悬浮条，17 个内容页都引用（`404.html` / `stats.html` 不引用，脚本本身也会在没有 `#wechat` 的页面上自动不注入）。早期只存在于默认分支，这次按生产分支现状重写后移植上线。

为什么要有它：08-03 改版后移动端出现很长的**无 CTA 区间**（iPhone 13 视口实测）：首页 4.8 屏里 CTA 只在 0.4% / 11.6% / 87.9% 三处，中间 76%（约 3.7 屏）完全没有可点的入口；`tutoring` / `thesis` 也各有 3 屏左右的空白。悬浮条就是补这段。

- **行为**：向下滚过 40% 屏高出现；滚到联系区 `#wechat` 附近自动隐藏，不挡二维码
- **埋点**：点击走 `href="#wechat"` + `data-cta="bar"`，analytics.js 自动记成 `cta_click:bar`，不需要改 analytics.js
- **文案**：按页面自动匹配（辅导 / 论文 / 建站 / 调研 / 博客按文件名兜底到对应服务 / 首页通用），**改文案在这一个文件里改，不要逐页改 HTML**
- **价格口径**：论文文案跟随「免费领书面开题诊断」的统一说法（已列入上面价格表的改价联动表，第 6 行）；其余页面不提具体价格，只说「免费 / 先聊」
- **窄屏约束**：两行都是 `nowrap` + `ellipsis`，320px 下第一行控制在 12 个汉字内才不会被截断

### 来源识别（怎么看有没有 AI 搜索导流）

每条 pv 事件带三个来源字段：`r` = referrer 域名，`q` = 落地页的 `utm_source`/`from`/`ref` 参数，`s` = 归一化后的来源分类。

之所以要单独看 `q`：AI 回答里给出的外链通常带 `utm_source`（ChatGPT 是 `?utm_source=chatgpt.com`，Perplexity 是 `?utm_source=perplexity`），而豆包/Kimi/元宝这类 App 内置浏览器**不发 referrer**——只看 referrer 会把 AI 流量整批错记成「直接访问」。

`s` 的取值：`ai:ChatGPT` / `search:百度` / `social:小红书` / `ref:域名或渠道标记` / `internal` / `direct`。识别名单在 `assets/analytics.js` 顶部，`scripts/collect_stats.py` 里有一份同规则的兜底（给没有 `s` 字段的老事件用）。stats.html 顶部的「AI 搜索导流」卡片就是按 `ai:` 前缀汇总的。

补充（2026-08-03 起）：

- **App 内打开按 UA 兜底**：微信/小红书/抖音等 App 内置浏览器打开外链基本不带 referrer，光看 referrer 会把这部分（国内流量的大头）错记成 `direct`；现在按 UA 认成 `social:微信` 等。
- **会话与访客维度**：pv 事件带 `n`（=1 表示本会话第一页）、`v`（new/ret 新老访客）、`d`（m/d 手机/桌面），聚合成 stats.json 的 `visits` / `devices`，stats.html 显示会话数、新访客占比、手机端占比。「来源构成」仍按 PV 计，站内翻页会落进 `internal`，看会话规模以 `visits.total` 为准。
- **不统计自己**：本地预览（localhost/内网 IP）和 `*.pages.dev` 预览域名自动不上报；自己的每台设备打开一次 `fangtuo.top/?notrack=1` 即永久排除（存 localStorage，`?notrack=0` 恢复；换设备或清浏览器数据后要重新打一次）。

### ⚠️ 分支拓扑（改动 workflow 前必读）

| 分支 | 作用 |
|---|---|
| `claude/tonyfang-top-deployment-j1ogbk` | **线上部署源**，Cloudflare Pages 从这里构建 fangtuo.top。代码与数据的唯一真实来源 |
| `claude/design-project-import-yqglix` | 仓库默认分支，**不部署**。只用来触发 `schedule` 类型的 workflow |

GitHub Actions 的 `schedule` **只在默认分支触发**，所以定时采集必须由默认分支发起；但站点是从生产分支部署的，数据得写回生产分支才看得到。

**已修（2026-08-03）**：默认分支上的 `.github/workflows/collect-stats.yml` 里 `checkout` 的 `ref:` 改为指向生产分支——定时任务仍由默认分支触发，聚合结果直接提交回生产分支，Cloudflare 随即重建。所以**默认分支的 `data/stats.json` 已停止更新**，看数据只看生产分支这份。

如果以后把仓库默认分支直接改成生产分支（Settings → Branches），记得把那个 `ref:` 改回来或删掉，否则等于绕了一圈。

`push` 事件不受这个限制，所以 `indexnow.yml` 放在生产分支上能正常触发。

⚠️ **不要把 `claude/design-project-import-yqglix` 或从它派生的分支合进生产分支**：默认分支上的 `assets/analytics.js` 是旧版（没有 utm/来源识别、`service_click` 正则还要求 `.html` 结尾），合过来会把生产分支的改动覆盖掉。要移植改动请逐项重新落，不要整分支合并。

## 说明

- 联系方式：微信 15900858511（`assets/wechat-qr.png` 为真实二维码）；邮箱 115900858511@163.com
- 标题字体 Noto Serif SC（Google Fonts）配 `Songti SC`/`SimSun` 系统兜底
- 博客文章位于 `blog/`，新增文章后：在 `scripts/gen_sitemap.py` 的 `PAGES` 里加一行并跑一次生成 `sitemap.xml`，同时同步 `llms.txt` / `llms-full.txt`
