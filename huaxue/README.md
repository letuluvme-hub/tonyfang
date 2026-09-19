# 上海中考化学学习站

线上入口为 https://fangtuo.top/huaxue/ 。

本页来自用户确认的复核修订版 v1.1（内容版本 1.1.0），包含 12 个专题、24 道例题、144 道练习。129 道自动判分，15 道简答自评。题库、样式和脚本全部内嵌，不依赖在线题库服务。

部署仅添加 canonical、站点图标、返回首页入口，以及关闭 JavaScript 时可阅读的知识讲解；原有题干、答案、解析和判分代码保持不变。原文件 SHA-256 和发布文件 SHA-256 见 release.json。

学习记录使用当前浏览器的 localStorage，键名为 `chemistry-studio-sh-v1`，与原复核版相同。下载文件与 HTTPS 网页不是同一存储来源；从本地版迁移时，先在旧版导出 JSON，再在网页版的使用说明里导入。不自动同步到站点的其他学科看板，也不向服务器上传作答记录。

首页入口在 `practice:start` 标记之前，不会被练习材料生成脚本覆盖。固定页登记在 `scripts/gen_sitemap.py` 的 PAGES 中。修改固定页面后运行 `python3 scripts/gen_sitemap.py`。
