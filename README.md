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
| `index.html` | 首页（**主推中考边读边练**，2026-08-10 起；此前主推中考辅导，更早主推论文）。2026-08-14 起首页正文**只留练习**，而且**版块标题就是页面的 h1**（「上海中考边读边练」，跟 title 对齐）：导航条 → 标题加两行说明（第二行的「第一次学情诊断免费」文字链带 `data-cta="hero"`，漏斗口径不断）→ 学科条 → 进度行 → 按科分节的课程表（脚本生成）→ 主张一句 → 数字 → 为什么找我 → 评价 → 转发钩子 → 联系区。原来首屏是徽章药丸、主张标题、说明、版块标题、「怎么用」卡片五条横带，第一份材料要滑到第二屏；现在说明里顺手讲掉「答案收在按钮后面」，那张卡就不要了，主张挪到讲人的那一段前面。中考干货 / 一对一辅导 / 实操笔记只走导航条和页脚；论文/建站/数据只在页脚 |
| `tutoring.html` | 拓基 · 初中全科辅导，**这一页管「谈」**。顺序：导航条 → Hero（CTA 下有指向 `/zhongkao#xuefa` 的方法链接）→ 方法链接卡 → 边读边练入口卡 → 适合谁（「方法有了还是卡？」）→ 我会做这几件事 → 我自己是怎么考过来的 → **什么情况下才值得找我**（三条劝退式判断）→ 怎么开始 → 实操笔记 → FAQ → 定价 |
| `zhongkao.html` | 上海中考学习干货合集，**这一页管「读」**，也是**分享海报的扫码承接页**。32 篇中考文章按四组编排（五科自学方法 / 2026 真题与复盘 / 择校三部曲 / 政策与规划），**全站唯一一份五科方法目录**在 `#xuefa`。练习材料不在这一页，只有一张指向首页的入口卡，三页分工见下。海报流量带 `?s=poster`，stats 里记 `ref:poster` |
| `zhongkao-poster.html` | 分享海报的截图源页面（375×667 画布），noindex、不进 sitemap、不挂统计脚本。产出物是 `assets/zhongkao-poster.png`，重新生成见「海报再生成」一节 |
| `lianxi/*.html` | 边读边练 · 练习材料（份数以 `data/practice.json` 为准，课程表按英语在前、语文三块合成一组的顺序排）。整页由脚本从 `data/practice/*.json` 生成，**不要手改**，见下节。完整课程表在**首页**的「边读边练」，`zhongkao` 只留一张入口卡 |
| `thesis.html` | 拓题 · 论文写作指导 |
| `website.html` | 拓站 · 网站全栈开发 |
| `research.html` | 拓市 · 数据调研 |
| `blog/index.html` | 边做边写 · 博客列表（47 篇：中考 32、论文 7、建站 4、数据 4；顶部按分类筛选，成组的文章收成一张系列卡）。列表内容由脚本生成，见下节 |
| `404.html` | 品牌化 404 页（Cloudflare Pages 自动启用） |
| `ku/index.html` | 苦集灭道科普页，独立子域名 https://ku.fangtuo.top/ ，与工作室业务无关，不进导航也不进 sitemap |
| `glueball/index.html` | 胶球科普页 https://fangtuo.top/glueball/ ，讲 BESIII 确认的 X(2370)。同样与工作室业务无关，不进导航也不进 sitemap，只作为可以转发的单页 |
| `cycle/index.html` | 利率 · 泡沫 · 黄金科普页 https://fangtuo.top/cycle/ ，讲加息杀泡沫的两条管道、黄金跟随的实际利率、四个阶段各自的赢家。同上，不进导航也不进 sitemap |

### 三个中考页面的分工：首页练、zhongkao 读、tutoring 谈（2026-08-10 定）

一句话记法就是标题这七个字。加内容之前先对号，别把同一块内容复制到三个地方。

| 页面 | 唯一任务 | 主体内容 | 不放什么 |
|---|---|---|---|
| `/` | **练** | 13 份材料的课程表，本机进度打勾 | 五科方法完整目录、服务细节、另外三项服务 |
| `/zhongkao` | **读** | 32 篇文章总目录，五科方法目录唯一的一份（`#xuefa`） | 练习课程表（只留入口卡） |
| `/tutoring` | **谈** | 我是谁、怎么带、什么情况值得找、流程、FAQ、定价 | 五科方法完整目录 |

为什么要专门记一笔：定这条规矩之前，「五科自学方法」这个板块在 `index.html`（69 行）、
`tutoring.html`（68 行）、`zhongkao.html`（16 个链接）**同时存在三份**，前两份的 12 个
链接完全一样。练习区的入口卡也是三个页面各有一张。结果三页都在讲中考、都在互相指，
读者不知道该待在哪一页，搜索引擎那边三个 URL 还在抢同一批词。

现在只留一份，另外两处改成卡片指过去。要在方法目录里加文章，改 `zhongkao.html` 的
`#xuefa` 那一块，改完不用同步别处。

四个主页面（`index` / `zhongkao` / `tutoring` / `blog/index`）的 header 正下方都有同一条
`.sitenav` 导航条（样式在 `assets/shell.css`），四项：边读边练 / 中考干货 / 一对一辅导 /
实操笔记，当前页那项写成 `<span aria-current="page">` 不做成链接。这一条是写死在四份
HTML 里的，站点只有四个主页面，不值得再写一个生成器；**新增主页面时四处都要补一项**。

### 页面顺序为什么是价值在前（2026-08-09 定）

中考主页（首页与 `tutoring`）统一按「先教自学、再接住练不动的人」排板块，方法目录压在服务介绍上面。这不是排版偏好，是按几条成熟的营销结论落的：

1. **内容营销 / 集客式获客**：辅导是高信任、长决策周期的服务，家长先判断「这人懂不懂」，再判断「要不要花钱」。公开的方法文章就是能力证明，比「为什么找我」三行形容词有说服力。Marcus Sheridan《They Ask, You Answer》的核心操作就是把客户的疑问（包括「我能不能不请你」）先答透，答得越坦白，留下的线索质量越高。
2. **互惠与权威（Cialdini《影响力》）**：先收下十几篇能直接用的方法，家长再来咨询时心理上已经欠了一次人情，而写得出方法本身就是权威信号。两条都要求价值先给、给在明处。
3. **承诺阶梯（登门槛）**：读一篇方法 → 带孩子照着练 → 免费学情诊断 → 付费课。每一步承诺都比上一步大一点，页面顺序就是这架梯子，服务卡只在「练不动」的台阶上出现。
4. **自筛降噪**：能靠方法自己解决的家庭本来就不是客户，早点放走省双方时间；被三条判断（说不清错因 / 三周没变化 / 会做讲不出）筛进来的，才是辅导真正能帮到的。

有意保留的两个例外：导航栏「免费咨询」按钮和底部悬浮条不动，给带着明确意图来的访客留直达通道；hero 的「免费约学情诊断」降级成次按钮但不删，仍带 `data-cta="hero"`，转化漏斗的口径不断档。改这两页板块顺序时先对着这一节想清楚再动。

## 博客：注册表 + 生成脚本

一篇文章要出现在 6 个地方（列表卡片、列表页 JSON-LD、sitemap、`llms.txt`、`llms-full.txt`、对应服务页的笔记板块）。以前靠手工同步，漏过两次：一次是三篇择校文只进了列表页和 sitemap，另一次更彻底——整批文章合进了不部署的默认分支，线上一直没有。现在**文章信息只写在 `data/posts.json`，派生内容一律由脚本生成**。

```bash
python3 scripts/gen_blog.py       # 改完注册表跑这一条，它会顺带调 gen_sitemap.py
```

脚本重写这几处，**不要再手改**（HTML 里有 `posts:start/end`、`series:start/end` 标记）：

| 位置 | 生成内容 |
|---|---|
| `blog/index.html` | 篇数、分类筛选条（计数按实际条目算）、文章卡片列表与系列卡 |
| `blog/index.html` `<head>` | Blog JSON-LD |
| `blog/<slug>.html` | 系列文章正文末尾的系列导航（篇数、当前篇自动标出） |
| `llms.txt` | 「## 实操笔记（博客）」整节 |
| `sitemap.xml` | 全量重新生成（博客部分也读注册表） |

### 系列卡：把被压平的层级还原出来

几十篇平铺成几十张等重卡片时，读者读不出结构——比如 2026 中考那一批，
「真题与各科解析总览」是入口，它下面挂着 5 篇逐题精讲和 4 篇分科复盘，
其中「理化分科导航」又是物理/化学/跨学科三篇的父页。这层关系在时间流里完全看不见。

现在成组的文章收成一张**系列卡**：卡片标题是这一组，卡内按小节列出各篇。
当前 47 篇里有 25 篇成组（`zhongkao2026` 10 篇、`xuefa` 12 篇、`zexiao` 3 篇），
收成 3 张系列卡后列表项只有 25 个，但 47 篇的链接一个不少，没有折叠隐藏。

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

系列卡出现在「组内第一篇」原本的位置，所以时间顺序不会被打乱。

跑完会自查，有问题就列出来并以非 0 退出：正文文件在不在、`llms-full.txt` 的全文摘要补了没、注册表 `summary` 空没空、系列序号连不连续、**正文 h1 与 JSON-LD headline 跟注册表标题一致否**、`date` 与 `mmdd` 对不对得上。

新增一篇文章的完整流程：

1. 写 `blog/<slug>.html` 正文
2. 在 `data/posts.json` 的 `posts` 里加一条，**放在你想让它出现的位置——数组顺序就是列表页顺序**
   （字段：`slug` / `title` / `date` / `mmdd` / `cat` / `excerpt` / `summary`；配了图解的加 `tag: "图"`；
   成系列的加 `series` + `seriesIndex` + 可选 `navTitle`）
3. `python3 scripts/gen_blog.py`
4. 按它的提示把 `llms-full.txt` 的全文摘要补上（长文，脚本只提醒不代写）
5. 服务页的「实操笔记」板块是人工挑选的推荐位，需要时手动换（脚本不改它，但会校验：
   引用的 slug 存在吗、分类深链 `?cat=` 有效吗、「全部 N 篇」的 N 对得上吗）

各服务页的板块指向对应分类的筛选结果（`/blog/?cat=tutor` 等），不是混排的全量列表；
首页的板块是站点索引，保持指向 `/blog/`。

## 练习材料：整页由脚本生成

博客讲方法，`lianxi/` 下这批材料是照着方法练的东西。英语晨读用中考词汇写青少年题材的短文，
点生词弹释义，文末生词表能盖住做自测；数理例题按知识点排，解答默认收起，点了才展开，
分步解答分「做什么 / 为什么这么走」两栏。

```bash
python3 scripts/gen_practice.py    # 改完源文件跑这一条，它会连着调 gen_sitemap.py 和 gen_css.py
```

跟博客不同的是，练习页**连正文一起生成**（博客只生成派生列表，正文是手写 HTML）。
之所以这么做：同一份词表要同时出现在正文标注、释义卡数据、文末生词表三个地方，
手写必然对不上。脚本还能做手写做不到的自查，正文里标了 `[7|persuade]` 而词表没有第 7 条，
直接报错退出。

| 位置 | 生成内容 |
|---|---|
| `lianxi/<slug>.html` | 整页（head 元信息、JSON-LD、正文、生词表或例题、CTA、联系区、footer） |
| `index.html` | 首页「边读边练」的学科条 + 课程表（`practice:start/end` 之间） |
| `zhongkao.html` | 练习区的精简入口卡（`practice-brief:start/end` 之间） |
| `llms.txt` | 「## 中考练习材料」整节 |
| `sitemap.xml` / 各页 `css:start/end` | 调 `gen_sitemap.py`、`gen_css.py` |

新增一份材料：

1. 写 `data/practice/<slug>.json`
2. 在 `data/practice.json` 的 `items` 里加一条（`slug` / `subject` / `title` / `navTitle` / `date` / `summary`，数理再加 `point`）
3. `python3 scripts/gen_practice.py`
4. 按提示把 `llms-full.txt` 的摘要补上（脚本只提醒不代写）
5. 标题里若有新汉字，跑一次 `python3 scripts/gen_fonts.py`（子集里没有的字会掉回宋体）

### 首页列表怎么排（2026-08-14 改）

首页那份课程表原来是 34 条等重的单行链接一路铺下来，英语一科占掉 15 条，读者既挑不动
也看不出每份要花多久。现在这样排：

- **学科条**在最上面，科目加份数，点了跳到那一节。三十四条不用从头刷。
- **顺序和分组写在 `subjects` 数组里**。数组顺序就是页面顺序（英语在最前，它占一半）；
  文言 / 现代文 / 作文三块带 `group: "语文"` 和 `groupSlug: "yuwen"`，脚本把它们收进一个
  语文组，组头报总数，三块各自还是独立小节（序号、收起都按小节算）。学科条上语文只占
  一枚，锚点指向组容器。
- **每科只先露 2 条**，其余收进「还有 N 篇」（`OPEN_ROWS`）。尾巴只剩一条时不收
  （`MIN_HIDDEN`），那个按钮比它省下的一行更烦。收起是 `practice.js` 在启动时施加的，
  关掉 JS 三十四条全在页面上。已经打过勾的材料如果落在收起的那截里，脚本会把那一组
  展开，否则进度条说「已练 5 份」而列表上一个勾都看不见。
- **每条底下一行分量**，字数、生词数、题数全部从 `data/practice/*.json` 数出来
  （`item_meta`），不写在注册表里，加材料不用手填也不会对不上。数理化那一行末尾写的是
  考频（`weight` 逗号前半句），不是知识点，因为知识点跟标题基本是同一句话。
- **一份要练多久**写在学科上（`subjects[].pace`），不逐条写。同一科的材料分量本来就齐，
  逐条写等于编三十四个数字。改时长改这一处。

`navTitle` 里不要再写「（16 词）」这类词数，词数由分量行统一给出；十五条英语后面跟着
同一个数字，连着看只剩噪音。

### 源文件的四种形状

阅读型（英语晨读、文言晨读）：`paragraphs` 里每段有正文和 `cn` 对照（英语的正文字段叫
`en`，文言文叫 `text`），正文用 `[序号|词形]` 标注生词，词形可以带词尾变化
（`[5|argued]`），词表里存原形。`words` 每条要有 `id` / `w` / `pos` / `cn` / `eg` /
`core`，另加一个科目专属字段：英语是 `ipa`（音标），文言文是 `source`（课内出处，如
「《孙权劝学》『但当涉猎』」）。释义卡上 `source` 借用的是音标那个槽位（等宽小字），
前端 practice.js 不区分科目。`core` 在英语里分核心词/拓展词，在文言文里分课内/补充。
这一版核心词由写作者手标，脚本只检查字段在不在，不对考纲名单。以后要严格对表，
再补一份 `data/vocab-syllabus.json` 让脚本自动打标。

例题型（数学、物理、化学）：`recall` 是开做之前要能直接说出来的几条，`problems` 每题
要有 `level` / `stem` / `hint` / `steps` / `answer` / `pitfall`，`steps` 每步的 `do` 和
`why` 两栏都得写（缺一个脚本就报错）。化学式的下标用 `<sub>`（H<sub>2</sub>O），
条件和箭头直接写 Unicode（→ ↑ ↓），沿用数理的 `.m` / `.frac`，没有新 CSS。

现代文阅读（`yuedu`）：`passage` 每段一条 `text`，渲染时自动编号，段号是给题目的
「依据」指路用的。`questions` 每题要有 `type`（题型）/ `points`（分值）/ `q` / `hint` /
`keys` / `sample` / `pitfall`。**`keys` 是这一类页面的核心**，把这道题的分按得分点拆开，
每条一个 `p`（这个点要写出什么）加一个 `from`（依据在原文第几段哪一句），可选 `tag` 是
一枚小标签（本义、语境义、手法……）。脚本会检查得分点数不超过分值，超了要么分值写错
了要么点拆太碎，学生照着自评会得出一个假分数。`sample` 是把所有点连起来的满分答案，
`pitfall` 写最常丢的那一个点。

作文（`zuowen`）：`prompt` 是题目，`layers` 必须正好三层（事件层 / 情感层 / 认识层），
每层要有 `name` / `grade`（对应分数段）/ `text` / `why`。`material` 是素材卡，`essay`
每段要有 `text` 和 `note`，`note` 是旁批，写清这一段在干什么（缺一个脚本报错，因为
没有旁批的范文就只是一篇范文，学生照抄不照学）。`checklist` 是改稿自查，至少三条。
范文和阅读题的得分点一样默认收起，共用 `.pbtn` + `.solution` 那套，进度也一样记。

新加例题型科目只要在 `gen_practice.py` 的 `SUBJ_CN` 里补一个名字；新加阅读型科目在
`READING` 字典里补一份文案配置；`yuedu` 和 `zuowen` 各有自己的渲染函数和自查分支。

**英文正文会被转义，数理的题干和解答不转义**——后者要写 `<sup>`、`<sub>`、`.m`、`.frac`
这些排式子的标签。源文件是自己写的，不接受外部输入，所以这么分是安全的。

### 公式不引 MathJax / KaTeX

全站零外部 JS 依赖这条不破，而且一个公式库比整个站的 JS 加起来还大。中考范围的式子
用 `<sup>` `<sub>` 加 Unicode（√ ² ≤ ∠ △ π ⊥ ∽）够写，分数用 `assets/practice.css` 的
`.frac` 两行结构。**`.m` 不要加 `white-space: nowrap`**：加了短式子确实不会断，但
`PD = y_P − y_D = (−x²+2x+3) − (−x+3) = −x²+3x` 这种长式子在 375px 下会顶出版心，
右边一截既看不见也滚不到（例 2 第三步就这么被切掉过）。真需要整行不断的写成 `.m-block`，
那个有自己的横向滚动。

### 课程表放首页、zhongkao 只留入口卡（2026-08-10 定）

页面级的分工见上面「三个中考页面的分工」，这里只说练习材料这一块怎么落。

练习材料是站点主推，所以**完整课程表放在首页**（`index.html` 的「边读边练」），
Hero 主按钮直接锚到它。`/zhongkao` 保留为 32 篇文章的完整目录，练习那一节收成一张
入口卡指回首页。

这么分是为了两页内容不重复。同一份 11 条清单出现在两个 URL 上，等于自己跟自己抢排名；
而 `/zhongkao` 又是线下海报扫码的承接页，印出去的码指向那里，不能动它的地址。

脚本按这个分工写两处，各有各的标记，不要混：

| 位置 | 标记 | 内容 |
|---|---|---|
| `index.html` | `practice:start/end` | 完整课程表（学科条 + 按科分节、带序号和分量、可打勾） |
| `zhongkao.html` | `practice-brief:start/end` | 精简入口卡（只报科目与份数，按钮指 `/#lianxi`） |

站内指向练习区的锚点统一是 **`/#lianxi`**（首页），面包屑、上下篇两端、辅导页入口卡
都用这个。改锚点要全站一起改，`grep -rn "#lianxi"` 一遍。

### 导航与学习进度（2026-08-10 加）

11 份材料刚上线时每一份都是死胡同，进去只能靠后退键出来，页面之间不知道彼此存在，
也看不出跟方法文章是什么关系。补了四层关系之后才有「体系」的样子：

| 关系 | 落在哪儿 | 谁生成 |
|---|---|---|
| 我在整站的哪个位置 | 练习页顶部面包屑（中考干货 › 边读边练 › 数学 › 二次函数） | `crumb()` |
| 这一科有几步、我在第几步 | 页尾同科序列卡（形制抄博客的 `series_nav`） | `series_card()` |
| 下一步去哪 | 序列卡下方的上一篇 / 下一篇，两端换成回版块与换科 | `prev_next()` |
| 读完方法去哪练 | 博客末尾的「去练这几篇」卡 | `write_blog_cards()` |

**方法与练习的配对只写一处**，在 `data/practice.json` 每个 item 的 `method` 字段
（`slug` + 一句话）。博客那边的练习卡由这份字段倒推分组，不再单独维护名单。脚本会校验
`method.slug` 确实存在于 `data/posts.json`，指错了直接非 0 退出。练习页开头原来还有一张
反向的「这套动作出自哪篇」卡，2026-08-12 撤掉了：它排在正文前面，读者还没开始练先被
引走，站长看下来也觉得占注意力。

反向卡写进博客正文的 `practice-link:start/end` 之间，跟 `gen_blog.py` 的
`posts:start/end`、`series:start/end` 互不重叠，两个脚本可以任意先后跑。新的方法文章
要挂练习卡，先在正文 `</article>` 前手工加一次这对标记，之后交给脚本。

**学习进度**存在读者浏览器的 `localStorage.ft_practice_done`（一个 slug 数组），
不上报、不进 analytics。判定标准是**动过手**而不是打开过：展开过解答或盖过词表自测
才算练过，否则这个数字没有意义。展示在三处，练习页顶部的「✓ 已练」徽章、序列卡里
把序号换成勾、`/zhongkao` 版块顶部的「已练 N / 11」加清空按钮。

打勾一律由 JS 在运行时施加，**静态 HTML 不含任何进度状态**，关掉 JS 版块文案是
「共 N 份材料，按每科的顺序练」（N 由脚本填当前份数），仍是一句通顺的话。`/zhongkao` 为此引了一次
`practice.js`，脚本在没有 `.w` / `.solution` 的页面上会自己跳过其余初始化。

### 交互与埋点

`assets/practice.js`（点词、盖释义、展开解答、中文对照、小题）+ `assets/practice.css`。
样式只发给 `lianxi/` 下的页面，注入规则在 `gen_css.py` 的 `with_practice` 判断里，
做法和 `shell.css` 只发给 `.shell` 页面一样。

**收起状态由 JS 在启动时施加，不写死在 HTML 里**。反过来做的话，JS 挂掉或还没加载完，
读者就看不到解答了。现在关掉 JS 重看，正文、生词表、解答、中文对照全都能读到。

新增五个事件：`word_tap`、`gloss_hide`、`answer_reveal`、`variant_open`、`quiz_submit`，
每个每页只记一次（读者点二十个生词是同一个行为）。这五个**已经加进
`scripts/collect_stats.py` 的 `KNOWN`**，以后再加新事件同样要同步，否则聚合时会被丢掉。
这几个信号比 pv 更能说明材料有没有真的被用起来。

## 两个 Pages 项目

同一个仓库、同一个生产分支，在 Cloudflare 上挂了两个 Pages 项目：

| 项目 | 构建输出目录 | 域名 | 触发路径 |
|---|---|---|---|
| `fangtuo` | 仓库根目录 | fangtuo.top、www.fangtuo.top | `*`（任何改动都构建） |
| `ku-fangtuo` | `ku` | ku.fangtuo.top | `ku/*`（只有改 `ku/` 才构建） |

`ku-fangtuo` 把 `ku/` 当成站点根目录，所以 `ku/index.html` 就是 ku.fangtuo.top 的首页。
`path_includes` 限定成 `ku/*`，`collect-stats.yml` 每小时写回 `data/stats.json` 时不会白白触发一次构建。

副作用是同一份内容在 fangtuo.top/ku/ 也能访问。页面里的 canonical 指向 ku.fangtuo.top，
搜索引擎会归到子域名那一份，主站这份不做入口——**站内任何指向苦集灭道的链接都写
`https://ku.fangtuo.top/`，别写 `/ku/`**，否则等于自己给重复内容递了个入口。

子域名的 DNS 是一条 CNAME：`ku` → `ku-fangtuo.pages.dev`，走 Cloudflare 代理（橙云）。
换项目名或删项目之前记得先处理这条记录，否则子域名会指向一个不存在的 Pages 项目。

### 科普页放哪儿

`ku/`、`glueball/`、`cycle/` 都是和工作室业务无关的单页科普，走的路不完全一样：苦集灭道占一个
子域名，胶球和利率黄金直接挂在主站的 `/glueball/`、`/cycle/`。差别只在要不要动 Cloudflare ——
新开子域名得手动建 Pages 项目再加一条 CNAME，挂主站路径推上去就有了。以后再加这类页面，
不想碰面板就照 `glueball/` 的样子来。

共同的约定是这些页都不进导航、不进 `sitemap.xml`、不挂 `analytics.js` 和悬浮咨询条，
靠转发链接传播，不占业务站的关键词位置。哪天想让某一页进搜索，把它加进 `scripts/gen_sitemap.py`
的 `PAGES` 再跑一次脚本就行。

页面自己往回连：首屏一个、页脚一个，两头各一个，中间不打扰读者。
反过来首页也留了一处入口——页脚版权行下面的「业务之外写的」一行（`index.html` 里的 `.aside-link`），
字号 11.5px、颜色比版权行还淡，hover 才显出来。**放在这儿是刻意的**：这几页跟买主服务的人无关，
不该出现在导航或首屏跟四项服务抢注意力；但站内没有任何入口时，它们只能靠转发活着，
连自己回访都找不到路。新增科普页时把这一行补上，别去动导航。

## SEO / AI 搜索

- **⚠️ 仓库文件是公开的**：Cloudflare Pages 把整个仓库根目录发出去了，`README.md`、`scripts/`、`.github/`、`design.md`、`.claude/skills/` 都能直接 `curl` 到（`https://fangtuo.top/README.md` 返回 200）。里面没有敏感信息，问题是**这些中文 markdown 会被搜索引擎收录，跟真正的页面抢排名**。已在 `robots.txt` 加 `Disallow`、在 `_headers` 加 `X-Robots-Tag: noindex` 两层挡住。**以后往仓库里加大段文档或第三方资源时记得同步加规则**——它们默认就是公开的
- `robots.txt`：**线上生效的是 Cloudflare 托管规则 + 本文件**，托管部分被插在最前面。Cloudflare 面板（AI Crawl Control）当前策略为「可搜索、不可训练」：`Content-Signal: search=yes,ai-train=no`，并对 GPTBot、ClaudeBot、Google-Extended、Bytespider、CCBot、Amazonbot、Applebot-Extended、meta-externalagent 这些**训练类**爬虫 `Disallow: /`。检索类爬虫（OAI-SearchBot、ChatGPT-User、PerplexityBot、Claude-SearchBot、Googlebot、Bingbot、Baiduspider）不受限制——「被 AI 搜索引用」这条路是通的，被切断的只是「进训练集」。**要调整放行范围请改 Cloudflare 面板，不要在仓库文件里加显式 UA 分组**（同名 User-agent 出现多组时各家爬虫的合并行为不一致，会产生歧义）。仓库这份只负责禁止抓取 `/stats` 与 `/data/`
- `sitemap.xml`：由 `scripts/gen_sitemap.py` 按 git 提交时间生成（博客部分读 `data/posts.json`），**改完内容跑一次**，避免 lastmod 长期不更新导致爬虫认为无需回访。动过博客就直接跑 `scripts/gen_blog.py`，它会连着把 sitemap 一起生成
- `llms.txt` / `llms-full.txt`：AI 友好的站点摘要，含「服务事实速查」（周期、形式、交付物、保密条款）—— AI 回答里最常被引用的就是这类具体事实
- 每页：canonical、Open Graph（含 `assets/og-cover.png` 分享图）、语义化 h1/h2
- 结构化数据：首页 Person + WebSite + ProfessionalService（含 areaServed 与四项服务的 OfferCatalog）；服务页 Service + FAQPage；博客 Blog + BlogPosting
- **IndexNow**：`d3b0ba86f1400a1397cb2dbb0cbd9f22.txt` 是校验用的 key 文件（内容必须等于文件名里的 key，且能在 `https://fangtuo.top/<key>.txt` 访问到）。`.github/workflows/indexnow.yml` 在每次推送生产分支后把 sitemap 里的 URL 提交给 Bing / Yandex —— ChatGPT 等 AI 搜索的实时检索建立在 Bing 索引之上，新站靠这个比等自然爬取快得多

```bash
python3 scripts/gen_blog.py      # 改完博客：重生成列表/JSON-LD/系列导航/llms.txt/sitemap 并自查
python3 scripts/gen_css.py       # 改完 assets/tokens.css 或 assets/base.css：把共享样式写进各页
python3 scripts/gen_fonts.py     # 新增内容后重新子集化标题字体（然后再跑一次 gen_css.py）
python3 scripts/gen_sitemap.py   # 只改了固定页面时，单独重新生成 sitemap.xml
python3 scripts/indexnow.py      # 需要时手动推一次 IndexNow
```

### 关键词布局（2026-08 起）

每页主攻的搜索词（已写进 title / description / h1 / 正文，改文案时别把词改丢；除 `thesis` 外各页仍不提具体价格，与「降 CTA 承诺」的改版保持一致，价格口径见下方「价格表」）：

| 页面 | 主攻词（交易型） | 长尾（FAQ / 博客接住） |
|---|---|---|
| `index` + `tutoring` | 上海初中一对一辅导、上海中考辅导、初三一对一 | 中考各科学习方法（见 tutoring 行）、名额分配、志愿填报 |
| `thesis` | 毕业论文一对一指导、论文辅导 | 开题报告怎么写、论文选题、盲审、答辩准备、MBA论文 |
| `tutoring` | 上海初中一对一辅导、上海中考辅导、初三一对一 | 名额分配到校/到区、自主招生、中考志愿填报、学情诊断；各科学习方法（中考文言文、现代文阅读、中考作文、错题本、中考数学压轴、中考英语单词/作文、初中物理、初三化学）由「中考五科自学方法」12 篇接住 |
| `website` | 企业官网制作、建站、落地页 | 官网和小程序区别、小生意要不要做网站 |
| `research` | 小红书数据分析、竞品监测、赛道调研报告 | 小红书选题怎么找 |

渠道现实：主机在 Cloudflare Pages（海外、无备案），百度收录慢且少；实际能来的自然流量是 Bing/Edge、Google、夸克/神马 和 AI 搜索（IndexNow 已在推 Bing/Yandex）。微信搜一搜基本只收公众号——博客值得同步发公众号；`research` 的客群主要在小红书站内搜，笔记比 SEO 有用。发出去的链接加 `?s=标记`（如 `?s=moments` 朋友圈、`?s=xhs` 小红书、`?s=qr` 线下码），stats 里就能分清渠道（记成 `ref:标记`）。

### 海报再生成（中考干货分享海报）

朋友转发用的海报图是 `assets/zhongkao-poster.png`（1125×2001），直链 `https://fangtuo.top/assets/zhongkao-poster.png`。它由 `zhongkao-poster.html` 截图而来，二维码指向 `https://fangtuo.top/zhongkao?s=poster`（海报来的访问在 stats 里记 `ref:poster`）。改了海报文案或落地页 URL 后重新生成：

```bash
# 1) 二维码变了才需要重跑（改 URL 时）
pip3 install --user segno
python3 -c "import segno; segno.make('https://fangtuo.top/zhongkao?s=poster', error='m').save('assets/zhongkao-qr.png', scale=16, border=2, dark='#26251F', light='#FFFFFF')"

# 2) 截图出 PNG（要求本地起服务，字体走 /assets/ 绝对路径）
python3 -m http.server 8000 &
NODE_PATH="$(npm root -g)" node scripts/gen_poster.js
```

海报页字体只用自托管衬线和 monospace，任何机器截出来一致；新增标题用字后先跑 `scripts/gen_fonts.py` 再截。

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
| 2 | `index.html` | 「工作室也能帮你做这些」里论文条目的「免费领书面开题诊断」提示（2026-08-09 首页改推中考后论文降为次要条目，只剩这一处口径） |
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

无构建步骤、无外部 JS 依赖，页面自包含（内联样式 + 内联 token/基础样式 + 页尾少量原生 JS）。改样式或博客要跑生成脚本，见上面「样式」与「博客」两节。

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

### 样式：token + 共享基础样式（2026-08-09 重做）

在这之前，全站没有任何 CSS 文件，颜色是 71 个 hex 散在每页 150–190 个内联 `style` 属性里；桌面适配靠外链的 `assets/desktop.css` 用 `!important` 硬压内联样式，且有 6 个页面（`/ku/`、`/glueball/`、`/cycle/` 与三篇择校博客）压根没引它，桌面上还是 375px 窄条。现在收成两份真源 + 一个生成脚本。

```bash
python3 scripts/gen_css.py     # 改完 tokens.css 或 base.css 跑这一条
```

| 文件 | 内容 |
|---|---|
| `assets/tokens.css` | 49 个 token：paper / ink / rule 三组中性色、品牌铁锈红、四项服务各自的主色与两档配色、字体栈、版心宽度 |
| `assets/base.css` | 基础样式、语义标签、焦点环、动效偏好、数字对齐。**全部 46 个页面都要** |
| `assets/shell.css` | `.shell` 版心与三档断点、悬浮条与二维码的桌面适配。只给用 `.shell` 外壳的 43 个页面 |
| `assets/fonts.css` | 自托管标题字体的 `@font-face`（由 `gen_fonts.py` 生成） |
| `scripts/gen_css.py` | 把上面几份写进每个页面 `<style>` 块的 `css:start` / `css:end` 之间 |

`base.css` 和 `shell.css` 原本是一个文件，只发给 `.shell` 页面——结果 `/cycle/`、`/glueball/`、`/ku/` 三个科普页既没有焦点环也没有动效偏好。**无障碍规则跟版心无关，拆开之后人人有份。**

标记之外的规则是各页专属的（首页的 `pulse-cta`、博客的 `.chip`/`.post-card`），脚本不碰。

**为什么内联而不是外链**：全站用内联 `style` 属性，颜色写成 `var(--color-*)`。token 若走外链，请求一旦失败所有颜色同时失效，整页退化成白底黑字的无样式文档——对国内访问是真实风险。内联进 `<style>` 没有这个失败模式，代价是每页多约 2.5 KB。布局与断点内联在同一块里顺带解决了「6 个页面漏引」的问题。

**断点**（`.shell` 版心宽度）：

| 视口 | 正文列 | 左右内边距 |
|---|---|---|
| < 480px | 375px | 22px |
| ≥ 480px | 375px + 投影 | 22px |
| **≥ 768px** | **560px** | **34px** |
| ≥ 900px | 640px（中文约 33 字/行）+ 边框线 | 48px |

768 这一档是这次新加的。原来 375px 一路顶到 900px，iPad 竖屏和多数分屏窗口都落在这个区间里。

**颜色改法**：改 `assets/tokens.css` 里的 token 值，跑 `gen_css.py`，全站生效。**不要**再往页面里写 hex。四个博客分类色在 `data/posts.json` 的 `cats[].color` 字段，也写成 `var(--color-*)`——`gen_blog.py` 把它插值进生成区，写 hex 会在下次跑生成脚本时把 token 冲掉。三个 JS（`analytics.js` / `contact.js` / `cta-bar.js`）运行时注入的 DOM 同样用 token。

**还剩的 `!important`**（`base.css` 里 6 处）：区块左右内边距和二维码尺寸仍要压内联值，因为那些值写在各区块的 `style` 属性上。等下一轮把内联样式收成 class，这几条也能去掉。版心宽度这条已经不需要了——`.shell` 是 class，内联里不再写 `max-width`。

**近似色未合并**：`muted-3`/`muted-4`、`border-2`/`border-3` 这几组肉眼几乎分不出。这次是 1:1 换名的机械迁移，不做合并——合并会改变渲染结果，那样就分不清是迁移出了 bug 还是本来就该这样。`tokens.css` 里标了「可并」的是候选。

### 语义标签（2026-08-09）

在这之前全站 `<header>` `<nav>` `<main>` `<section>` `<footer>` 各 0 次，整站由 `div` 堆成——JSON-LD 和 `llms.txt` 上花了很大力气，但 DOM 本身没有可解析的结构。现在 46 个页面全部有 `<main>`，45 个有 `<header>`（404 页是居中错误页，没有头部），44 个有 `<footer>`。

`<nav>` 只有首页一处，这是对的：其余 45 页的头部只有 logo + 「免费咨询」按钮，站内导航菜单只在首页有。**这本身是个信息架构问题**——读者在博客文章里除了点 logo 回首页，没有别的路径去服务页。这次没动，留作后续。

### 无障碍：焦点可见与动效偏好（2026-08-09）

两条都写在 `assets/base.css` 里，全站生效。

**焦点环**。在这之前全站零 `:focus` 规则，键盘用户只能靠浏览器默认环——而默认环在铁锈红 CTA 上看不清。现在用 `:focus-visible`（鼠标点击不出环，只有键盘 Tab 才出），按背景分两档：

| 元素所在背景 | 环色 | 实测对比度 |
|---|---|---|
| 纸面 | 墨色 `--color-ink` | 14.59:1 |
| 品牌红 `--color-brand` | 纸色 `--color-paper` | 5.21:1 |
| 墨色区 `--color-ink` | 纸色 `--color-paper` | 14.59:1 |

用墨色环压铁锈红只有 **2.80:1**，不过 WCAG 非文本对比度 3:1 那条，所以深色底必须换纸色。焦点环不加过渡——环若淡入，键盘用户在淡入那段时间是没有指示的。

**汉堡菜单改成了真按钮**。原来是 `<div id="menu-toggle">`，键盘完全聚焦不到——而它是全站唯一的导航菜单，等于键盘用户在首页没法导航。现在是 `<button>`，带 `aria-expanded` / `aria-controls`，Esc 收起并把焦点送回按钮。

**动效偏好**。`prefers-reduced-motion: reduce` 时停掉动画。原先只有 `/ku/` 和 `/glueball/` 写了这条，其余 44 页没有，首页 2.6 秒无限脉动的 CTA 和建站页无限闪烁的光标关不掉。

`animation-iteration-count: 1` 必须和 `animation-duration: 0.01ms` 一起设：只压 duration 的话，`infinite` 动画会以每秒十万次空转，比不改还糟。

评价轮播是 JS 驱动的，CSS 媒体查询管不到，所以 `index.html` 里单独读了一次 `matchMedia('(prefers-reduced-motion: reduce)')`，开了就默认停着。

### 首页评价轮播：暂停机制（2026-08-09）

WCAG 2.2.2 要求：自动播放超过 5 秒的内容必须给读者一个停下来的办法。原来是 4.5 秒一翻、无任何暂停手段，指示点还是 `<div>`，键盘完全够不到。现在三层：

1. **暂停键**——真正的开关，点了就一直停着，图标在暂停/播放之间切换（手绘 SVG，不用 emoji）
2. **鼠标悬停暂停**
3. **键盘焦点进卡片暂停**——不然 Tab 到指示点时内容还在自己翻

指示点改成了 `<button>`，带 `aria-label="第 N 条，共 3 条"`，当前项用 `aria-current="true"` 标记（宽度和颜色由 CSS 的 `[aria-current]` 选择器给，JS 只管状态不写样式）。

两个容易踩的点，都在代码注释里写了：

- **暂停键本身不算「读者正在看内容」**。它在卡片内，点播放时焦点就落在它身上；若把它也算进焦点暂停，按钮会显示成播放态却一直不动。
- **`focusout` 早于新目标的 `focusin`**，直接读 `activeElement` 会短暂读到 `body`，在卡片内部 Tab 时轮播会闪一下重启。放到下一个任务里再判就没这个问题。

`aria-live` 跟着状态走：自动翻页时是 `off`（否则每 4.5 秒打断一次读屏），暂停后转 `polite`（这时切换由读者主导，值得播报）。

**已知的小妥协**：加了暂停键之后，**320px** 下最长的两条署名会换成两行（间距已收紧到 8px/6px，360px 及以上都是一行）。换行是平顺的——不重叠、不溢出、文字不截断，指示点底对齐贴着最后一行。

### 五页结构分化（2026-08-09）

**先读 `design.md`**——那是全站锁定的设计系统，改版面之前的第一手资料。

在这之前 `index` / `tutoring` / `thesis` / `website` / `research` 是同一个节奏：首屏 + CTA → 徽章条 → 等宽卡 → 列表 → 评价 → 页脚，四个服务页**每一节都是 `padding:32px 22px 8px`**，章节顺序也一模一样，只换文案和主色。读者连着看两页会觉得是同一页刷新了一下。

现在共用一套视觉系统（字体、色板、CTA 口径、版心、焦点环），各页用不同的结构：

| 页面 | 结构 | 纵向节奏 | 章节标题 | 条目排布 |
|---|---|---|---|---|
| `thesis` | Long Document | 44→38→34→30→26 递减，像翻页 | 每节顶一条细线 | 发丝线清单 |
| `tutoring` | Conversational FAQ | 30→26 均匀收紧 | 悬吊短横 | 左侧竖线，条目连成一段 |
| `website` | Workbench | 36/20/20/40 成簇 | 标题下压一条粗线，像表头 | 虚线分隔的工单行 |
| `research` | Catalogue | 34/24/24/36 分组 | 标题右侧拉线到行尾 | 01/02/03 编号 |

**没动的**：全部文案、信息架构、章节内容、SEO 关键词、价格口径、CTA 文案与位置、JSON-LD。这一轮只换视觉层——README「关键词布局」和「价格表」两节的约束原样有效。

顺带处理掉的：

- **eyebrow 药丸**（五页首屏各一个，如「上海中考 · 初中全科 · 一对一」）。内容全是 h1 和 description 已经说过的词，标签只是在重复。`design.md` 里写了默认不用的理由
- **`✓` 当图标**。四个服务页的「如果你正卡在这里」下面各有四条，行首挂着对号——**对号表示「做到了」，而这几条是读者身上的问题，语义是反的**。改成清单，行首标记不表态。博客里的 `✓` 是核对清单（「能用一句疑问句说清研究问题」），那里对号是对的，没动
- **四张等宽等色的填充卡**。同一个背景色重复四次，压平了条目之间的差别

### 标题字体自托管（2026-08-09）

```bash
python3 scripts/gen_fonts.py     # 改完内容重新子集化
python3 scripts/gen_css.py       # 再把 @font-face 内联进各页
```

原来标题字体是从 `fonts.googleapis.com` 外链的。**访客几乎全在国内，而那个域名在国内基本不通**——等于每个页面都发一次注定失败的请求，多数人一直看的是系统宋体兜底。自托管之后所有人都能看到本来设计的字。

- **可变字体**，一个文件覆盖 `wght 200–900`。原先外链只请求 600/700/900 三个静态字重，而 `/ku/` 的正文声明的是 300/400，一直在拿最近的字重顶替
- **按 unicode-range 拆两段**：`core` 855 字 / 258 KB 是主站标题用字，`ext` 529 字 / 182 KB 只有三个科普页才用到。浏览器只下载本页真正需要的那段——首页和博客只拿 core，`/ku/` 才会两段都拿
- **文件名带内容哈希**，配合 `_headers` 里 `/assets/fonts/*` 的一年缓存 + `immutable`。名字不带哈希的话，重新子集化后已缓存的访客一年内拿不到新字形。旧哈希文件由脚本自动删
- **源字体 24 MB 不进仓库**（`.gitignore` 里排掉了 `assets/fonts/src/`）。要重新子集化先按 `gen_fonts.py` 顶部的 `SOURCE` 下载；本地没有源文件时脚本只统计不动 woff2

**⚠️ 新增内容之后要重跑 `gen_fonts.py`**。新文章标题里若有子集里没有的字，那个字会掉回宋体，一行标题里两种字体很显眼。脚本会报告字符数变化。日常改文案有 `CHARS_EXTRA` 那份余量兜着（常用标点、数字、量词）。

字符集怎么收的：主站 43 页是内联 style，逐标签跟踪 `font-family` 的继承就能精确提取；`/ku/`、`/cycle/`、`/glueball/` 三页是 class 驱动的，字体规则在 `<style>` 里，而且 `/ku/` 还有 JS 运行时生成的 SVG 标注，静态解析跟不到——对这三页直接整页（连脚本）收字，但**先把 `css:start…css:end` 生成块剪掉**——那段是 `gen_css.py` 内联进来的共享样式，里面给维护者写的中文注释一个字也不会显示在页面上。不剪的话，往 `assets/base.css` 补一句注释，`ext` 就凭空多几个字；这条补上之后 `ext` 从 555 字掉到 529 字，科普页访客少下 15 KB。**这个分法是拿浏览器实测校准过的**：先用 Playwright 遍历全站、记下所有真正跑在这个字体里的字，再回头验证静态提取一个没漏。

### 具名缓动（2026-08-09）

`tokens.css` 加了 `--ease-out` / `--ease-in` / `--ease-in-out` 和 `--dur-short/base/long`。**别再直接写 `ease`**——浏览器默认的 `ease` 两头都慢，UI 状态变化用指数型 `ease-out` 更跟手；overshoot / bounce 一律不用。

同时清掉了首页仅剩的 3 处 `transition: all`（就在轮播指示点上）。`all` 有个实际危害：会把焦点环一起 animate，而焦点环必须瞬时出现。现在写明属性 `transition: width …, background-color …`。

这里动的是 `width` 不是 `transform`，是有意的：选中的点要从 6px 圆点抻成 18px 长条，`scaleX` 会把 3px 圆角一起拉成椭圆，形状就变了。三个 6px 元素的重排可以忽略。

`/ku/` 和 `/glueball/` 里还有几处裸 `ease`，那两页有自己的设计体系，这次没动。

**⚠️ 别把 token 写进 `<meta>`**。`<meta name="theme-color" content="...">` 的 `content` 不是 CSS，`var()` 在那里不求值，会被浏览器当无效值丢掉，手机地址栏就没有主题色了。全站色值迁移时正是这么误伤过 43 个页面。`gen_css.py` 现在有一条自查专门拦这个。（SVG 的 `fill` / `stroke` 这类呈现属性反而是可以用 `var()` 的，按 CSS 解析，已实测。）

### 来源识别（怎么看有没有 AI 搜索导流）

每条 pv 事件带三个来源字段：`r` = referrer 域名，`q` = 落地页的 `utm_source`/`from`/`ref` 参数，`s` = 归一化后的来源分类。

之所以要单独看 `q`：AI 回答里给出的外链通常带 `utm_source`（ChatGPT 是 `?utm_source=chatgpt.com`，Perplexity 是 `?utm_source=perplexity`），而豆包/Kimi/元宝这类 App 内置浏览器**不发 referrer**——只看 referrer 会把 AI 流量整批错记成「直接访问」。

`s` 的取值：`ai:ChatGPT` / `search:百度` / `social:小红书` / `ref:域名或渠道标记` / `internal` / `direct`。识别名单在 `assets/analytics.js` 顶部，`scripts/collect_stats.py` 里有一份同规则的兜底（给没有 `s` 字段的老事件用）。stats.html 顶部的「AI 搜索导流」卡片就是按 `ai:` 前缀汇总的。

补充（2026-08-03 起）：

- **App 内打开按 UA 兜底**：微信/小红书/抖音等 App 内置浏览器打开外链基本不带 referrer，光看 referrer 会把这部分（国内流量的大头）错记成 `direct`；现在按 UA 认成 `social:微信` 等。
- **会话与访客维度**：pv 事件带 `n`（=1 表示本会话第一页）、`v`（new/ret 新老访客）、`d`（m/d 手机/桌面），聚合成 stats.json 的 `visits` / `devices`，stats.html 显示会话数、新访客占比、手机端占比。「来源构成」仍按 PV 计，站内翻页会落进 `internal`，看会话规模以 `visits.total` 为准。
- **不统计自己**：本地预览（localhost/内网 IP）和 `*.pages.dev` 预览域名自动不上报；自己的每台设备打开一次 `fangtuo.top/?notrack=1` 即永久排除（存 localStorage，`?notrack=0` 恢复；换设备或清浏览器数据后要重新打一次）。

### ⚠️ 分支拓扑（改动 workflow 前必读）

上线流程（改完就发、发完要 curl 验、哪三类要先问）写在 `CLAUDE.md` 的「改完就上线」一节，
这里只讲分支之间的关系，两处别各说一套。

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

- 联系方式：微信 15900858511（`assets/wechat-qr.png` 为真实二维码）；邮箱 15900858511@163.com
- 标题字体 Noto Serif SC（Google Fonts）配 `Songti SC`/`SimSun` 系统兜底
- 博客文章位于 `blog/`，新增文章后：在 `scripts/gen_sitemap.py` 的 `PAGES` 里加一行并跑一次生成 `sitemap.xml`，同时同步 `llms.txt` / `llms-full.txt`
