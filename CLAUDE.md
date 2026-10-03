# 方拓工作室官网 · 开发约定

## 写作规范（活人感写作 skill）

本项目所有面向读者的中文内容（页面文案、博客文章、llms.txt）遵守 `.claude/skills/human-writing` 的规则。核心要求：

### 绝对禁止

- **翻案腔**：先立一个读者没有的误解再推翻它。包括「不是A，而是B」「你以为A，其实B」「表面上A，实际上B」「A不重要，重要的是B」及所有变形
- **破折号**：正文中不使用破折号（代码注释、README 不受限）
- **提示性冒号**：冒号只用来引出人物原话，不用于强调或列举前的提示
- **三项以上同构排比**：同一句型连排三次以上，留两项，第三项换说法或删掉
- **抽象名词配具体动词的抒情**：时间保管、焦虑显形、岁月打磨一类，还原成人做了什么
- **商业黑话**：赋能、抓手、闭环、底层逻辑、降本增效、内容矩阵、全链路、认知跃迁等
- **模型路标**：「值得注意的是」「更微妙的是」「需要指出的是」「从某种意义上说」
- **「说白了」「说穿了」「先说结论」**
- **名词化**：「进行了优化」写成「改顺了」，「实现了增长」写成「多挣了多少」
- **结尾升华到大词**：时代、文明、未来、世界、所有人，正文没有持续处理这个尺度就不要在结尾拉上去

### 句子和段落

- 主干先出来。先说谁做了什么，再补时间、原因和条件
- 长短句要有高低差。不要每段都用一句短判断收尾
- 动作和原话已经把意思说清楚，就停住，不追一句解释
- 每段要带来新东西。同一个观点换四种说法不算新内容
- 该重复的词就重复，不要换着花样找同义词

### 本项目特殊约定

- 页面文案是短文案（服务介绍、CTA、FAQ），不是长文章，按 `references/formats.md` 的「短文与社交内容」处理：一个主要任务，第一句碰到对象
- 博客文章按 `references/forum-prose.md` 的知乎回答/博客写法：先接住题目，有经历讲经历，有判断给依据
- 写完后可用 `python3 .claude/skills/human-writing/scripts/check_prose.py` 检查硬禁令

## 代码与部署

### 分支拓扑

| 分支 | 用途 |
|---|---|
| `claude/tonyfang-top-deployment-j1ogbk` | **生产分支，也是仓库默认分支**。Cloudflare Pages 从这里构建 https://fangtuo.top/ ，push 即上线；Actions 的 schedule 和 issues 事件读的也是这份 |
| `claude/design-project-import-yqglix` | 2026-08-16 之前的旧默认分支，已停用、**不部署**，只作存档 |

旧默认分支有 10 个提交不在生产分支上（公众号推广方案、朋友圈宣传图），需要时从那里取，
不要把整个分支合进生产分支。

**所有改动都在生产分支上做。** 功能分支必须从生产分支拉出来，改完快进推回去。

### 生成脚本与依赖

改内容后要跑对应的生成脚本，脚本会连带更新 sitemap、CSS 等派生文件。

```bash
# 练习材料（data/practice/）
python3 scripts/gen_practice.py    # 连带 sitemap 和 css

# 数学题库（data/questions/）
python3 scripts/gen_math.py        # 生成 /math/ 全部页面，跑完再跑一次 gen_css.py

# 我的看板（读四个 localStorage key，无数据源）
python3 scripts/gen_kanban.py      # 连带 sitemap，跑完再跑一次 gen_css.py

# 博客（data/posts.json）
python3 scripts/gen_blog.py        # 连带 sitemap

# 参禅公案（data/chan.json）
python3 scripts/gen_chan.py        # 连带 css

# 作文范文（data/fanwen.json）
python3 scripts/gen_fanwen.py      # 生成 /zuowen/fanwen/ 目录页和每篇一页，自带字数、段数、slug 检查

# 样式（assets/*.css）
python3 scripts/gen_css.py

# 新增中文标题
python3 scripts/check_font_coverage.py   # 先自查有没有缺字，多数情况这一步就够
pip install fonttools brotli             # 真要重新子集化才装（还需 24 MB 源字体）
python3 scripts/gen_fonts.py             # 然后再跑一次 gen_css.py

# 只改固定页面
python3 scripts/gen_sitemap.py
```

### 站上有个后端了

`functions/` 下是 Cloudflare Pages Functions，目前只有 `/api/plan`（诊断报告底下的两周补漏
顺序，调火山方舟的豆包大模型）。**除它之外全站仍然是纯静态、无账号、无数据库。**

- API Key 在 Cloudflare Pages 控制台的环境变量里，`ARK_API_KEY` / `ARK_MODEL`。
  **任何情况下都不要把 key 写进仓库**，本地联调用 `.dev.vars`，它在 `.gitignore` 里
- `ARK_API_KEY` 和 `ARK_MODEL` 少一个，接口就回 `configured:false`，前端不渲染按钮，
  页面看起来跟以前一样。**`ARK_MODEL` 没有默认值**，填法、控制台路径和排错见
  `docs/ark-setup.md`
- `functions/_catalog.js` 由 `gen_math.py` 生成，改题库或 `data/practice.json` 后要重跑，
  否则模型拿到的候选知识点是旧的
- 加了 `functions/` 之后 Pages 每次部署会多一步打包。**打包失败会让整次部署失败**，
  静态页面也一起上不去，所以改完这个目录，第 4 步的 `curl` 除了看页面，
  还要看 `curl -sS https://fangtuo.top/api/plan` 有没有回 JSON

详细的内容格式、页面分工、SEO 等见 README.md。

## 改完就上线（站长长期授权，不用每次问）

线上是 https://fangtuo.top/ ，Cloudflare Pages 从 `claude/tonyfang-top-deployment-j1ogbk`
分支构建。改完一件事，不问、不等，按顺序走完这六步：

0. 从生产分支拉功能分支：`git checkout claude/tonyfang-top-deployment-j1ogbk && git checkout -b <功能分支>`
   （**先看清生产分支的目录结构再动手写**，缘由见下面「第 0 步」）
1. 跑完该跑的生成脚本和检查（清单见下），有一条不过就停下来修，修不好再找站长
2. 在功能分支上提交，`git push -u origin <功能分支>`
3. 把改动送进生产分支（快进推送优先，推不动改走 PR，两条路见下面「第 3 步」）
4. 等 Cloudflare 构建完（一两分钟），用 `curl` 确认线上真的更新了（新页面返回 200、改过的文案能在线上抓到），例如 `curl -sS -o /dev/null -w '%{http_code}' https://fangtuo.top/<新页面路径>`
5. 回报时给出线上地址

第 4 步不能省。「推送成功」不等于「上线成功」，构建失败时两者看起来一模一样。构建要一两
分钟，第一次拿到旧内容就等一会儿再试；试几次还是旧的就如实说没上成，不要当成已上线。

#### 第 0 步：认生产分支

2026-10-01 起默认分支就是生产分支，会话检出即生产分支，这一步的坑已经填掉。但旧默认分支
`claude/design-project-import-yqglix` 还在，它的派生分支仍带旧版 `assets/analytics.js`，
**不要把旧默认分支或它的派生分支合进生产分支**，否则会覆盖掉线上的来源识别。要移植就逐项重新落。

动手写之前照例先花十秒看清手上这份的结构，别按记忆里的路径写：

```bash
ls scripts/ data/        # 有哪些生成脚本、哪些数据源，跟你以为的一样吗
```

功能分支必须是从生产分支拉的。

#### 第 3 步：两条路，先走快进推送

先试不带 force 的快进推送：

```bash
git push origin <功能分支>:claude/tonyfang-top-deployment-j1ogbk
```

**推不动分两种情况，处理方式完全不同**：

- **提示 non-fast-forward / fetch first**，说明生产分支被别处改过、已经分叉。先
  `git fetch origin claude/tonyfang-top-deployment-j1ogbk`，再把功能分支 rebase 到最新生产分支，
  重跑生成脚本（派生内容要跟合并后的注册表一致），然后重推。生产分支上有定时任务在写
  `data/stats.json`，也可能有别的任务同时在改内容，分叉是常态，不是出错。
  **任何情况下都不要 force push 生产分支。**
- **被安全策略拦下**（提示 Permission denied / Blocked by classifier），说明这个环境不允许
  直推部署分支。这不是仓库的问题，重试也没用，改走 PR：

  ```
  开 PR：head = <功能分支>，base = claude/tonyfang-top-deployment-j1ogbk
  然后合并这个 PR（合并即上线，Cloudflare 监听的是生产分支）
  ```

  注意 base 要写生产分支，写成默认分支等于没部署。

**快进推送和开 PR 只做一件，别两件都做。** 2026-08-22 踩过：先照默认习惯开了 PR #38
（base 指生产分支），随后又把同一个功能分支快进推进了生产分支。推完 base 和 head 就成了
同一个提交，PR 里一个差异都没有，GitHub 当场把它自动关掉，会话界面上留一个红叉的
「已关闭未合并」标。东西一样也没丢，全在生产分支上，但那个红叉看着像出了事，要花时间
去查。快进推送成功就不要再开 PR；只有推送被安全策略拦下时才开，并且靠合并那个 PR 上线。

#### 别把 PR 合并当成部署完成

合进**默认分支**的 PR 一律不上线。判断有没有真上线只有一个标准，就是第 4 步的 `curl`。

### 上线之前必须过的检查

改到哪一类就跑哪几条，任何一条非 0 退出就不许上线：

| 改了什么 | 跑什么 |
|---|---|
| 练习材料 `data/practice/` | `python3 scripts/gen_practice.py`（连带 sitemap 和 css） |
| 题库 `data/questions/` | `python3 scripts/gen_math.py` 后跟 `python3 scripts/gen_css.py` |
| 我的看板 / 导航名单 | `python3 scripts/gen_kanban.py` 后跟 `python3 scripts/gen_css.py` |
| 战力模型 `assets/power.js` / 权重系数 | `python3 scripts/gen_math.py`（重算 `assets/power-table.js`）后跟 `gen_kanban.py`、`gen_css.py` |
| 博客 `data/posts.json` | `python3 scripts/gen_blog.py`（连带 sitemap） |
| 参禅公案 `data/chan.json` | `python3 scripts/gen_chan.py`（连带 css；页面不进 sitemap） |
| 作文范文 `data/fanwen.json` | `python3 scripts/gen_fanwen.py`（页面不进 sitemap；slug 定了别改，改了就是改线上 URL） |
| 只改固定页面 | `python3 scripts/gen_sitemap.py` |
| 样式 `assets/*.css` | `python3 scripts/gen_css.py` |
| 后端 `functions/` | `npx wrangler pages dev . --compatibility-date=2026-08-20` 起本地跑一遍，`node` 直接测 `functions/_plan.js` 的纯逻辑 |
| 新增中文标题 | `python3 scripts/check_font_coverage.py`（见下面「标题字体缺字」） |
| 面向读者的中文 | `python3 .claude/skills/human-writing/scripts/check_prose.py` |
| 版式或交互 | 起本地服务用 Playwright 过一遍，320 / 375px 逐元素无横向溢出，关掉 JS 内容仍可读，控制台无报错 |

改价格还要走 README「价格表」那张七处联动表，七处对不齐就是没改完。

#### 标题字体缺字

标题字体是自托管的子集，子集外的字会掉回宋体，一行标题里两种字体很显眼。按理说新增标题后
跑 `gen_fonts.py` 重新子集化就行，但**源字体 24 MB、不在仓库里**，多数会话拿不到，
这时 `gen_fonts.py` 只能做统计、动不了 woff2。所以清单里跑的是
`python3 scripts/check_font_coverage.py`，它复用 `gen_fonts.py` 的解析器，报出哪些字缺。

报了缺字，两条路选一条：把源字体下下来（地址见 `gen_fonts.py` 的 `SOURCE`）重跑
`gen_fonts.py`，或者改写标题绕开那几个字。这次新增热学材料就是走的第二条，原拟标题里的
`Δ` 和 `射` 都不在子集内，改成了「错都错在温度差」「角度都从法线量起」。

**只有跑在标题字体里的字要管**，正文用系统无衬线体，正文里出现 `Δ`、`℃` 一律不用理。
别照着注册表的 `title` / `navTitle` 字段自己比对，`navTitle` 在首页课程表里是普通 span、
继承正文字体，按字段猜会报出一堆并不存在的缺字。

#### 两个报「成功」的静默失败

生成脚本这一套最难查的不是报错，是它照常打印「写入成功」而事情没做。踩过两次，
成因不同，症状一样。

**一、`| head` 会把链式调用掐断。** 2026-08-22 有人写了
`python3 scripts/gen_daoyou.py | head -2`。第二行打完 `head` 就退出，脚本收到 SIGPIPE 被杀，
末尾链式调用的 `gen_css.py` 根本没轮到跑，41 个导游页的整段内联样式和 `@font-face` 一起丢了，
线上标题全掉回系统衬线体。退出码看着还正常。

想少看几行输出就用 `| tail -n`，它把输出读完才退出，不会触发 SIGPIPE。

**二、字面量比对会漏掉写法的变体。** `gen_css.py` 原来判断一个页面要不要 `shell.css`，
用的是 `'class="shell"' in text`。首页 2026-08-21 改成 `class="shell shell-tabbed"`（底部标签栏
要给正文垫高度），这条比对当场判它不需要版心样式，整页的版心和断点一起消失，而脚本照样
打印「写入 1 个页面」。已经改成认 class 列表里的 shell（`re.search(r'class="[^"]*\bshell\b')`）。
以后再加这类判据，一律按 class 列表匹配，别比对整个字面量。

两条的共同教训是同一个：**跑完脚本要看产物，不要看脚本说了什么。** 改了样式就抓一个页面
`grep` 一下关键规则在不在，改了内容就 `curl` 线上，第 4 步那个 `curl` 不能省也是这个道理。

### 三种情况仍然先问站长

这三类发出去就收不回来，改回来也消不掉影响。做完先停下来给站长看，等他点头再上线：

- **改价格、改服务承诺**。金额、退款、交付承诺、保密条款这类对外承诺的文案，客户会截图
- **改联系方式、二维码**。微信号、手机号、邮箱、`assets/wechat-qr.png`，改错等于全站失联
- **删页面、改已上线的 URL**。搜索引擎已经收了的地址一旦 404，排名要很久才回得来

除这三类之外的一切改动，照上面五步直接上线。

### 上线之后

`.github/workflows/indexnow.yml` 在推送生产分支后自动把 sitemap 里的 URL 提交给
Bing / Yandex，不用手动跑 `scripts/indexnow.py`。
