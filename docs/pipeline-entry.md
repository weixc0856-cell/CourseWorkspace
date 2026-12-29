# 工程入口收敛与回归

## 工业化交付计划

### 当前优先级 · 2026-12-28

目标是减少每集重复操作、返工和迁移风险。延续 CourseControl 与各项目现有交接规则。历史试验记录仅说明已验证范围。下方 P2–P5 编号沿用原审计记录。

|何时|执行与产物|通过条件及失败处理|
|---|---|---|
|日常维护|仓库根执行 `& $cc pipeline check --core`。核对本机依赖、内容根、三个 Python 包来源与 Remotion 组件打包|两项均通过，报告 scope 为 core。配置缺项须按任务核对。此范围不检查素材、候选快照、声音或成片|
|迁移或依赖变更|执行 `& $cc pipeline doctor` 和 `& $cc pipeline check`，按下方恢复说明检查旧路径|分别检查环境与四项联检。核对新旧报告差异。外部候选出错时保留故障记录，禁止用 core 代替完整结果|
|工程瘦身|依据[目录归属表](workspace-slimming.md)，核对生产引用、使用记录、备份与恢复|逐项判断。未确认写入者、受保护目录和唯一副本原地保留。没有新增缓存清理任务|
|出现重复返工|记录失败输入、受影响工序、人工步骤、时间和输出摘要，在隔离副本复现|一次只改一个故障点。前后对照同一输入，确认未改镜头和上次可用交付不受影响，再考虑扩用|
|实际课程|先按项目交接确认范围、证据和授权。单集制作和工程维护分开|技术检查不放行单集。输入变化重验受影响项，作者审片与发布授权分别记录|

**暂停范围**　保留现有离线目录与固定快照。暂停画廊改版、批量预览、新平台、预制镜头清单和引擎迁移。仅当具体生产任务暴露重复成本，且现有能力不足时，才记录受影响范围、替代方案、回退方式和衡量指标后重新评估。视觉反馈可以记录，无需据此启动新一轮开发。

**调用路径**　engine_router 对已有 Motion 资产保留 Motion Canvas 路由，Canvas 类镜头仍可走 CodeVideo。图表、公式、三维需求继续走现有 Remotion、Manim、Blender 路由。推荐结果与调用统计均不能证明生产用量，暂无退役依据。日常维护不会触发外部模板渲染。

### 2026-12-28 执行记录

- M0 已交[目录归属表与恢复边界](workspace-slimming.md)。Git 快照与本机分别报告，未删除任何历史工程。环境缺项与未确认写入者仍待处理。
- M1 已交[离线风格中心](../README.md#动画风格库)。输入为固定版元数据与一份按 SHA-256 匹配的本机 MP4。输出是可离线打开的单文件 HTML。Chrome 离线测试覆盖 133 个唯一 ID、筛选、对照、样片元数据读取、两个 JSON 导出及 390/1440 像素宽度。132 项缺本地样片，未执行上游演示。卡片的技法描述来自上游，尚未逐项核实。
- M2/M3 仅验证现有 SVG 试验工具。补充了结清边界与三进程抽帧，验证错误报告不能替换上次成功入口。详见[隔离试验记录](economic-style-review.md)。外部模板参数适配已暂停。
- M4 未启动。第二位操作者重建、隔日与跨机复现、长时间负载、成本及人工理解度均未验证。

### 单镜重建与中断恢复

2026-12-28 工程回归使用临时目录与虚构镜头。已有生产状态时，先查看受影响清单和每镜动作。只有新增、内容或场景变化进入画面重建队列。仅改旁白、导演说明或删除镜头仍需处理对应的配音、分镜与合成，空渲染队列不能证明全部完成。画面和声音同时修改时，两类原因都保留。已有镜头单独渲染后保留原旁白指纹，未执行合成时也保留原导演说明指纹。

显式指定镜头且进入渲染适配器后，Manim、Blender、CodeVideo、Motion Canvas 不再仅凭视频时间较新跳过该镜头。普通未选镜头的构建仍使用原缓存策略。阶段级 resume 仍优先校验检查点。未完成渲染或要求合成但未成功时不刷新重建状态。状态和联检报告共用原子写入。

检查点核对阶段、输入、配置和已记录产物。幻灯片目录按文件相对路径及内容校验。仅记录清单的旧捕获检查点会在下次获准续跑时失效。重试前撤销当前阶段的旧成功记录，保留产物与其他阶段记录。恢复读取同一份已验记录，并按构建根还原路径。此机制不能恢复已被外部渲染器覆盖的媒体。

已测五镜头差异与命令生成、混合修改、跳过与中断、目录缺页、模拟 CodeVideo 缓存和状态写入失败。未执行真实单集、跨机恢复或四引擎实渲。制作与审批仍按项目授权执行。

## 目前可用

从工程根设置命令路径。所有检查均不改课程、基线或发行状态。

```powershell
$cc = '.\CourseControl\.venv\Scripts\course-control.exe'
& $cc pipeline list
& $cc pipeline route chart
& $cc pipeline route formula
& $cc pipeline route chart --existing-motion
& $cc pipeline assets GPU
& $cc pipeline components
& $cc pipeline templates
& $cc pipeline check --core
# 以下按需执行。smoke 包含完整联检和隔离合成，日常无需运行
& $cc pipeline check
& $cc pipeline smoke
```

单集只读素材清单使用 `pipeline media <slug>`，要求既有内容目录和检索数据库。错误沿用 media_review 的退出码。无需制作任何镜头即可查询。

|阶段|复用实现|验证和边界|
|---|---|---|
|引擎选择|rendering/engine_router.py|沿用现有五种路由及覆盖优先级。只返回建议，不更改分镜|
|资产与证据|asset_review.py、media_review.py|关键词查复用候选。检查资产路径与 Blender 索引，未归类需人工判别|
|组件与模板|preview-gallery.cjs、external 的命令构造函数|独立预览与外部候选分别列出，数量不等于准入数量|
|联检|check|独立收集资产清单、Blender 索引、组件内存打包、四个快照校验。任一失败退出非零|
|合成验证|smoke|先联检，失败时保留其他检查并跳过合成。成功后调用既有隔离样例、解码和外观检查|

每次 check 或 smoke 生成 runtime/pipeline-reports 下的独立 JSON，保留开始时间、步骤状态、用时和输出。报告可能含本地绝对路径，仅作本机诊断。release 固定为 false。早期版本的 check 报告可能只有三项检查。

## 变更时的复核方法

仅在发生对应变更时使用。日常检查以 pipeline.check.core 单独计数，报告文件前缀为 core。完整联检和合成验证仍分别使用 check 和 smoke。写完临时文件后才生成最终 JSON，中断留下的 tmp 不可作为成功报告。

1. 已落地统一查询与技术检查，保留原始 CLI 供老项目使用。组件与模板升级前后分别留存 smoke 报告，对比失败项和最差镜头。
2. 对 MotionStudio、CodeVideoStudio 和外部模板按相同素材、时长、信息点做隔离对照。记录不能替代的能力、耗时、可读性和人工意见。未验证前不迁移存量镜头。
3. 整合质检前区分截图、拼图、技术诊断、作者审片。分别确认等价输入、输出和失败信号后再停用旧入口。参见[多风格评审](economic-style-review.md)。
4. 仅有独立调用可能的脚本继续保留。下线前要求实际调用记录、替代路径、恢复测试与负责人确认。历史试验恢复方式见[工程瘦身记录](workspace-slimming.md)。

## 回归

```powershell
$py = '.\CourseControl\.venv\Scripts\python.exe'
& $py -B -m unittest discover -s CourseControl/tests -p test_pipeline_cli.py
& $py -B -m unittest discover -s CourseControl/tests -p test_engine_router.py
& $py -B -X utf8 -m unittest discover -s scripts -p 'test_*review.py'
```


## P2 引擎接口与清理

运行 `course-control pipeline compare` 做框架回归。仅使用固定测试信号，禁止传入课程路径或集号。输出 runtime/pipeline-reports/compare-*.json，正常结束及捕获异常后清理中间文件。进程被强制终止时可能留下 engine-comparison-*，清理前先确认所属进程与文件清单。

|路径|独立职责|合并边界|
|---|---|---|
|Motion Canvas|场景生成器、时间线、逐帧导出|保留现有场景与 exporter，复用解码检查|
|CodeVideo|按 seek(t) 捕获本地网页|与 Explainer 共享测试网页、轨迹和验收逻辑，保留自身捕获和验证接口|
|Explainer|seekTo(t) 模板及渲染接口|继续隔离依赖，候选状态不变|

对照使用同一 12 帧位置序列。Motion Canvas 在内存注入独立场景，最后一个位置由结束帧输出。CodeVideo 适配临时副本的浏览器与依赖查找，按 1 倍显示，Explainer 以 2 倍显示再按 0.5 缩放。检查尺寸、帧率、标记宽度、位置和同一路径两次解码哈希。两次均通过仅证明这些接口可重复，不能证明引擎可互换。用时含测试准备开销，不作性能排名。未修改正式调度和上游源码。

## P3–P5 维护入口

```powershell
$cc = '.\CourseControl\.venv\Scripts\course-control.exe'
& $cc pipeline doctor
& $cc pipeline usage
& $cc pipeline overlap
.\scripts\restore-workspace.ps1
```

### P3 质检与清理

smoke 和 compare 共用 integrations/fixture_qc.py 对固定合成信号做解码、尺寸、帧率、轨迹和标记宽度检查。smoke 要求四个外观抽样点。报告存入 runtime/pipeline-reports，新检查的网页和视频随临时目录清理。仅对框架有效。课程的 quality-diagnose、quality-regression、quality-certificate 等命令独立保留。

历史 integration-checks 中三个成功批次的网页、视频和首帧按哈希去重，共 9 件、1573215 字节。共用副本位于 tmpt75vtjz9。原始 JSON 仍保留，历史日志中的旧文件路径可能已失效。

### P4 调用记录与退役

runtime/maintenance/usage.sqlite3 按 pipeline 与 external 的顶层子命令汇总次数、失败次数、最后调用与成功时间、退出码和最近耗时。仅统计启用后的调用，不存检索词和课程名。维护查询及 list 帮助不计入 pipeline 统计。一次联检只计外层命令。路由是推荐，目录查询是检索，二者都不能算实际生产。直接执行脚本、旧生产调度及其他机器不在统计范围内。

unobserved 表示无记录，last_call_failed 表示最近失败，review_idle 表示上次成功调用距今至少 30 天。30 天为初始复核提醒。overlap 只比较现有注册表声明的能力，不能证明行为等价。退役前核对其他入口、历史交付与回归信号，指定替代路径和恢复命令，由项目负责人决定，工具永不自动退役。

### P5 迁移和恢复

doctor 检查 14 项基础路径与工具，其他配置缺失单列。reference_project 和 tts.voice_ref 当前缺失，依赖它们的任务须先恢复对应原件。只读诊断不改本机配置。

迁移后若可编辑包仍指向旧路径，在新工程根运行 `.\scripts\restore-workspace.ps1 -Rebind`。仅在已有 CourseControl 虚拟环境和离线构建缓存时重装控制端三个本地可编辑包，并更新已存在的 ModelingStudio、shared/ai_runtime、ContentQA、KnowledgeStudio 和 ReviewRunner 虚拟环境中的本地包，再运行诊断。它不重建整台机器的依赖、不改 Git 信任、不替换素材。另核对 config/local-paths.yaml 的 workspace、content_root 和其他绝对路径，确认 runtime/maintenance 内本机归档与统计库已随迁。外部快照恢复见 integrations/README.md。
