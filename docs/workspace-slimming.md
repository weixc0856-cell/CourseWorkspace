# 工程瘦身与恢复记录 · 2026-12-27

范围为 CourseWorkspace 本机工程。保留内容根、正式课程、原始素材、交付包、审片证据与存量代码。以下大小按文件长度与硬链接估算，不等于磁盘可用空间实测。

|工序|处置与结果|回退及限制|
|---|---|---|
|P0 Webpack|清理根 .cache/webpack 和 RemotionStudio/node_modules/.cache/webpack 共 26 个 pack 或旧索引，约 1420 MiB|下次打包自动重建，首次会慢|
|P0 浏览器|逐文件 SHA-256 核对后将根 .remotion 与 RemotionStudio/node_modules/.remotion 两处相同的 289 个文件改用硬链接，约 282 MiB，debug.log 单独保留|两个入口均能运行 157.0.8080.0。原位写入会影响两处。升级需用独立新目录，先替换文件再写入，切勿原地修改共享二进制。删除一个路径不会使另一处消失|
|P1 试验|coffee-film、market、market2、market3、press、press-doc 从 RemotionStudio/runtime 归档。约 461 MiB 压至 345 MiB。移除前核对 2558 份文件，另在空目录恢复后逐个验证|本机归档不受 Git 保护，迁移时必须连同清单另存。仅保存文件内容和相对路径，未备份 ACL|
|P1 预览|统一检索 10 个独立预览入口与 11 个合成，保留旧调用。esbuild 内存打包通过|未验证所有画面或外部媒体，两个车流合成共用同一 Studio 入口|
|P2 Manim|保留源码和 uv.lock，移除本机 .venv 约 311 MiB。build_light_3b1b_short 改用 uv run --locked 按需启动|临时环境离线重建 42 个包，Manim 0.22.0 可启动。新机器缺缓存时需要网络。未完整渲染课程|

## 2026-12-28 目录归属与恢复

在临时目录解压 025bed4 的 Git 快照，repo_root_audit 返回零项。本机同一检查仍报四项，Git 索引中 build、runtime 和 .cache 路径合计零项。快照只验证目录布局，未验证新机依赖安装。下表保留本机差异，不更改检查白名单。

|位置|使用者和内容|处置与恢复|
|---|---|---|
|build/_shared、_experiments、_logs 和根日志|yt-venv、试验、排查脚本、截图及历史运行记录。部分写入者未确认|保留原件。禁止按日志后缀批删。新课程产物按内容根分集写入，旧脚本须逐项核对引用后再迁|
|runtime/vendor|integrations/vendor.py 读取的四个固定快照和独立环境|按[接入说明](../integrations/README.md)核对提交，在空环境准备后运行 verify，不覆盖异常目录|
|runtime/maintenance|remotion_archive.py 使用归档与清单，CourseControl 维护 usage.sqlite3|迁移时一起备份。归档本次 verify 核对 2558 项通过。调用统计不能由 Git 重建|
|runtime/integration-checks、pipeline-reports、preview-*|隔离试验、命令报告和本地样片|目录可由 style_center.py 重建，试验报告和预览原件分别保留。清理前查引用与摘要，避免破坏证据|
|runtime/course-asr、ep02-tools、casting 及散文件|语音与历史制作工具、媒体、脚本，部分来源待核实|不自动迁移或删减。优先核对依赖清单、授权和历史路径|
|.cache/t212-publish、.cache/t213|汽车课历史保护区|只读登记，不迁移、不重跑、不清理|

本机 pipeline doctor 基础检查通过，reference_project 和 tts.voice_ref 仍缺失。依赖这两项的任务须先恢复配置指向的原件。旧记录的 Manim 环境已再次存在，不能把上次释放量累计为当前收益。本轮仅移除了 scripts、CourseControl 源码和测试中的 473 个 Python 字节码文件，共 5,660,783 字节。

## 操作入口

在工程根运行。归档位于 runtime/maintenance/legacy-remotion.zip 和 legacy-remotion.json。verify 只读，restore 要求六个目标目录均不存在。restore 后可用 compare 对比本地与归档。

```powershell
.\CourseControl\.venv\Scripts\python.exe -B scripts/remotion_archive.py verify
.\CourseControl\.venv\Scripts\python.exe -B scripts/remotion_archive.py restore
node RemotionStudio/scripts/preview-gallery.cjs --check
node RemotionStudio/scripts/preview-gallery.cjs PreviewWake
uv sync --locked --project ManimSandbox
.\CourseControl\.venv\Scripts\course-control.exe external smoke
```

清理后四仓库合成检查通过，12 帧轨迹与 4 个视觉样本符合预期。该检查使用本机 Chrome，不覆盖 Remotion Headless Shell 的完整渲染。

## 以后如何决定是否下线

1. 试作工具 assemble_pilot_dynamic、build_clean_short_sample、generate_short_episode_cards 暂保留。先找到对应成品与重建命令，确认没有唯一功能后再归档。
2. create_contact_sheet 拼接图片，generate_slide_contact_sheet 负责截图。二者职责相邻，先用同一输入验证替代链路。sync_to_course_content 和 verify_physics_template 也需核对调用者。golden_check 有历史调用，保留回归价值。
3. 不因缺少按名引用下线独立 CLI。按月记录引擎、调用者、最后成功日期、输出和替代路径。优先复查 MotionStudio、CodeVideoStudio 与新增动画能力的重叠。
4. 内容库另案处理。build 与 deliver 的相同副本、CFD 结果和历史版本需先标清交付、自包含要求、可复现性和回退用途。本轮未触碰这些文件。

[CourseControl pipeline](pipeline-entry.md)
