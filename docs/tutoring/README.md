# 辅导线优化 · 任务卡产出

这一目录是《辅导线优化 · 操作方案（任务卡版）》T1 到 T6 的交付物。

**内部经营资料，只放在非部署分支。不要把这个目录合进生产分支
`claude/tonyfang-top-deployment-j1ogbk`，仓库文件在 Cloudflare Pages 上是公开可访问的。**

## 目录

| 卡 | 文件 | 状态 |
|---|---|---|
| T1 | [`t1-shumian-zhenduan-baogao.md`](t1-shumian-zhenduan-baogao.md) | 交付。模板、示例样张、微信说明文案，可以直接开始用 |
| T2 | [`t2-tutoring-gaiban-wenan.md`](t2-tutoring-gaiban-wenan.md) | **已上线 2026-08-26。** 文档里留的是改版前后对照加一节上线记录 |
| T3 | [`t3-zhuanjieshao.md`](t3-zhuanjieshao.md) | 交付。拼班条款已随 T2 上线；反馈模板和话术只在微信里用，随时可以开始 |
| T4 | [`t4-gongzhonghao-shouyue.md`](t4-gongzhonghao-shouyue.md) | 交付。首月四篇排期、第一篇成稿全文、公众号简介 |
| T5 | 未开始 | 一模复盘产品，任务书写的是十一月中启动 |
| T6 | [`t6-sange-shu.md`](t6-sange-shu.md) + [`t6-zhenduan-jilubiao.csv`](t6-zhenduan-jilubiao.csv) | 交付。随 T1 启用 |

## 几件事在文档之间是串起来的

免费书面诊断的口径出现在四个地方，改一处要顺着改另外三处。

1. T1 第三节，微信里发起诊断的 45 字说明。
2. T2 改动一，Hero 按钮下方的小字和「怎么开始」第一步。
3. T3 阶段反馈的固定结尾段，介绍来的家长先拿到的也是免费书面诊断。
4. T4 四篇文章的结尾引导语。

转介绍的激励只有一个说法，介绍来的孩子上了课，老家长免一次课时费。它只出现在 T3。

## 还没做的

- 首页 `index.html` 的 hero CTA 还写着旧的约诊断口径。T2 已经上线，`assets/contact.js` 的
  tutoring 档把首页也归进来了，所以从首页加微信的家长现在看到的备注词是「诊断」，页面文案
  却还停在旧说法。这一处要单开一张卡收尾，缘由见 T2 的改动一之八和上线记录。
- T5 一模复盘产品，十一月中开一张新卡。五月的志愿季可以照 T5 的样子再开一张。

## 交付前跑过的检查

五份文档都跑过 `python3 .claude/skills/human-writing/scripts/check_prose.py`，硬禁令零违规。
