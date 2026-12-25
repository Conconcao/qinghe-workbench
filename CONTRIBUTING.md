# 部署与维护青禾个人工作台

[返回首页](README.md) · [使用指南](docs/guide.md) · [更新记录](CHANGELOG.md) · [检查与发布](https://github.com/Conconcao/qinghe-workbench/actions/workflows/workbench.yml)

## 自行部署

从 [Releases](https://github.com/Conconcao/qinghe-workbench/releases/latest) 下载 `qinghe-workbench.zip`。解压后把 7 个文件放到同一目录，使用 HTTPS 静态托管。保留原文件名和相对位置。首页和 `index.html` 都应返回工作台，`sw.js` 需以 JavaScript 类型提供。网站可放在子目录下。

只想在本机记录，直接打开 `index.html` 即可。测试安装、离线和登录时，在仓库根目录执行以下命令，然后访问 [本地预览](http://127.0.0.1:8080/)。

```sh
python -m http.server 8080 --bind 127.0.0.1
```

自行部署时，微软账号同步需在自己的应用注册中添加对应的单页应用回调。请在新网址上点「连接 OneDrive → 在哪里找到客户端 ID？→ 复制地址」。更换域名或浏览器前请先[备份数据](docs/guide.md#备份与恢复)，在新入口核对记录后再停用旧入口。

## 找到要改的地方

程序本身不需要构建工具。界面、样式和业务逻辑在 `index.html` 内，可按下表搜索。

| 目标 | 定位 |
| --- | --- |
| 分类、模块入口、搜索与今日关注 | `workspaceSections`、`showWorkspaceRoute`、`deskTools` |
| 账单对比、日历导出和周报 | `ledgerCompareMonths`、`calendarFile`、`reportSources` |
| 记账、习惯、日程 | `validBook`、`habitCore`、`agendaModel` |
| 订阅记录、追剧清单 | `register('subscriptions'`、`register('series'` |
| 阅读与其他工作台 | `studyApp`、`creatorApp` |
| 本地数据、导入校验和冲突处理 | `QHStore`、`ODData`、`ODMerge` |
| 微软授权和同步界面 | `ODGraph`、`OneDesk` |
| 安装和离线缓存 | `pinApp`、`manifest.webmanifest`、`sw.js` |

新增模块时，同时检查分类入口、默认示例、空白个人空间、数据校验、备份恢复和 README 直达链接。修改已发布的模块 ID、存储键、文件格式或同步目录前，先准备旧数据迁移和回退方案。

数字花园使用内联的 `gardenMD`、`gardenFigures` 与 `setupEditor`。应保存原始文本，预览和阅读共用同一渲染器。历史云文件中的 `knowledge` 分区只作兼容校验并原样保留，不再参与同步合并。

## 提交前检查

从 `main` 创建分支。维护脚本使用 Python 3.10 或更高版本的标准库。浏览器测试会查找 Chrome 或 Chromium，也可设置 `CHROME_BIN` 指向可执行文件。

```sh
python tools/release.py prepare
python tools/smoke.py
python tools/release.py check
```

- `prepare` 从更新记录读取首个版本号，写入 `index.html` 的 `workbenchVersion`，再按程序内容更新 `sw.js` 的缓存标识。仅修改文档正文时缓存标识不变。请一并提交两个文件的改动。
- `smoke.py` 使用临时浏览器配置，检查电脑和手机布局、工作台入口、数据设置、今日与月度账单的日期范围、历史月份刷新、账单恢复与复用、旧阅读链接跳转、Markdown 预览及保存、订阅月末计算、余额保存、追剧排期、常用入口、今日关注的空间隔离、日历导出选项、周报预览和离线缓存。不使用真实账号。
- `check` 只检查文件、图标、缓存版本、文档链接和更新记录，不修改文件。发布程序之前还会检查部分凭据和私人文件路径特征，请另外人工检查新增内容和截图。
- 涉及存储改动时，用上个版本和虚构数据测试同一网址升级，核对原记录、未同步内容、整站备份和恢复。涉及同步时另测离线编辑、双端冲突、退出和重新登录。自动浏览器测试不能代替这些场景。

通过拉取请求提交，说明改动理由及测试结果。请勿加入个人备份、同步数据、账号凭据或私人截图。

## 发布版本

**网页和下载包分开更新。** 本项目的 GitHub Pages 从 `main` 根目录发布。合并前请先看拉取请求的检查结果。推送到 `main` 会触发 Pages 更新，下载包在手动发布后才会切换版本。

1. 在 `CHANGELOG.md` 最上方添加一个版本小节，例如 `## v1.0.1 · 2026-12-20`。使用新的递增版本号和实际发布日期，说明用户能看到的变化、数据兼容性和升级动作。小节中的站外链接使用完整网址。
2. 依次运行 `python tools/release.py prepare` 和 `python tools/release.py package`。核对 `dist/` 中的单文件、七文件 ZIP、校验值和发布说明。提交源码与更新记录，勿提交 `dist/`。
3. 合并到 `main` 后，确认 [Pages](https://conconcao.github.io/qinghe-workbench/) 和自动检查正常。进入 [Actions → 检查与发布](https://github.com/Conconcao/qinghe-workbench/actions/workflows/workbench.yml)，点 **Run workflow**，分支选 `main`，输入与首条更新记录一致的版本号（含 `v`）。
4. 工作流重新检查并从同一提交打包，创建标签和 GitHub Release。打开发布页核对附件，确认首页的下载链接指向新包。用户修改数据前应保留独立备份。

如需更正已发布的程序，从最后可用版本恢复相关文件，保留旧标签，核对数据是否向后兼容，再用更高的修订号发布。不要用清空浏览器数据的方式处理更新问题。
