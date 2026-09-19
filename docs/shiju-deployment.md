# 拾句：八年级语文学习

入口：`/yuwen/`，页面源码：`yuwen/index.html`。首页的练习栏目、`/lianxi/` 练习材料页均提供入口。没有修改原有题库数量，也没有替换其他学科内容。

## 版本与内容

基于已复查的单文件 HTML（240917 字节）。原稿 SHA-256：`31c450d7530dc1b3a5c0e3f9ac4e116494615ea2f29e7d7e5601d2a14682ac7b`。原稿保留于 `scripts/shiju-source/reviewed-source.txt`，便于核对；发布页只增加站内返回链接、SEO 元信息和无脚本阅读版。

内置 56 篇：17 篇文言文、31 篇古诗词、8 篇重点文章。部分现代文只有理解卡，背诵段落应从学校课本粘贴。本站是学习练习库，不是学校统一必背清单。

## 学习记录

沿用 `shiju.grade8.v1` 本地存储键，不上传默写内容，不自动跨设备同步。从本地 HTML 转到网站时，请先在旧文件导出备份，再在网站的“设置与资料”导入。未提交的默写草稿只在本次打开期间保留。

## 维护与检验

日常修改 `yuwen/index.html` 后运行 `python scripts/gen_sitemap.py` 和 `python scripts/check_font_coverage.py`。新增入口放在 `practice:end` 之后，不会被练习材料生成器覆盖。语文页面使用系统字体，不依赖站点标题字体子集。

部署冒烟测试见 `scripts/test_shiju_deploy.py`，结果见 `docs/shiju-tests.json`。测试使用 HTTP 服务和 Chromium 原生 localStorage；不把其他浏览器或真实手机描述为已测试。
