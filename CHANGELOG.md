# 更新记录

[打开工作台](https://conconcao.github.io/qinghe-workbench/) · [下载已发布版本](https://github.com/Conconcao/qinghe-workbench/releases) · [更新前备份](docs/guide.md#备份与恢复)

## v1.5.0 · 2026-12-25

[数字花园](https://conconcao.github.io/qinghe-workbench/#growth/garden)支持在笔记正文中插入图片。点「图片」可多选，也可以粘贴截图或拖入文件。点缩略图或预览图查看大图。

工作台在本机压缩图片，GIF 只保留首帧。图片跟随笔记备份和同步，复制 Markdown 和导出 `.md` 也会带上图片。[查看格式、大小限制与操作方法](docs/guide.md#数字花园)

使用 OneDrive 同步时，请先保存编辑，关闭旧页面，在电脑和手机分别联网刷新到 v1.5.0，再编辑带图笔记。旧版无法读取新插图。

## v1.4.1 · 2026-12-17

[数字花园](https://conconcao.github.io/qinghe-workbench/#growth/garden)新增「干货」和「知识」两种笔记类型。新建和编辑时可以选择，在「全部笔记」和「待培育笔记」中可以按类型筛选。已有笔记的类型保持不变。

使用 OneDrive 同步时，请先在电脑和手机上分别联网刷新到 v1.4.1，再使用新类型。旧版无法识别这两种类型。

## v1.4.0 · 2026-12-17

- [读书笔记](https://conconcao.github.io/qinghe-workbench/#growth/reading)移入「个人成长」。原书架、阅读记录、旧链接和常用入口继续可用。摘录与章节笔记可以转为数字花园草稿，保存后生成独立笔记。
- [数字花园](https://conconcao.github.io/qinghe-workbench/#growth/garden)支持 Markdown 编辑、预览和电脑分栏。可插入六级标题、高亮、文字颜色、表格、笔记链接、柱状图、折线图、饼图和常用 Mermaid 流程图。支持插入和导出 `.md` 文件。
- 移除「学习成长」分类和「知识卡片」工作台。新版不再读写卡片业务记录，保留原有本地和云文件中的历史卡片。新版整站备份不包含旧卡片，导入旧备份时会跳过它们。请保留含卡片的原始备份。

保存编辑后，在电脑和手机分别联网刷新原网址即可。两端都更新后再编辑带格式的笔记，无需重新安装。

## v1.3.0 · 2026-12-17

- [个人记账首页](https://conconcao.github.io/qinghe-workbench/#life/ledger)聚焦今日账单。查看当天收入、支出、结余、笔数、支出构成和最大单笔支出，按收支类型或分类筛选。
- 新增[月度账单](https://conconcao.github.io/qinghe-workbench/#life/ledger/monthly)，放在「月度预算」前。可以逐月查看全部流水、收支趋势、与上月的比较和预算使用情况。打开明细、预算和分类统计时保留所选月份。

原网址、账本数据格式和同步范围保持不变。保存编辑后，在电脑和手机上分别联网刷新原页面即可更新。无需重新安装或清空数据。

## v1.2.0 · 2026-12-16

打开[分类首页](https://conconcao.github.io/qinghe-workbench/)，搜索功能名或查看「今日关注」。电脑可按 `Ctrl + K`，Mac 用 `⌘ + K`。点星标可在这台设备上固定 5 个入口。

- **今日关注** 汇总 8 个工作台的逾期事项、今天的安排和未来 7 天的提醒。点击即可回到来源处理。个人和示例分开显示。
- **[个人记账](https://conconcao.github.io/qinghe-workbench/#life/ledger/stats)** 可按相同天数或整月比较分类支出，查看近六个月收支，从金额打开明细并复用账单。隐藏金额后切换账本页面仍保持隐藏。
- **[个人日程](https://conconcao.github.io/qinghe-workbench/#life/agenda/calendar)** 支持快捷改期，修复未定时待办改期时被添加时段的问题。按日、周或月导出有起止时间的安排，生成一次性的 `.ics` 文件，备注默认关闭。
- **[每周复盘](https://conconcao.github.io/qinghe-workbench/#growth/weekly)** 可选取复盘、日程、打卡、阅读和会议记录生成可编辑周报，支持复制和另存新版。默认不带具体标题或会议信息。

### 更新与同步

保留原网址、数据格式和同步范围。先保存编辑并导出整站备份，再分别联网刷新电脑和手机，在「添加到桌面」中确认版本为 v1.2.0。无需重新安装或清空数据。常用入口只在本机保存。保存的周报随「每周复盘」同步，分享前请检查正文。

[查看操作步骤](https://github.com/Conconcao/qinghe-workbench/blob/main/docs/guide.md)

## v1.1.0 · 2026-12-16

新增[订阅记录](https://conconcao.github.io/qinghe-workbench/#life/subscriptions)，更新[追剧清单](https://conconcao.github.io/qinghe-workbench/#fun/series)和[上线日历](https://conconcao.github.io/qinghe-workbench/#fun/series/calendar)。

- 订阅支持月卡、季卡、年卡、永久和按量计费。可查看到期倒计时、续费状态、余额提醒与收支记录。连续订阅状态仅供记录，请到原服务商处办理取消。
- 追剧可按动漫、电视剧、电影、综艺、纪录片和其他作品分类。连载作品可以不填总集数，正片和衍生节目分别记录进度。
- 选择每周一个或多个更新日及时间，日历自动推算后续集数。可以单独安排加更、花絮或一次性上线。

### 更新与同步

原网址和已保存的记录继续有效。请先保存编辑，导出整站备份，再在电脑、手机上分别联网刷新。在首页「添加到桌面」确认都已显示 v1.1.0 后，再录入新数据。旧版遇到新版数据可能暂停同步，请先更新所有设备，无需清空数据。

保留原有同步范围。已连接 OneDrive 的用户如需同步订阅，请在两端分别进入「OneDrive 同步 → 选择工作台」，勾选「订阅记录」并保存。[查看操作示例](https://github.com/Conconcao/qinghe-workbench/blob/main/docs/guide.md#订阅和追剧)

## v1.0.0 · 2026-12-16

青禾个人工作台首次提供带版本号的下载包。已在使用网页版的用户继续从原图标打开即可，无需迁移数据或重新配置 OneDrive。

- 7 个分类、26 个工具，覆盖生活效率、学习成长、内容创作、职场办公、情感社交、个人成长和兴趣娱乐。
- 支持在浏览器本地记录、添加到桌面、离线启动及导出 JSON 备份。
- 支持可选的个人 OneDrive 同步，已兼容个人版文件下载地址。私人设备可勾选「在此设备上保持登录」，微软仍可能要求再次验证。
- 新增手机扫码入口、使用指南、公开反馈表单和发布前自动检查。

### 下载选择

- [打开网页版](https://conconcao.github.io/qinghe-workbench/)适合直接使用和安装。
- `index.html` 可单独保存到电脑后打开。本地文件模式无法通过微软网页登录。
- `qinghe-workbench.zip` 是完整的 7 文件部署包，适合自行托管。
- `SHA256SUMS.txt` 可核对两个下载文件的完整性。

升级前请保存未提交的编辑。换网址或移动本地文件前，先从首页云朵菜单导出整站备份。
