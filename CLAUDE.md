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
| `claude/tonyfang-top-deployment-j1ogbk` | **生产分支**，Cloudflare Pages 从这里构建 https://fangtuo.top/ ，push 即上线 |
| `claude/design-project-import-yqglix` | 仓库默认分支，**不部署**，只为让 GitHub Actions schedule 能触发 |

**所有改动都在生产分支上做。** 功能分支必须从生产分支拉出来，改完快进推回去。

### 生成脚本与依赖

改内容后要跑对应的生成脚本，脚本会连带更新 sitemap、CSS 等派生文件。

```bash
# 练习材料（data/practice/）
python3 scripts/gen_practice.py    # 连带 sitemap 和 css

# 博客（data/posts.json）
python3 scripts/gen_blog.py        # 连带 sitemap

# 样式（assets/*.css）
python3 scripts/gen_css.py

# 新增中文标题
pip install fonttools brotli       # 首次需要装
python3 scripts/gen_fonts.py       # 然后再跑一次 gen_css.py

# 只改固定页面
python3 scripts/gen_sitemap.py
```

详细的内容格式、页面分工、SEO 等见 README.md。

## 改完就上线（站长长期授权，不用每次问）

线上是 https://fangtuo.top/ ，Cloudflare Pages 从 `claude/tonyfang-top-deployment-j1ogbk`
分支构建。改完一件事，不问、不等，按顺序走完这六步：

0. 从生产分支拉功能分支：`git checkout claude/tonyfang-top-deployment-j1ogbk && git checkout -b <功能分支>`
1. 跑完该跑的生成脚本和检查（清单见下），有一条不过就停下来修，修不好再找站长
2. 在功能分支上提交，`git push -u origin <功能分支>`
3. 把生产分支快进到同一个提交，`git push origin <功能分支>:claude/tonyfang-top-deployment-j1ogbk`
4. 等 Cloudflare 构建完（一两分钟），用 `curl` 确认线上真的更新了（新页面返回 200、改过的文案能在线上抓到），例如 `curl -sS -o /dev/null -w '%{http_code}' https://fangtuo.top/<新页面路径>`
5. 回报时给出线上地址

第 4 步不能省。「推送成功」不等于「上线成功」，构建失败时两者看起来一模一样。构建要一两
分钟，第一次拿到旧内容就等一会儿再试；试几次还是旧的就如实说没上成，不要当成已上线。

功能分支必须是从生产分支拉的。**不要把默认分支 `claude/design-project-import-yqglix`
或它的派生分支合进生产分支**，那边的 `assets/analytics.js` 是旧版，合过来会覆盖掉线上的
来源识别（README 的「分支拓扑」一节记了这件事）。要移植就逐项重新落。

第 3 步用不带 force 的快进推送。推不动说明生产分支被别处改过、已经分叉，这时停下来说明
情况，**不要 force push**。

### 上线之前必须过的检查

改到哪一类就跑哪几条，任何一条非 0 退出就不许上线：

| 改了什么 | 跑什么 |
|---|---|
| 练习材料 `data/practice/` | `python3 scripts/gen_practice.py`（连带 sitemap 和 css） |
| 博客 `data/posts.json` | `python3 scripts/gen_blog.py`（连带 sitemap） |
| 只改固定页面 | `python3 scripts/gen_sitemap.py` |
| 样式 `assets/*.css` | `python3 scripts/gen_css.py` |
| 新增中文标题 | `python3 scripts/gen_fonts.py`，并核对标题字体子集没有缺字 |
| 面向读者的中文 | `python3 .claude/skills/human-writing/scripts/check_prose.py` |
| 版式或交互 | 起本地服务用 Playwright 过一遍，320 / 375px 逐元素无横向溢出，关掉 JS 内容仍可读，控制台无报错 |

改价格还要走 README「价格表」那张七处联动表，七处对不齐就是没改完。

### 三种情况仍然先问站长

这三类发出去就收不回来，改回来也消不掉影响。做完先停下来给站长看，等他点头再上线：

- **改价格、改服务承诺**。金额、退款、交付承诺、保密条款这类对外承诺的文案，客户会截图
- **改联系方式、二维码**。微信号、手机号、邮箱、`assets/wechat-qr.png`，改错等于全站失联
- **删页面、改已上线的 URL**。搜索引擎已经收了的地址一旦 404，排名要很久才回得来

除这三类之外的一切改动，照上面五步直接上线。

### 上线之后

`.github/workflows/indexnow.yml` 在推送生产分支后自动把 sitemap 里的 URL 提交给
Bing / Yandex，不用手动跑 `scripts/indexnow.py`。
