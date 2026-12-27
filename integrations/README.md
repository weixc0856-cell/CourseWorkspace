# 外部制作能力接入

四个固定快照只供候选评估。注册表没有生产调用或放行入口。主工程不加载外部插件、MCP、TTS 或渲染器。原件位于仓库根 runtime/vendor，受现有忽略规则保护。保留各仓库许可和上游出处，素材、底图、字体及署名单独复核。

## 复现

从工作区根运行。当前验证环境为 Windows、Git 2.56.1、Python 3.12、Node 26.15、npm 11.21，PATH 可找到 FFmpeg 和 ffprobe。prepare 需要支持 clone --revision 的 Git，缺少原件或依赖时联网。已有目录不清理、不更新，若发现异常先保留现场。

```powershell
$py = '.\CourseControl\.venv\Scripts\python.exe'
& $py -B -X utf8 integrations/vendor.py list
& $py -B -X utf8 integrations/vendor.py prepare
& $py -B -X utf8 integrations/vendor.py verify
& $py -B -X utf8 integrations/vendor.py audit
& $py -B -X utf8 integrations/vendor.py catalog explainer-video
& $py -B -X utf8 integrations/vendor.py probe
& $py -B integrations/test_vendor.py
```

每个动作可追加单个注册名。verify 核对 HEAD、Git 工作树和受跟踪入口。audit 输出静态命中路径。probe 会加载选定代码，只在核过源码的版本运行。忽略目录中的依赖仅检查选定版本，未逐文件验签。prepare 不修复半成品环境。

## 2026-12-27 核查

|候选|固定版本前缀|已验能力|暂不启用|
|---|---|---|---|
|explainer-video|59c67820|独立 npm ci 禁安装脚本，three 0.170.0、playwright-core 1.65.2，导入 renderExplainer，枚举 133 个 style.json|browser.mjs 默认含 --no-sandbox。先验证受控浏览器实例、只读本地输入和断网，再试渲染|
|remotion-maps|64def5e6|插件清单声明 MIT，技能 4.0.560 与五份技术指南可读，空目录按提交恢复通过|根目录未见独立许可正文。只作参考，未升级主工程 4.0.539，未接服务或瓦片|
|creator-generalist|f97bca7f|独立 creator-qa-env，NumPy 2.2.6，check_render 和 compare_look 帮助入口及 FFmpeg 工具可用|未运行素材获取、生成或实际影片评分|
|travel-animation|84002927|验证时间曲线与逆函数的五点往返|完整页面依赖 CDN、地图服务和路由请求，未启服务或编码|

本地 runtime/vendor/audit.json 为可再生成的扫描结果。共 1803 个受跟踪文件，按 vendor.py 后缀规则扫 675 个代码和页面文件。其余含 Markdown、数据和资产，地图技能另按文档查阅。关键词只提示复核位置，无法证明实际联网、非确定性或安全性。未完成人工逐行审计。

升级时在独立工作区修改候选提交，重新准备、检查、对照旧版报告，保留旧快照。出现差异先交项目组审查。[项目评审计划](../docs/economic-style-review.md)记录适用范围和复验。恢复时使用上一份注册表和配套快照，不能根据上游最新分支自动晋级。
