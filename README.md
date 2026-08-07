# 方拓个人工作室官网

> ## ✅ 这个分支就是线上
>
> 本分支 `claude/tonyfang-top-deployment-j1ogbk` 由 Cloudflare Pages 构建 **https://fangtuo.top/** ，
> push 即上线。**改代码就在这个分支改。**
>
> 仓库的默认分支是 `claude/design-project-import-yqglix`，它**不部署**，只用来让 GitHub Actions 的
> `schedule` 能触发（schedule 只在默认分支生效）；内容从本分支定期同步过去，两次同步之间会落后，
> 一切以本分支为准。往默认分支推东西，线上不会有任何变化——这个坑已经踩过一次
> （三篇择校文合进默认分支后当成「已上线」，实际线上一直没有）。
>
> 默认分支的 README 顶部有一段与此对应的「本分支不部署」提示。**同步时那段提示不要带到本分支来**
> ——它写的是默认分支的情况，出现在这里就是假的。
>
> **待办**：把仓库默认分支改成 `claude/tonyfang-top-deployment-j1ogbk`（Settings → General →
> Default branch）。改完之后 schedule 直接在本分支触发，那个分支、那段提示和定期同步都不再需要。
> 注意**只设默认、不要重命名分支**——Cloudflare Pages 的构建分支是按名字订阅的。

**线上地址**：https://fangtuo.top/ （自定义域名，Cloudflare Pages 托管，push 到 `claude/tonyfang-top-deployment-j1ogbk` 分支即自动构建上线）

## 页面

| 文件 | 页面 |
|---|---|
| `index.html` | 首页（**主推论文指导**，2026-08 起；导航菜单、四站服务、关于我、评价轮播、文章列表。家长走首屏分流条进 `tutoring`） |
| `tutoring.html` | 拓基 · 初中全科辅导 |
| `thesis.html` | 拓题 · 论文写作指导 |
| `website.html` | 拓站 · 网站全栈开发 |
| `research.html` | 拓市 · 数据调研 |
| `blog/index.html` | 边做边写 · 博客列表（35 篇，按分类分四区：中考 20、论文 7、建站 4、数据 4；顶部最近更新条 + 常驻筛选条，成组的文章收成一张系列卡）。列表内容由脚本生成，见下节 |
| `404.html` | 品牌化 404 页（Cloudflare Pages 自动启用） |
| `ku/index.html` | 苦集灭道科普页，独立子域名 https://ku.fangtuo.top/ ，与工作室业务无关，不进导航也不进 sitemap |

## 博客：注册表 + 生成脚本

一篇文章要出现在 6 个地方（列表卡片、列表页 JSON-LD、sitemap、`llms.txt`、`llms-full.txt`、对应服务页的笔记板块）。以前靠手工同步，漏过三次：三篇择校文只进了列表页和 sitemap；整批文章合进了不部署的默认分支，线上一直没有；首页同一个板块一处写「全部 35 篇」、另一处写「共 27 篇」（校验只认 `?cat=` 形式的计数，裸 `/blog/` 的没人管）。现在**文章信息只写在 `data/posts.json`，凡是能从注册表算出来的一律不许手写**。

```bash
python3 scripts/gen_blog.py       # 改完注册表跑这一条，它会顺带调 gen_sitemap.py
```

脚本重写这几处，**不要再手改**（HTML 里有 `posts:start/end`、`series:start/end`、`notes:start/end` 标记）：

| 位置 | 生成内容 |
|---|---|
| `blog/index.html` | 篇数、分类筛选条、最近更新条、四个分区的文章卡片与系列卡 |
| `blog/index.html` `<head>` | Blog JSON-LD（按日期倒序） |
| `blog/<slug>.html` | 系列文章正文末尾的系列导航（篇数、当前篇自动标出） |
| 5 个服务页 | 「实操笔记」板块整块（推荐位在注册表 `pages` 里挑，计数算出来） |
| `llms.txt` | 「## 实操笔记（博客）」整节 |
| `sitemap.xml` | 全量重新生成（博客部分也读注册表） |

### 列表页按分类分区，不是一条时间流

四个板块面向四拨**互不重叠**的读者：家长（中考 20 篇）、写论文的学生（7 篇）、
小生意主（建站 4 篇）、做小红书的（数据 4 篇）。按时间混排等于让每个人滑过
大部分与自己无关的内容；同主题的文章还会被日期打散——论文 7 篇曾散落在 6 个位置，
读完一篇找不到相邻的。

现在列表按分类分成四个区，区内**先系列卡后散篇**，各自按日期倒序。
分区标题给出板块名、篇数和一句定位（`categories[].blurb`），不用滚也知道站里有什么。
筛选条常驻在页头下方（sticky），随时能跳板块；点某一类就只留那个分区，
`/blog/?cat=tutor` 这种深链同样生效——服务页就是这么跳过来的。

分区排版把时间顺序打散了，所以顶部单独留一条**最近更新**补回「有什么新的」。
它跨分类，两条去重规则防止它变成下面分区的复读机：整组文章只占一行、每类最多两行；
筛到单个分类时整条隐藏。

### 系列卡：把被压平的层级还原出来

35 篇平铺成 35 张等重卡片时，读者读不出结构——比如 2026 中考那一批，
「真题与各科解析总览」是入口，它下面挂着 5 篇逐题精讲和 4 篇分科复盘，
其中「理化分科导航」又是物理/化学/跨学科三篇的父页。这层关系在时间流里完全看不见。

现在成组的文章收成一张**系列卡**：卡片标题是这一组，卡内按小节列出各篇。
35 篇的链接一个不少，没有折叠隐藏。系列卡排在所在分区的最前面——
它是整组文章的入口，比任何单篇都更该先被看到。

在 `data/posts.json` 里配：

```jsonc
"groups": [
  { "id": "zhongkao2026", "name": "2026 上海中考真题与复盘", "cat": "tutor",
    "lead": "shanghai-zhongkao-2026-zhenti",   // 组的入口文章
    "leadKind": "overview",                    // 入口确实是一篇总览 → 卡片标题可点、它不再重复列出
    "blurb": "……", "sectionOrder": ["逐题精讲", "分科复盘"] }
]
```

`leadKind` 省略或写 `"none"` 时（比如择校三部曲，第一篇只是第一篇、不是总览），
卡片标题不做链接，成员全部列出。组员在 `posts` 里加 `"group": "<id>"`，
可选 `"groupSection"`（归到哪个小节）和 `"navTitle"`（卡内短名，正文标题太长排不下）。

### 服务页的「实操笔记」板块

推荐位是人工挑的，但**挑哪几篇写在注册表 `pages` 里**，HTML 由脚本生成——
原先五个页面各自硬编码，形态互不统一，计数也没人管（首页那个「27 篇」挂了很久）。

```jsonc
"pages": {
  "research.html": {
    "heading": "调研实操笔记", "cat": "data",       // cat 决定「全部 N 篇 →」链到哪个筛选
    "lead": "方法都是公开的，先拿去自己用",
    "picks": [
      { "slug": "xiaohongshu-topic-data", "tag": "选题",
        "title": "小红书选题怎么用数据验证" }        // title 可选，覆盖成一行放得下的短标题
    ]
  }
}
```

`tag` 写**主题**（选题 / 采集 / 清洗 / 监测），不要写分类名——「调研实操笔记」板块里
每行都标「数据」，那个标签等于没标。首页 h1 面向写论文的学生，所以 `picks` 只放论文，
中考/建站/数据各在 `more` 里带一条（小一号、不加粗的次要位）。

各服务页的板块指向对应分类的筛选结果（`/blog/?cat=data` 等），不是混排的全量列表；
首页的板块是站点索引，保持指向 `/blog/`。

跑完会自查，有问题就列出来并以非 0 退出：正文文件在不在、`llms-full.txt` 的全文摘要补了没、
注册表 `summary` 空没空、系列序号连不连续、**正文 h1 与 JSON-LD headline 跟注册表标题一致否**、
`date` 格式对不对、组的 `lead` 在不在组内、组员分类统一否、`groupSection` 有没有先声明、
推荐位的 slug 存不存在、分类板块有没有混进别类的文章、
**全站每一处「N 篇」（`?cat=` 的和裸 `/blog/` 的）算得对不对**。

新增一篇文章的完整流程：

1. 写 `blog/<slug>.html` 正文
2. 在 `data/posts.json` 的 `posts` 里加一条
   （字段：`slug` / `title` / `date` / `cat` / `excerpt` / `summary`；配了图解的加 `tag: "图"`；
   成系列的加 `series` + `seriesIndex` + 可选 `navTitle`。列表右侧的日期从 `date` 派生，
   不用手写；同日期的文章按数组顺序排）
3. 想让它进某个服务页的推荐位，就往 `pages.<页面>.picks` 里加一条
4. `python3 scripts/gen_blog.py`
5. 按它的提示把 `llms-full.txt` 的全文摘要补上（长文，脚本只提醒不代写）

## 两个 Pages 项目

同一个仓库、同一个生产分支，在 Cloudflare 上挂了两个 Pages 项目：

| 项目 | 构建输出目录 | 域名 | 触发路径 |
|---|---|---|---|
| `fangtuo` | 仓库根目录 | fangtuo.top、www.fangtuo.top | `*`（任何改动都构建） |
| `ku-fangtuo` | `ku` | ku.fangtuo.top | `ku/*`（只有改 `ku/` 才构建） |

`ku-fangtuo` 把 `ku/` 当成站点根目录，所以 `ku/index.html` 就是 ku.fangtuo.top 的首页。
`path_includes` 限定成 `ku/*`，`collect-stats.yml` 每小时写回 `data/stats.json` 时不会白白触发一次构建。

副作用是同一份内容在 fangtuo.top/ku/ 也能访问。页面里的 canonical 指向 ku.fangtuo.top，
搜索引擎会归到子域名那一份，主站这份不做入口、不放链接。

子域名的 DNS 是一条 CNAME：`ku` → `ku-fangtuo.pages.dev`，走 Cloudflare 代理（橙云）。
换项目名或删项目之前记得先处理这条记录，否则子域名会指向一个不存在的 Pages 项目。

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

### 桌面端体验增强（2026-08-06 上线）

`assets/desktop.css`：全站 19 个页面（含 404 / stats）都在 `</head>` 前引用，只在 **≥900px 视口**生效，移动端零影响。背景：全站是移动优先单列布局，正文容器内联样式写死 `max-width:375px`，桌面浏览器里是灰底上一条窄条。

- **正文列**：375px → 640px（中文约 33 字/行，仍是舒适阅读宽度），加边框线与更深投影做出"纸面"感
- **区块留白**：左右内边距 22px → 48px，选择器 `[style*="padding"][style*="22px"]` 只命中标准区块，不误伤 404 logo（`margin-bottom:22px`）、首页数据行（30px）等
- **悬浮条**：`cta-bar.js` 里给内层加了 `id="ft-cta-bar-inner"`，桌面下跟随 640px 列宽并做圆角上沿
- **二维码**：`#wechat` 里 132px 的码放大到 160px（桌面场景是隔屏拿手机扫，大一档更好扫）
- **注意**：内联样式优先级高于外部表，所以这份文件里全部用 `!important`；新加页面记得引用它，新区块沿用 22px 左右内边距即可自动适配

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
- 博客文章位于 `blog/`，新增文章后只改 `data/posts.json` 再跑 `scripts/gen_blog.py`（它连着生成列表页、服务页笔记板块、`llms.txt` 和 `sitemap.xml`）；`llms-full.txt` 的全文摘要要手写，脚本会提醒
