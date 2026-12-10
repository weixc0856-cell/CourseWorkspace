# 决策记录（ADR）

格式：每条只记录**已生效**的决策、理由与后果。历史细节见 `<内容根>/archive/`。
状态：`accepted` / `superseded`。

| 编号 | 决策 | 状态 |
| --- | --- | --- |
| D-001 | 分层架构 | accepted |
| D-002 | 双文件契约 | accepted |
| D-003 | 内容独立 | accepted |
| D-004 | Motion Canvas 人工导出（已由 D-054 取代） | superseded by D-054 |
| D-005 | Remotion 素材访问 | accepted |
| D-006 | 五状态语义 | accepted |
| D-007 | Blender 双 Schema | accepted |
| D-008 | 本地模型跨进程锁 | accepted |
| D-009 | 内容审查独立 | accepted |
| D-010 | 上下文预算 | accepted |
| D-011 | 模型硬件 | accepted |
| D-012 | 取消 8082 | accepted |
| D-013 | Manim 定位 | accepted |
| D-014 | 不伪装自动化 | accepted |
| D-015 | IR v2 增量扩展 TEXT / CURVE / ORTHO | accepted |
| D-016 | 二维标注契约 | accepted |
| D-017 | 二维字体捆绑 | accepted |
| D-018 | 材质预设展开 | accepted |
| D-019 | 科学着色语义 | accepted |
| D-020 | 受限表达式 | accepted |
| D-021 | 代码/终端会话证据链 | accepted |
| D-022 | VS Code 会话 | accepted |
| D-023 | Python 工具链与离线验证 | accepted |
| D-024 | Manim 动画轨道 | accepted |
| D-025 | Rust 执行环境 | accepted |
| D-026 | 课程生产统一契约 V1 | accepted |
| D-027 | E6 V0 只读适配 | accepted |
| D-028 | 本地优先、远程回退 | accepted |
| D-029 | 路径卫生与环境配置 | accepted |
| D-030 | V1-D/E 兼容层 | accepted |
| D-031 | 英文旁白与情绪控制（R1） | accepted |
| D-032 | 时长权威与窗口（R1） | accepted |
| D-033 | 输入摄取与人工批准门（R1） | accepted |
| D-034 | 双语字幕与双版本成片（R1） | accepted |
| D-035 | TimelineSpec 驱动 Remotion（R1） | accepted |
| D-036 | Code2Video 只做镜头级接入 | accepted |
| D-037 | video-production-skill 只吸收规范 | accepted |
| D-038 | HyperFrames 仅作为可选 HTML 渲染/lint 后端 | accepted |
| D-039 | VideoZero 作为 Motion Canvas 自动导出的候选（已由 D-054 取代） | accepted |
| D-040 | 技术雷达机制 | accepted |
| D-041 | Claude Code 作为受控外部代理，不进入 CourseControl 运行时 | accepted |
| D-042 | 课程生产 AI 默认后端全量切换为 Claude Code | accepted |
| D-043 | Scene-first 合成模式（compose.mode=scene） | accepted |
| D-044 | 公式采用 LaTeX 单一源 + KaTeX/Manim 分工 | accepted |
| D-045 | 科学图形先接入 SymPy + Matplotlib + SciencePlots | accepted |
| D-046 | 动画先建立视觉导演层，不继续扩充工具链 | accepted |
| D-047 | 取消抽帧/关键帧评审关卡 | accepted |
| D-048 | 导演层作为独立设计层，先 handoff 不接 build | accepted |
| D-049 | 制片层独立于导演层，交付以证据为准 | accepted |
| D-050 | 版式作为导演职责，先模板后场景 | accepted |
| D-051 | 全局采用明亮科技编辑配色，语义色只表达对象 | accepted |
| D-052 | 借鉴纪录片运镜：静帧慢推/平移，不引入音乐与生图 | accepted |
| D-053 | 长序列模拟用 Three.js/CodeVideo，Blender 只做 hero 镜头 | accepted |
| D-054 | Motion Canvas 无头导出用 core Renderer + 帧接收器 | accepted |
| D-055 | 独立代码审核用 ReviewRunner，默认隔离本机 Codex 配置 | accepted |
| D-056 | 五条质量防线 P0 落地；5 分钟校准课与 Shorts 分开 | accepted |
| D-057 | 校准课改为动画驱动的 scene 模式；deck 模式不再用于机制解释 | accepted |
| D-058 | 运行时版式检查逐 beat 执行，并可作为渲染硬门禁 | accepted |
| D-059 | 校准课迁移到样片架构：MovingCameraScene + 实测时钟 + 逐动画相机漂移 | accepted |
| D-060 | 撤回补偿性相机漂移；用导演节拍与字幕分层解决静止与遮挡 | accepted |
| D-061 | 后处理复用 three.js 官方 addons；捕获增加 GPU/JPEG 显式开关 | accepted |
| D-062 | 第三方依赖准入：复用优先、负面效果否决、更新要校核 | accepted |
| D-063 | 品牌层独立于内容生产，复用既有色板，片头片尾在成片之后拼接 | accepted |
| D-064 | 教材知识库用页级事实 + SQLite FTS5，claim 验证保持 pending | accepted |
| D-065 | 多视觉语法生产系统：质量统一、语法分档、镜头为生产基元 | accepted |
| D-066 | 多视觉语法生产系统 P1–P4 落地 | accepted |
| D-067 | 品牌画面全英文、片尾只做 CTA、正片为原子资产并核验音频对齐 | accepted |
| D-068 | 品牌拼接必须经 MPEG-TS 重封装，并用帧间距门禁 | accepted |
| D-069 | 片尾主轴按像素对齐，标签不得依附局部文本 | accepted |
| D-070 | 垂直领域接入：品牌帧移除内容分类标签，领域方案只写内容 | accepted |
| D-071 | 质量以交付为准，运动语法阈值降为诊断指标 | accepted |
| D-072 | Production Stabilization：两种生产单元、质量状态机与标准交付包 | accepted |
| D-073 | 配置解析一次、快照不可变、指纹进入 resume | accepted |
| D-074 | Build 阶段检查点与顶层 resume | accepted |
| D-075 | Blender 任务统一入口，两代 Schema 并存但不可混淆 | accepted |
| D-076 | V1 时间线的 legacy 字段必须登记，未登记即失败 | accepted |
| D-077 | 缺失证据必须分类，未分类即失败 | accepted |
| D-078 | 八类镜头能力是生产边界 | accepted |
| D-079 | WARN 分类与统一裁决队列 | accepted |
| D-080 | 外部资产进入交付包，three.js 只保留一份 | accepted |
| D-081 | 探针与生产入口分离 | accepted |
| D-082 | C-16 片头延期，不阻塞 V1 | accepted |
| D-083 | 知识视频质量基准：以成片质量为准，不以时长或动画类型作为契约 | accepted |
| D-084 | 所有视频英文制作，字幕英上中下 | accepted |
| D-085 | 构建临时区与最终交付区分开 | accepted |
| D-086 | 汽车空气动力学：以 14 章 PDF 为结构基准，样板 B01+B02 直接做 20–24 分钟 | accepted |
| D-087 | 主生产路线：Slide-first, Motion-enhanced, Narration-led | accepted |
| D-088 | 汽车空气动力学：恢复 30 集预算，E03/E04 各自成集 | accepted |
| D-089 | 采纳工业化生产流程 V2.0，按工作包逐步落地 | accepted |
| D-090 | 汽车空气动力学样板口径：书为内容权威、真实 CFD 为案例证据、C 版旁白默认、Cp 上限 1 | accepted |
| D-091 | 落地 V2 契约层与质量闭环（M1–M6），产品边界不变 | accepted |
| D-092 | PRD v2.0：双生产模式与无人值守目标 | accepted |
| D-093 | 汽车空气动力学改为 10 分钟单集、9 集入门专题 | accepted |
| D-094 | 汽车空气动力学全书定为 90 集大纲 | accepted |
| D-095 | 汽车空气动力学：书为唯一依据，本轮不做真实仿真案例 | accepted |
| D-096 | 新闻类升级为调查报道标准，作废“新闻禁用 BGM” | accepted |
| D-097 | 交付质量为唯一门禁，音乐策略不再拦截 | accepted |
| D-098 | 编辑口吻定为「有锋芒的调查解说」，反讽为调味不是门禁 | accepted |
| D-099 | 新闻素材不设授权门禁，切片与网页滚动直接用 | accepted |
| D-100 | 预览/发布双模式：先缩短反馈循环，再谈自动化 | accepted |
| D-101 | 三条生产方向：课程、新闻、3 分钟 Vibe | accepted |
| D-102 | 主题视频源码与素材归内容根 | accepted |
| D-103 | 复用优先写入硬约束：能用现成的绝对不重复造轮子 | accepted |
| D-104 | 三维场景拆成资产库 / 环境 / 镜头三层 | accepted |
| D-105 | 内容哈希只覆盖可复算事实，审批状态单独存放 | accepted |
| D-106 | 交付顺序：release-approve → package → package-verify | accepted |
| D-107 | 开发回归与生产检查分开，路径边界先于修复 | accepted |
| D-108 | 汽车空气动力学改为 14 章 / 13 模块 / 180 集 | accepted |
| D-109 | T1-01 唯一 canonical lesson 与主题锁 | accepted |
| D-110 | 180 集合同、身份绑定与审核冻结 | accepted |
| D-111 | 课程链解耦：内容根解析、计划块与显式绑定（2026-11-18） | accepted |
| D-112 | T1-01 从书重建与管线硬化（2026-11-18） | accepted |
| D-113 | T1-01 改为 Ch1 §1.1 范围；旧 Claim 退役、新 Claim 登记（2026-11-18） | accepted |
| D-114 | 个人 IP 内容生产系统作为顶层目标，并入现有 SSOT（2026-11-18） | accepted |
| D-115 | 品牌身份扩展到 WAYNE WEI（2026-11-18） | accepted |
| D-116 | 丢弃 BrandIntro 与过期文档，文档层合并精简（2026-11-20） | accepted |
| D-117 | 上下文纪律与证据门即时落实（2026-11-21） | accepted |
| D-118 | 追认 T1-01 分镜 schema v2 变更（2026-11-21） | accepted |
| D-119 | 分镜素页根治：deck 编译器 + 设计绑定门（2026-11-21） | accepted |
| D-120 | T1-01 视觉基准指定与 deck 视觉拒收（2026-11-21） | accepted |
| D-121 | 反复出错根因链与问责（2026-11-21 深挖） | accepted |
| D-122 | 外部 Skill 视觉规则评审裁决（2026-11-22） | accepted |

---

## D-001 分层架构

**背景**：早期幻灯片、动画、视频混在一个工程里，任何人改动都可能破坏另一个人的产物。

**决策**：内容（`lessons/`）、展示（`CourseSlides`）、动画（`MotionStudio` / `ManimSandbox`）、三维（`BlenderStudio`）、合成（`RemotionStudio`）、控制（`CourseControl`）、共享（`shared/`）分层；工程之间只通过文件契约交换数据。

**后果**：每个工程可独立验证；代价是契约变更需要同步多处。

## D-002 双文件契约

**背景**：口播稿混进幻灯片会导致观众看到讲稿，也让页数统计失真。

**决策**：`slides.md` 只放观众可见内容；`lecture_notes.md` 按 `### Slide N` 分块，每块四要素（时长预算、动画切入、技术核查、逐字口播）。

**后果**：页数可被程序校验（V-03/V-04）；作者需要维护两份文件。

## D-003 内容独立

**背景**：R1 之前课程在 `CourseSlides/lessons/`，内容被展示引擎"拥有"。

**决策**：迁移到根级 `lessons/`；任何渲染工程只读。

**后果**：更换展示引擎不影响内容；旧路径不再出现。

## D-004 Motion Canvas 人工导出（已由 D-054 取代）

**背景**：Motion Canvas 3.17.2 没有 CLI 渲染入口，官方只提供编辑器 RENDER 按钮。

**备选**：Playwright 驱动编辑器（依赖 UI，易碎）；自建 headless exporter（逆向 API，维护成本高）。

**决策**：人工导出到 `build/<slug>/animation/<scene-stem>.mp4`，控制层只校验。缺失时 `skipped` + `incomplete`。

**后果**：纯 Motion 课程在导出前无法 `pass`；这是有意的，避免伪造通过。

## D-005 Remotion 素材访问

**背景**：Remotion 只能通过 `public/` 访问静态文件，而产物必须留在 `build/`。

**决策**：`stage-assets.mjs` 把 `shots.json` 声明的文件复制到 `public/staging/<slug>/`；合成成功清理，失败保留。路径经 `staticFile()` 解析。

**后果**：`build/` 仍是唯一产物源；staging 是唯一临时目录。

## D-006 五状态语义

**决策**：`pass` / `fail` / `skipped` / `not_run` / `not_applicable`；verdict 只能是 `pass` / `fail` / `incomplete`。

**后果**：报告必须解释每个非 pass 阶段；`incomplete` 不等于失败，但绝不算完成。

## D-007 Blender 双 Schema

**背景**：v1 是课程流水线的最小渲染任务（`output`、`format`、`resolution`、`fps`、`frames`、可选 `blend`）；v2 是完整场景描述（对象、材质、相机、灯光、GN、动画）。

**决策**：保留两代，按用途分工：

- v1：`BlenderStudio/tasks/<lesson>/*.json`，由 `render:blender` 阶段消费；
- v2：`BlenderStudio/tasks/scene-system/` 与 `ModelingStudio/tasks/`，由 `scene-run` 消费。

两代都有独立校验器；不合并，因为 v1 的极简契约是课程夹具的稳定接口。

**后果**：需要明确文档标注，避免新任务误用 v1。

## D-008 本地模型跨进程锁

**背景**：进程内互斥无法约束多个 Agent/项目同时调用 8080；用户要求严格串行。

**决策**：`shared/ai_runtime` 提供文件锁（原子创建 + PID + 陈旧回收），任务全程持锁；服务只由持锁者启动，且只停止自己启动的实例。

**后果**：并发调用会排队或 `blocked`；硬杀进程可能留下陈旧锁，由回收机制处理。

## D-009 内容审查独立

**决策**：模型审查调用只出现在 `ContentQA`；它只读课程、只写 `build/<slug>/review/`，不影响构建 verdict。无凭据时 `blocked`，不降级到本地模型。

**后果**：内容审查可以独立演进；构建仍可离线复现。

**2026-11-08 补充**：默认后端已按 D-042 切到 Claude Code；`backend: api` 仍可显式启用。独立、只读与 `blocked` 语义不变。

## D-010 上下文预算

**决策**：默认 16K，复杂任务 32K，硬上限 64K；请求前估算，超限抛错并要求拆分。

**后果**：长资料必须切分并保留来源；不允许静默截断。

## D-011 模型硬件

**背景**：全局约定文本模型 CPU-only；视觉模型需要 GPU 才能可用。

**决策**：文本模型（planner/coder）保持 `-ngl 0`；视觉模型保留现有 SYCL 配置（用户既有环境，不擅自修改）。ComfyUI 与 GPU 视觉模型不得同时运行。

**后果**：视觉阶段占用 A750；与 ComfyUI 的时间冲突由人工调度。

## D-012 取消 8082

**背景**：多份文档写“预览备用 8082”，代码从未实现。

**决策**：删除该约定；预览与截图统一使用 8081，端口被占用时截图复用现有实例。

## D-013 Manim 定位

**背景**：`ManimSandbox` 有 demo 与适配器，但当前没有课程使用。

**决策**：保留为可选能力与回归样例，不强行接入课程；接入需要新的 `storyboard` 镜头与真实验收。

## D-014 不伪装自动化

**决策**：人工导出、内容占位、凭据缺失、模型不可用都必须作为状态出现在报告与交付清单中。

**后果**：真实课程的 `incomplete` 是合法交付状态；补全责任在内容作者。

## D-015 IR v2 增量扩展 TEXT / CURVE / ORTHO

**背景**：P1a 需要文字、曲线与正交相机，而 IR v2 原本只有 9 种图元、`MESH`/`EMPTY` 两类对象和透视相机。

**评估**：新增对象类型 `TEXT`/`CURVE`、对象子结构 `text`/`curve`、相机字段 `projection`/`ortho_scale`，以及 `scene.text_objects`/`scene.curves`/`scene.cameras` 三条验收检查，均为增量变更：旧任务缺省值不变，原有 5 个合法与 6 个非法夹具结论不变，双端一致性测试通过。

**决策**：保持 `schema_version: 2`，不升 v3；字段与取值范围写入 [Blender 场景任务 IR v2](Blender场景任务IR-v2.md) §5.1.1 与 §6。

**后果**：旧任务与 `base_blend` 路径无需迁移；后续若修改既有字段语义或收紧既有校验，仍须升版本并提供迁移说明。

## D-016 二维标注契约

**背景**：PBR 评估（Q4）已定：二维标题、图例、单位说明不得硬编码在 Remotion 组件里。

**决策**：`storyboard.yaml` 新增可选 `annotations`；`collect` 按页面预算与 `cue_seconds` 解析为绝对时间，写入 `shots.json.annotations[]`；Remotion 只渲染该字段，不读取课程内容。

**后果**：标注随 `shots.json` 进入产物与报告；`verify` 新增 V-22。旧 `storyboard.yaml` / `shots.json` 不带该字段时按空列表处理，`schema_version` 保持 1。

## D-017 二维字体捆绑

**背景**：Remotion 之前只依赖系统字体栈，中文与拉丁字形的可用性和度量随机器变化，`NFR-01 可复现` 因此有隐患。

**决策**：只读使用 Noto Sans SC（SIL Open Font License 1.1）的 Regular，vendor 到 `RemotionStudio/public/fonts/`，由 `@remotion/fonts` 的 `loadFont` 在渲染前加载；`design-tokens` 的 `fonts.sans` 增加该家族。Blender TEXT 仍用内置 Bfont，不加载外部字体。

**后果**：二维字幕与标注跨机器一致；字体文件（约 1.1 MB + 13 KB）入库并携带 OFL 许可证。只捆绑 400 字重，粗体为合成粗体。

## D-018 材质预设展开

**背景**：常用材质应当复用，但 Blender 内置校验器不应重复实现预设查找，也不应让任务文件包含两份真值。

**决策**：`preset` 是控制层概念；`scene-validate` 与 `scene-run` 在双端校验前调用 `scene_presets.expand_task`，Blender 只接收展开后的 `shader` + `params`。manifest 记录预设来源、源任务哈希与展开任务哈希。

**后果**：预设可独立演进；未知预设、预设与 `shader`/`params` 混用都会在校验期失败。旧任务不受影响。

## D-019 科学着色语义

**背景**：云图必须让颜色与物理量一一对应；由模型推测范围或单位会让画面变成错误陈述。

**决策**：`scientific_colormap` 是独立 shader，不继承 PBR 参数；`source_attribute`、`min_value`、`max_value`、`units`、`colormap` 全部必填，不提供 `auto`；色标定义只在 `shared/colormaps.json`，Blender 与 Remotion 共用。点属性由声明式字段 `axis` / `distance` / `noise` 生成，不接受任意表达式。

**后果**：缺元数据直接校验失败；色标与材质不会出现两套颜色；P4 只扩展字段来源，P5 只替换数据源。

## D-020 受限表达式

**背景**：参数化曲面与表达式属性需要在控制层和 Blender 内置校验器中得到一致结论；两侧各写一份 AST 白名单必然漂移，而 `eval` / `exec` 违反工程红线。

**决策**：新增纯标准库包 `shared/scene_expr`，控制层通过 uv 路径依赖引用，Blender 通过 `shared/scene_expr/src` 加入 `sys.path`；表达式只做 AST 白名单校验与递归解释，不调用 `eval`。

**后果**：双端共用同一实现；表达式上限、函数白名单与求值错误只有一处定义。旧任务不受影响。

## D-021 代码/终端会话证据链

**背景**：代码与终端课程需要真实执行、可断言、可录制，不能用录屏代替正确性。

**决策**：会话由 `SessionSpec` 描述；Docker 内 `container_runner` 执行并分离 stdout/stderr；宿主 `session_runner` 断言并写 `result.json`；mintty + gdigrab `hwnd` 录制 `session.mp4`；`validation.json` 给出 V-23（执行）与 V-24（录制）。V1 以 VoxCPM2 生成旁白，固定 timesteps=10，不做 draft profile。

**后果**：执行、展示、视觉证据分离；录屏失败不掩盖执行失败，反之亦然。8080 不在本能力范围内。

## D-022 VS Code 会话

**背景**：VS Code 的 Electron 窗口在 gdigrab 下为黑屏，且外部脚本无法稳定向编辑器打字。

**决策**：仓库内 `CourseDemo` 扩展通过 `TerminalShellIntegration.executeCommand` 执行命令，立即消费 `read()`，以 `onDidEndTerminalShellExecution.exitCode` 为退出码（`undefined` 判失败）；录制改用 `PrintWindow` 逐帧 + ffmpeg rawvideo，不再依赖 gdigrab/ddagrab 的区域捕获。

**后果**：执行证据来自被录制的同一终端；录制与执行解耦。VS Code 版本需支持 shell integration（本机 1.145.1 已验证）。

## D-023 Python 工具链与离线验证

**背景**：pip/uv/venv 课程需要展示安装过程，同时证明产物不依赖网络。本机 Docker 容器到 PyPI 的 TLS 被代理/TUN 阻断，真实联网演示暂时不可用。

**决策**：`SessionSpec` 增加 `offline_commands`：在线容器（`network: bridge`）完成 venv 与安装，第二个 `network: none` 容器挂同一 `/work` 执行导入断言，V-25 检查离线结果。联网演示使用本机 8899 的只读 wheelhouse HTTP 索引（容器经 `host.docker.internal` 真实下载），不伪装成公网 PyPI；`trim` 按命令起止时间剪掉等待区间。

**后果**：安装、离线可运行与等待剪辑都有真实证据；真实公网 PyPI 仍受本机代理/TUN 限制，需要时再解决。

## D-024 Manim 动画轨道

**背景**：3Blue1Brown/Reducible 风格需要确定性数学动画，不是录屏。

**决策**：Manim 只作为渲染引擎；FFT 作为技术基线（验证坐标系、曲线、时间轴、输出），Transformer 作为产品基线（复杂概念拆解），最终仍进入 Remotion/FFmpeg 合成。复刻定义为表现手法与结构对齐，不逐帧复制。

**后果**：动画轨道与代码录屏轨道解耦；E5 基线已渲染，E6 尚未开始。

## D-025 Rust 执行环境

**背景**：E4 需要真实 cargo 执行；本机 Docker Hub/镜像加速器 TLS 握手超时，无法拉取 Rust 镜像。

**决策**：E4 先用 host VS Code + Git Bash（Rust 1.97）执行并录制，保留 `SessionSpec` 契约；Docker Rust 镜像可用后切回容器，不改课程镜头。

**后果**：Rust 镜头有真实执行证据，但隔离级别低于 Docker；报告中明确标注 `kind: host`。

## D-026 课程生产统一契约 V1

**背景**：课程、Manim、Session、E6 各自用秒/毫秒/帧描述时间；课程报告、session 证据、E6 manifest 是三套事实。直接统一会重写稳定轨道，继续放任则无法跨轨道验收。

**决策**：新增规范化契约层 V1（`LessonSpec / ShotSpec / NarrationSpec / TimelineSpec / EvidenceManifest / RenderManifest`），作为 `lesson.yaml`、`storyboard.yaml` 之上的只读规范化视图；时间线以整数帧为唯一事实，毫秒只出现在 WAV/SRT/FFmpeg 边界，秒只保留在旧契约并由适配器一次换算；所有素材用 `AssetRef`（路径 + sha256 + bytes + kind + origin + version）；E6 V0 manifest 只读适配，人工 `checks` 不进入 V1 自动检查。V1 不替换作者文件，不重写 Manim/Session/Blender 核心。

**后果**：现有轨道行为不变；V1-B 已实现模型、Schema、整数时间换算与测试（`contracts_v1.py` / `timecode.py`，CourseControl 116 个用例）；V1-C 再迁移 E6 manifest；任何 `skip` 或人工 `pass` 不得写成自动通过。设计稿与示例见 `docs/课程生产统一契约V1.md`、`docs/contracts/examples/`，实施报告见本地归档 `<内容根>/archive/V1/V1-B-实施报告.md`（不入库）。

## D-027 E6 V0 只读适配

**背景**：E6.1–E6.4 已产成片，但只有整段 `narration.wav`、没有 `lesson.yaml` / `storyboard.yaml`，也没有逐段旁白音频。直接生成 `LessonSpec` / `NarrationSpec` / `TimelineSpec` 需要伪造作者文件或音频。

**决策**：新增 `legacy_e6.py` 与 `e6-adapt`：只读 V0 manifest 与媒体，用 ffprobe、sha256、SRT 解析生成 `RenderManifest`；V0 `checks` 只进入 `legacy.manual_checks`，`manual_checks_trusted=false`；`RenderManifest.source=null` 仅允许在提供 `legacy.v0_manifest` 时使用；不修改 V0、不重渲染 E6。

**后果**：E6 产物可被 V1 描述，本地 36 条自动检查为 35 pass + 1 not_applicable；混合旁白与推断的段起点明确记录，不冒充完整规范化课程。后续如需 `NarrationSpec` / `TimelineSpec`，必须重新生成逐段音频或补作者文件后再迁移。

## D-028 本地优先、远程回退

**背景**：8080 同一时间只允许一个本地模型实例；用户其他项目或 `start_server.bat` 占用时，ModelingStudio 的完整流程会被阻塞。用户已有 DeepSeek API 环境变量，可作为 8080 被占用时的远端回退。

**决策**：在 `shared/ai_runtime` 增加 `remote.py` / `routing.py`。远程端点按 **OpenAI 兼容协议**实现，`provider` 可配置（DeepSeek 只是当前实例，也可是 openai-compatible 或其他实现）。本地 8080 始终先尝试；仅当 `config/model-routing.yaml` / `.env` 显式启用、key 环境变量存在、且失败原因属于 `busy` / `start_error` / `lock_timeout` / `missing_executable` 时切换。通用变量为 `REMOTE_PROVIDER` / `REMOTE_BASE_URL` / `REMOTE_MODEL` / `REMOTE_VISION_MODEL` / `REMOTE_API_KEY_ENV`，DeepSeek 兼容 `DEEPSEEK_*`。远程路由不持有 8080 锁；任务记录新增 `provider=local|remote`，并写实际模型。视觉阶段只有配置 `vision_model` 且 `supports_vision=true` 才回退，不把图片交给文本模型。密钥只从环境变量读取，不进入配置、日志、异常或健康输出。

**后果**：本地仍严格串行；远程调用可并行，但不冒充本地。远程不可达或无凭据时仍按 `blocked`/失败处理，不静默降级。默认远程模型为 `deepseek-flash`；该模型支持图像理解，视觉阶段也可回退。所有 DeepSeek 调用固定 `deepseek-flash`，`deepseek-v4-pro` 已禁用，配置层会拒绝。配置参考 `config/model-routing.example.yaml`，本机文件被 `.gitignore` 忽略。

## D-029 路径卫生与环境配置

**背景**：代码和文档中曾出现本机盘符与 Program Files 的绝对路径；虽然运行配置已忽略，但跟踪文件仍会暴露机器信息。

**决策**：跟踪文件只使用相对路径或 `<AI_ROOT>` / `<VOICE_REF_WAV>` 等占位符；本机路径只允许出现在被忽略的 `config/*.yaml`、`.env`、`ModelingStudio/config/workflow.yaml`。新增 `config/model-routing.example.yaml`、`.env.example`；`.gitignore` 改为忽略 `config/*.yaml`（保留 `*.example.yaml`）与 `.env*`。新增 `scripts/check_paths.py` / `check-paths.ps1` 并接入 `check.ps1`。

**后果**：干净克隆不包含本机路径；新增检查会在提交前拦截盘符或用户目录绝对路径。代码中的 Program Files 固定回退改为 `shutil.which` + `ProgramFiles` 环境变量，缺失时明确报错。

## D-030 V1-D/E 兼容层

**背景**：V1 模型已存在，但主链仍用秒制 `shots.json`，Session runner 仍写旧 `evidence.json`。直接替换消费者会重写 Remotion 与 runner。

**决策**：V1-E 新增 `v1_timeline.py`，在 `collect` 后写 `contracts/timeline.spec.json`，并提供 `shots_from_timeline` 回写；`TimelineVideo` 增加可选 `track` / `metadata`，`TimelineSpec` 增加可选 `metadata` 承载旧二维标注。V1-D 新增 `session_evidence_v1.py`，把现有 `evidence.json` 升级为 `EvidenceManifestV1`；缺失录屏不伪造，存在 `recording.json` + `session.mp4` 时记录 `recording_result_inferred=true`。

**后果**：V1 时间线与证据可被查询和校验，Remotion/Session runner 行为不变。`shots_from_timeline` 只支持整数帧率回写；V1 原生 Session/SessionSpec 与 Remotion 切换仍待后续评审。

## D-031 英文旁白与情绪控制（R1）

**背景**：课程默认旁白语言需要统一；VoxCPM2 的情绪/风格控制只在 `reference_only`（仅 reference_wav）路径生效，`prompt_wav + prompt_text` 的“ultimate cloning”会忽略括号提示。

**决策**：R1 起默认英文旁白；`narration.script.json` 的每个 segment 可带 `style`（如 `(warm, measured pace)`）；整课批处理默认 `reference_only`，`prompt_reference` 作为显式回退并记录 `style_applied=false`。单段 `narrate` 仍默认 `prompt_reference`，新增 `--mode reference_only`。情绪提示只进入 TTS 请求，不进入正文或字幕。

**后果**：英文语气可控，但相似度略低于 transcript-guided cloning；换英文参考音只需配置 `tts.voice_ref_en`，不改代码。

## D-032 时长权威与窗口（R1）

**背景**：页面预算、旁白实测、成片时长三者容易形成多套权威。

**决策**：`lesson.yaml.duration` 是唯一课程级契约；页面级按 `narration.timing` 单向选择：`planned` 读 `lecture_notes.md` 的 `时长预算`，`measured` 读 `narration.meta.json` 的实测页跨度。`collect` 写出冻结的 `shots.json` / `timeline.spec.json`，`verify` 不再反推。V-26 检查计划/实测/重复权威，V-27 检查成片窗口；越窗失败，不自动拉长。

**后果**：20 分钟课程可以按真实音频落时间线；内容不足时先补内容，不用停顿凑时长。

## D-033 输入摄取与人工批准门（R1）

**背景**：需要从用户提供的网页/文档生成课程候选，但不能让 AI 直接改写正式课程。

**决策**：新增 `ingest` / `digest` / `brief` / `outline` / `script` / `content-draft`，候选写入 `build/<slug>/authoring/candidates/`；`author-accept` 按 sha256 提升到 `lessons/<slug>/` 并写 `authoring/approval.json`。`narration-build` 与 `subtitles-build` 验证批准哈希；V-33 在 validate 阶段检查批准门。输入 v1 只支持 URL / Markdown / TXT。

**后果**：AI 可大幅提速草稿，但事实与措辞仍由人工批准；PDF/DOCX 与批量抓取延期。

## D-034 双语字幕与双版本成片（R1）

**背景**：用户要求字幕版与无字幕版；字幕版按 NewsStudio（原 YouTube-B，仓库外的本地 NewsStudio 仓库）的 ASS + ffmpeg 烧录方式。

**决策**：字幕英文在上、简体中文在下；输出 SRT/ASS/VTT。`subtitles-build` 以实测音频段为边界规划 cue，逐 cue 翻译并校验条数；`subtitles-accept` 写 `lessons/<slug>/subtitles.srt`。Remotion 渲染干净母版 `final/course-video.mp4`，`adapters/burn.py` 用 ffmpeg `ass=` 烧录 `final/course-video-captioned.mp4`（QSV，失败回退 libx264）。Windows 路径必须写成 `ass='D\:/...'`。V-28/V-31 检查字幕版与 cue 契约。

**后果**：同一课程同时有干净版与字幕版；字幕同步依赖真实音频段边界，不做逐字 ASR 对齐。

## D-035 TimelineSpec 驱动 Remotion（R1）

**背景**：`shots.json` 仍是 Remotion 的唯一输入，V1 时间线只是并列视图。

**决策**：新增 `CourseTimeline` composition，直接读取 `contracts/timeline.spec.json`（整数帧、video/audio/subtitles/metadata）；`stage-assets.mjs --timeline` 按 TimelineSpec 收集素材；`adapters/remotion.py` 默认使用 `CourseTimeline`，旧课程可通过 `compose.renderer: legacy` 继续用 `shots.json`。`shots_from_timeline` 保留为回写兼容。

**后果**：合成由 V1 时间线驱动；旧路径仍可回退。E6/E6.5 的 standalone 产物不强行并入课程。

## D-036 Code2Video 只做镜头级接入

**背景**：Code2Video 的 27B 模型与 Skill 对动效镜头有价值，但部署成本高；我们的课程编排已由 CourseControl 承担。

**决策**：不部署 27B；把 `skills/code-video` 作为 `code_video` 镜头的生产方式。`ShotSpec.engine="code_video"`，`scene` 指向 `SPEC.md`；adapter 调 `capture.mjs`，要求 `VERIFY.md` 无 `| fail |`，产物进入 `build/<slug>/animation/`。Agent 使用 Claude Code + 显式配置模型。

**后果**：镜头级动效可确定性重放；最终合成仍由 TimelineSpec/Remotion 负责。Skill 生产化为 `CodeVideoStudio/`，保留 Apache 2.0 NOTICE。

## D-037 video-production-skill 只吸收规范

**背景**：该 MIT 项目的 10 步流程与 CourseControl 高度重合；直接安装会形成第二条编排流水线。

**决策**：不安装其运行时；吸收 job workspace、`manifest.json`、分段旁白/timings、抽帧 QC、归档/备份纪律，写入 `docs/课程生产交付物规范.md`。不采用 Kokoro TTS。

**后果**：交付与 QC 更完整，不增加运行依赖与编排分叉。

## D-038 HyperFrames 仅作为可选 HTML 渲染/lint 后端

**背景**：HyperFrames（Apache 2.0）与 Remotion 同为 headless Chrome + ffmpeg；POC 10 秒/300 帧渲染 27.1 s，`check` 能发现首帧空白与小字号问题。

**决策**：不替换 Remotion 最终合成，也不替换 Code2Video 默认 `capture.mjs`；仅保留为 HTML/GSAP 镜头的可选渲染与 lint 后端，是否接入由后续真实镜头对比决定。

**后果**：可用其 lint/check 提升画面质量；避免维护两套最终合成引擎。GSAP 商业许可需单独核查。

## D-039 VideoZero 作为 Motion Canvas 自动导出的候选（已由 D-054 取代）

**背景**：VideoZero（Apache 2.0）的 agent API 可以连接运行中的 Motion Canvas，执行 seek/screenshot/render；POC 证明默认 image-sequence exporter 可自动写出 3007 张 PNG，再由 ffmpeg 编码为 MP4。直接 FFmpeg exporter 在 Motion Canvas 3.17.2 上挂起。

**决策**：不作为纯 headless 方案；作为“图像序列自动导出 + 外部 ffmpeg”候选。需要 Vite FS allow/junction 适配和浏览器页面保持打开。主 MotionStudio 暂不改动，等内容稳定后再评审。

**后果**：现有 Motion Canvas 资产有自动导出路径；仍不是零人工、零浏览器依赖的方案。

## D-040 技术雷达机制

**背景**：此前按 Stars/知名度检索，漏掉 Code2Video 这类专项项目。

**决策**：新增 `docs/evaluations/技术雷达-视频生产.md`，按课程适用性 30%、成熟度 20%、Agent 适配 20%、集成成本 15%、许可 15% 评分；设置许可证不明、无复现案例、硬件不匹配、重复建设四条硬门槛。每轮 POC 记录真实产物与决策。

**后果**：外部项目先评估后接入；技术选型可追溯。

## D-041 Claude Code 作为受控外部代理，不进入 CourseControl 运行时

**背景**：在同一 8 秒 Code2Video SPEC 上对比本地 Qwen3-Coder、DeepSeek 纯 API、Claude Code 2.1.319（cc-switch → DeepSeek）与 DeepSeek Harness 0.2.2-rc.1。Claude Code 交付质量最高（8/8 must-have、15 KB、画面完整），dsh 接近但慢 52%、贵 34%；纯 API 合规但单薄；本地模型缺文案、文字重叠、构图过小。

**决策**：Claude Code 作为镜头代码/复杂版式的默认外部代理；通过 `claude -p` 在 `build/<slug>/agent/` 或镜头目录内受控执行，权限最小化，产物必须经 `capture.mjs` + `code_video_qc` + Contact Sheet + 人工批准。CourseControl 不把 Claude Code 作为库或流水线阶段依赖。纯 API 保留为远程回退与结构化短输出主力，调用显式 `thinking=disabled`；本地模型只做离线草稿；dsh 只作独立第二意见。

**后果**：交付质量与返工能力提升；默认依赖 cc-switch 代理，代理不可用时可直连 `https://api.deepseek.com/anthropic`（已实测），否则记录 `blocked`。Claude Code 的 `total_cost_usd` 只作参考，实际账单按 DeepSeek 价目计算。

## D-042 课程生产 AI 默认后端全量切换为 Claude Code

**背景**：四后端对比证明 Claude Code 在完整度、版式与返工能力上最好；用户要求全量切换。现有 authoring 为本地优先 + 远程回退，ContentQA 走独立 DeepSeek 客户端，ModelingStudio 走 8080/远程，Code2Video 由外部 Agent 生成镜头。

**决策**：
- 课程文本生产（brief/outline/script/content）、字幕翻译、ContentQA、ModelingStudio 文本规划默认走 Claude Code；Code2Video 镜头继续由 Claude Code Agent 生成。
- 文本阶段使用 `claude -p --tools=`（禁用全部工具）；镜头等 Agent 阶段才开放 `Read/Write/Edit/Glob/Grep`，且只允许在 `build/` 下的暂存目录工作。
- `config/claude-code.yaml` 保存非敏感路由配置；默认 `base_url=http://127.0.0.1:15721`（cc-switch），可切到 `https://api.deepseek.com/anthropic`。凭据只从环境变量注入。
- 任务记录新增 `provider=claude_code`；不可用时显式 `blocked`，只有 `claude_code_fallback: local_first` 才回退。
- ModelingStudio 的 vision 阶段（图像分析/修订）继续用本地/远程视觉模型，不交给纯文本 Claude Code。

**后果**：课程生产默认依赖 Claude Code CLI 与 cc-switch（或直连端点）；本地模型/纯 API 从“默认”降为“显式回退”。需要维护 `claude_code` 适配层与相应测试；Claude Code 的计价字段不可用于账务。

## D-043 Scene-first 合成模式（compose.mode=scene）

**背景**：deck 模式本质是“幻灯片 + 动画插入”，观众始终看到页面框架和项目符号，与 3B1B/Reducible 的镜头级叙事差距明显。

**决策**：新增 `compose.mode=scene`。每页先渲染一条全屏 ScenePage 视频（深色背景、逐句大字、公式/章节标识、无幻灯片框架），作为时间线 base；Manim/Blender 镜头作为 overlay 叠加。`capture_slides` 在 scene 模式下跳过，`collect` 从 `build/<slug>/scenes/manifest.json` 读取每页视频与时长。scene 页面仍由同一 `NarrationSpec` 驱动，字幕/音频/QC 不变。

**后果**：课程不再是 PPT 录屏；仍需后续补连续图解动画、音乐/音效和逐句 forced alignment，才能达到 3B1B 级。

## D-044 公式采用 LaTeX 单一源 + KaTeX/Manim 分工

**背景**：公式错误可能来自源、渲染、字体或最终合成；普通视频文字无法保证数学排版。

**决策**：公式统一保存为 `FormulaSpec.latex`；静态渲染用 KaTeX（HTML/PNG），数学动画用 Manim MathTex，Remotion 统一合成；不生成公式图片作为源。建立 `formula-validate` / `formula-render` / `formula-audit`，把源检查、编译、数学辅助检查、视觉抽帧分开记录。数学正确性与量纲仍由人工/来源确认，不能以编译成功代替。

**后果**：公式可追溯、可复现、可抽帧验收；新增 KaTeX/SymPy/antlr 本地依赖；Manim 仍需系统 LaTeX。

## D-045 科学图形先接入 SymPy + Matplotlib + SciencePlots

**背景**：公式/图表常同时出现；Manim 擅长动画但不应承担所有静态科学图。Plotly/Seaborn 对最终视频收益有限。

**决策**：新增独立 `ScientificFigures` 环境，用 SymPy 做符号/公式辅助，Matplotlib 做静态图，SciencePlots 提供论文样式（默认 `science` + `no-latex`，避免 Windows 强制 LaTeX）。产物为 SVG/PDF/PNG，由 Remotion 合成。Plotly/Seaborn 暂缓，Manim 沿用。

**后果**：新增一个独立 Python 环境与依赖；不增加第二套编排；静态图与公式资产分离，便于复用和抽帧 QC。

## D-046 动画先建立视觉导演层，不继续扩充工具链

**背景**：Manim/Blender/Remotion 已具备，但“讲稿→视觉设计→动画执行”缺少设计层，导致动画只是基础淡入/移动。

**决策**：新增 `AnimationDirection` 契约与 `docs/动画视觉导演规范.md`。每个镜头先写学习意图、视觉隐喻、构图、焦点、镜头、运动、连续性、参考与验收，`direction-validate` 通过后才写渲染代码。90 秒向量竖切片按此执行；3 分钟基础版保留。本轮不引入新动画库。

**后果**：动画设计可评审、可追溯；渲染成功不再等于视觉验收通过。验收以观看最终成片为准，不设抽帧评审关卡（见 D-047）。

## D-047 取消抽帧/关键帧评审关卡

**背景**：R2 曾用“六帧关键帧评审（Gate 1）+ 成片抽帧（Gate 2）”作为动画验收门槛。静态帧无法反映运镜、缓动、节奏与音画同步，评审通过也不保证成片可用；反复抽帧、拼 Contact Sheet、写逐帧意见消耗的时间远大于收益。

**决策**：删除 `docs/评审-向量加法关键帧.md` 与只服务于该关卡的 `ManimSandbox/03-vector-intro/keyframes.py`；不再设 Gate 1/Gate 2 抽帧关卡。验收改为直接观看最终成片，按镜头整体判断；发现具体问题再定位到时间点修正。范围仅限动画/设计层的评审关卡；Code2Video 的 contact sheet、公式与科学图的成片检查属于自动证据，不在此列。

**后果**：动画验收回归“看成片”；FR-27 的证据改为成片切片与测试，不再引用关键帧评审。

## D-048 导演层作为独立设计层，先 handoff 不接 build

**背景**：教学结构在 brief/outline，视觉路由在 `engine_router`，镜头方向在 `animation_direction`，但缺少一层把批准输入收敛为可执行计划并做硬校验的模块。

**决策**：新增 `CourseControl/src/course_control/director/`。教学、视觉、分镜、旁白、连续性五个环节用确定性规则从批准输入生成计划；错误阻断，警告进入评审；输入 hash 不匹配只出 draft。复用现有契约与路由，不新增依赖。暂不接入 `pipeline.py`，先输出 `storyboard.director.yaml` 作为 handoff。

**后果**：计划可校验、可追溯；页面预算与 10 秒插入镜头的差距被 `asset_seconds`/`insert.short` 显式记录；下一步才决定用同一 ShotSpec 契约接 build，还是先补齐 slide 7/8/10 的场景。

## D-049 制片层独立于导演层，交付以证据为准

**背景**：导演层解决“怎么拍”，但缺少订单、资源授权、用量、交付清单与增量重建；把这些塞进导演会让创作决策和制片管理混在一起。

**决策**：新增 `CourseControl/src/course_control/producer/`。订单声明受众、时长、必须覆盖、授权与限额；`producer-run` 只自动执行 validate → director → package → state，不触发渲染、TTS、发布；交付包按文件存在性与 sha256 判定，全部 present 且订单人工批准才是 `delivered`。每个镜头保存内容/旁白/场景/方向四类指纹，`producer-affected` 输出受影响镜头与动作。

**后果**：交付状态可核查，missing 明确；制片层不读密钥；局部重渲染还需 build 支持 storyboard override，当前只到“指出受影响镜头”。

## D-050 版式作为导演职责，先模板后场景

**背景**：动画方向已经可用，但画面主体偏小、留白平均分散、说明文字偏淡；逐页改场景不可复用，也容易风格漂移。

**决策**：新增 `CourseControl/src/course_control/layout/`：`DesignSystem`（画布/安全边距/颜色/字号）、8 个 `LayoutTemplate`（归一化区域）、`LayoutValidator`（安全区/重叠/主视觉面积/容量/字幕保留带）。导演计划为每个镜头写模板与区域，引擎只能在区域内作画；Manim 场景共用 `ManimSandbox/common/design_system.py` 的 token。模板由规则映射选择，不让模型自由生成坐标。

**后果**：版式可校验、可复用；CrossAttention 与 Loss 先按 `process_flow` 重做并出前后对比；动画过程中的碰撞/遮挡仍未自动检测，留待下一轮。

## D-051 全局采用明亮科技编辑配色，语义色只表达对象

**背景**：课程需要知识讲解的可信感；暗黑科技风、荧光色与发光效果会降低可读性，也让不同课程风格漂移。麦肯锡与 Claude 报告的共同点是浅底、克制结构、少量强调色。

**决策**：默认主题为暖白纸面 `#FBFAF7` + 石墨 `#252A31/#2E3338` + 橙色重点 `#E8733B`；语义色固定为输入蓝 `#4A82B8`、处理青 `#42A69A`、输出紫 `#7A6FB0`、误差红 `#C75B55`。禁止深色默认背景、荧光色、发光/粒子、卡片套卡片。颜色写入 `DesignSystem` 与 Manim token，由 `test_color_system.py` 校验对比度与同步。

**后果**：三个新镜头与配色页已按新色重做；4 个旧黑底镜头待统一。语义色到图元级别的自动校验尚未实现。

## D-052 借鉴纪录片运镜：静帧慢推/平移，不引入音乐与生图

**背景**：参考片的核心质感来自静帧慢推、强编辑排版与声音；课程现有静态截图是硬切、无运动。音乐与生图是另外两块短板，不应混入本轮。

**决策**：新增 `MotionPolicy`（`lesson.yaml.motion`）与确定性 `slide_motion`；`collect` 写 `legacy_motion` 到时间线，Remotion `MotionImage` 执行缩放/平移。只作用于 slide 底图，缩放 ≥1.04、平移 ≤1.2%。音乐/音效、AI 生图、章节卡、dissolve 明确不纳入本轮。

**后果**：静态页面获得稳定的轻运镜；可直接用 `slides: static` 关闭。下一步才是音频床/ducking（需授权曲库）与生图模块。

## D-053 长序列模拟用 Three.js/CodeVideo，Blender 只做 hero 镜头

**背景**：Primer 用 Godot 做实时模拟；我们的 Blender POC 在 720p30、91 个 agent 下约 0.8 s/帧，30 秒要 12 分钟。按此外推，15 分钟 1080p30 约 13 小时/遍，1440p60 约 20–40 小时/遍，返工不可接受。CodeVideoStudio 已有 Three.js + `window.seek(t)` 的确定性捕获，且验证过 900/900 帧哈希一致。

**决策**：`SimulationSpec` 固化模拟输入；长序列用 Three.js / CodeVideoStudio 渲染，Blender 负责 hero 镜头、材质、灯光与特写；不引入 Godot。Blender 侧只保留“数据 → 场景”的任务。

**后果**：Three.js 镜头模板已落地（`CodeVideoStudio/shots/primer-rps`）：同一 30 秒 900 帧 **45.7 秒**、双次 capture sha256 一致；Blender 约 12 分钟。`adapters/code_video.py` 可按 `ShotSpec.inputs.simulation_spec` 自动生成数据并完成 capture + QC（`lesson-simulation` 夹具 PASS）。导演层 `visual_kind: simulation` 路由 code_video、带 inputs、校验 spec 存在，夹具计划为 ready。Blender 场景脚本继续作为高质感备选，模拟数据与引擎解耦。

## D-054 Motion Canvas 无头导出用 core Renderer + 帧接收器

**背景**：Motion Canvas 3.17.2 的 core / ffmpeg / vite-plugin / ui 包都没有 bin，没有官方 CLI；`@motion-canvas/ffmpeg` 的 exporter 依赖 Vite `import.meta.hot` WebSocket 与编辑器进程。直接放弃编辑器后，需要验证 core `Renderer` 能否在无 UI 页面中驱动完整场景。

**调查**：
- 官方稳定接口是 core 的 `Renderer`、`Stage`、`PlaybackManager`；`RendererSettings` 接受 `exporter.name`，exporter 从 project plugin 的 `exporters()` 注册。
- 官方 ImageExporter / FFmpegExporterClient 都通过 Vite HMR 发帧；FFmpeg exporter 在 3.17.2 曾出现挂起（D-039），不作为主路径。
- 自建无头页 `MotionStudio/headless.html` + `src/headless.js`：`bootstrap` 构造 project，注册自定义 exporter，把每帧 PNG POST 到 Node 帧接收器；Node 端 ffmpeg 编码。
- `MotionStudio/scripts/render-headless.mjs` 启动 Vite（4173）、帧接收器（4174）、Playwright/Chrome，等待页面完成，ffprobe 验证并写 meta。
- 实测 `attention-flow` 1920×1080/30fps/142 帧；连续 3 次 SHA256 完全一致；第 30 帧注入异常时不产 MP4、meta 为 `failed_as_injected`。

**决策**：Motion Canvas 的生产导出改为无头自动路径；`adapters/motion_canvas.py` 自动调用、最多重试 2 次、ffprobe 校验分辨率/帧率/帧数。失败即 `fail`，不再写 `skipped + incomplete`。编辑器只用于制作/预览；合法旧人工导出可作为缓存复用。端口 4173/4174 专用于无头导出，不占用 5173 编辑器端口。

**后果**：Motion Canvas 从生产执行人工节点变为自动节点。仍依赖本机 Chrome/Playwright 与 Vite，属于浏览器渲染而非纯 Node 渲染；不引入 VideoZero、不引入第二套编辑器 UI 自动化。真实课程需要重跑才能把历史 `incomplete` 更新为新的构建结论。

## D-055 独立代码审核用 ReviewRunner，默认隔离本机 Codex 配置

**背景**：课程生产需要独立第二意见，但 Codex 使用本机 `~/.codex` 配置时会加载多个 MCP 服务器、插件与模型目录；实测一次简单请求 `input_tokens=19238`，且配置告警混入输出。项目硬上限是 64K，不能依赖模型 catalog 的更大上下文。

**决策**：新增独立 `ReviewRunner/`（不进入生产主链，不接 `check.ps1` 门禁，不自动 apply）。默认用 `codex exec --ignore-user-config` 加显式 provider 配置：`base_url/model/api_key_env` 来自 `config/model-routing.yaml`，key 只由子进程从环境变量读取，不进入 argv/日志/manifest。审核输入全部来自 Git 对象，落在临时目录，运行前后校验 SHA256；输出按执行轴与审核轴分别记录，`production_effect: none`。隔离实测基线 14,243 tokens，因此系统预留 18,000、文件内容预算 35,536；用户配置模式保留 24,000/29,536。超出预算直接 `BLOCKED`，不静默缩减范围。

**后果**：本机 MCP 与插件默认不参与审核；宿主 skill frontmatter 告警作为噪声过滤并计数。Windows 沙箱隔离强度未验证，工具只声称“临时目录 + 前后哈希”，不声称绝对沙箱。Phase 1 只做代码审查，Docs/Course 仅保留隐私门与接口；Course 外发必须逐次授权。

## D-056 五条质量防线 P0 落地；5 分钟校准课与 Shorts 分开

**背景**：差距审查确认五条质量防线中 Q1 只有单模型候选审查、Q2 基本没有、Q3 缺全片音视频检查、Q5 只按文件存在性判定；真实课程 `<slug>` 的交付仍为 `blocked`。规范要求先打通一门真实课程闭环，再扩展模块。

**决策**：
1. 新建本地校准课 `<slug>`，从已批准的另一门课第 1、3、5 页逐字取用，只做分页与编号调整；旁白复用同参数缓存，12 段全部命中；审批记录写 `user-instruction` 与 subset 来源，不冒充新的语义审查。该课程属于**短课/校准片**，不是 YouTube Shorts。
2. 在 `CourseControl` 内新增 `narrative.py`、`audio_mix.py`、`media_qc.py`、`quality.py` 与四个 CLI 命令：`narrative-validate`、`audio-mix`、`media-qc`、`quality-report`；不新建 TeachingQA/MediaQA 顶层工程。
3. 长视频必须提供 `authoring/narrative-plan.json`（六段骨架）；Shorts 使用 `video_form: short`、30–90 秒、9:16、独立脚本。方法论文档为 `docs/creative/叙事设计与观众留存规范.md`。
4. BGM 只消费本地授权库：曲目缺失、许可未知、CC BY 缺署名一律 blocked；混音固定 sidechain ducking + `loudnorm I=-16:TP=-1.5`。
5. 质量状态保持五维独立；`BUILD_PASS`、`QUALITY_PASS`、`RELEASE_APPROVED` 三层分离，最后一层必须有人工批准文件。叙事结构通过只把 Q2 记为 WARN，不证明教学有效。

**后果**：5 分钟校准课可以跑通旁白、字幕、两种动画、BGM、全片 QC 与质量报告；ASR/强制对齐仍未接入，因此“字幕与语音一致”保持 INCOMPLETE。Shorts 不通过裁切长视频生成，后续单独建课。

## D-057 校准课改为动画驱动的 scene 模式；deck 模式不再用于机制解释

**背景**：5 分钟校准课首版使用 `compose.mode: deck`，3 页幻灯片占 94% 时长，只有两段 8–10 秒的 Manim cutaway。实测音轨与 `narration.wav` 零偏移、字幕与 ASR 覆盖 0.992，说明时间轴没有漂移；问题在视觉契约：静态 PPT 无法承担机制解释，动画内容与旁白段落也没有语义对齐。

**决策**：
1. 新增 292 秒连续 Manim 动画 `engines/manim/<slug>/attention_5min.py`，按 12 段旁白实测时间编排 12 个 beat；每个 beat 的动画、停顿与转场相加等于该段旁白时长。
2. 校准课切到 `compose.mode: scene`，`scenes/manifest.json` 的 `base_file` 指向 `animation/attention_5min.mp4`；`collect` 在 scene + base_file 模式下不再把 storyboard 镜头当覆盖层叠加。
3. Manim 适配器增加缓存：目标 MP4 比源场景新时直接复用，避免重建时重复渲染 5 分钟动画。
4. 机制解释类课程默认用 scene/动画作为底；deck 模式只用于以静态图文为主、允许逐页阅读的内容。

**后果**：5 分钟课从“幻灯片 + 两段短片”变为连续动画；字幕/旁白时间轴沿用 ASR 对齐结果。代价是 Manim 渲染时间显著增加，因此加入缓存并要求后续 scene 模式课程先做低分辨率预渲染。

## D-058 运行时版式检查逐 beat 执行，并可作为渲染硬门禁

**背景**：连续动画把 `enforce(self)` 放在 `construct` 末尾，此时所有对象已淡出，检查对象为空；旧检查也只比较文字与文字，且适配器从不设置 `STRICT_LAYOUT=1`。结果 `RNN` 被回环箭头穿过、`V2–V5` 被求和箭头穿过都没有报错。

**决策**：新增 `check_now(scene, label)`，在每个 beat 结束、淡出之前检查；增加文字/无关图形穿过的检测（排除标签自身容器与高亮框包含）；`BuildOptions.strict_layout` 控制 Manim 适配器传 `STRICT_LAYOUT=1`，开启后版式问题直接让渲染失败。校准课已开启。

**后果**：场景作者必须在每个 beat 调用检查；旧的单次 `enforce` 保留但只作为末尾兜底，不能替代逐 beat 检查。scene 模式不再绕过版式门禁。

## D-059 校准课迁移到样片架构：MovingCameraScene + 实测时钟 + 逐动画相机漂移

**背景**：D-057 的 12 beat 连续动画已经对齐旁白，但仍是普通 `Scene` + 硬编码 beat 时长，平均 24 秒一个 beat；成片 QC 记录 69 个 ≥1.5 s 的冻结区间。2 分钟样片 `06-attention-3b1b` 的架构是 `MovingCameraScene`、每镜头 8–12 秒、用相机运动填满旁白空档。

**决策**：
1. `attention_5min.py` 重写为 27 个镜头：每段旁白按固定比例切成 2–3 个镜头，切点写在场景的 `SUBDIVISIONS`；时间轴单一来源是实测旁白 `build/<lesson>/narration/narration.meta.json`（段落起点/时长/页面终点），缺失时才回退到内置的 292.38 s 常量。
2. 每个镜头结束、画面最满时调用 `check_now`；镜头内的剩余旁白时间由相机推拉覆盖，不再出现 `wait` 定格。
3. 覆写 `Scene.play`：凡是不包含相机动画的 play，自动附带 1.4 %/s 的相机缩放漂移，在 13.0–14.2 画幅之间往返。实测低于约 1.2 %/s 时 `freezedetect(n=0.002,d=1.5)` 仍判定为冻结。（**该条已被 D-060 撤回**：用户反馈无动机缩放导致眩晕。）
4. `common/scene_checks.py` 排除相机画框 `ScreenRectangle` 与完全透明的文字（淡出对象不是版式问题），并在重叠信息中附带包围盒，便于定位。
5. 语义图表保持在 y ≥ ≈-1.5：双语字幕按 ASS `n2@890` 烧录，字幕块占住画面底部约 1.9 个单位；原本在字幕带内的读数、柱状图、评分矩阵与结论行整体上移，8b 的装饰性标签直接删除。

**后果**：27 个镜头全部通过严格版式检查，零时长溢出，动画总长 292.398 s；1080p 动画与成片 `media-qc` 的冻结区间都从 69 降到 2，剩余两处都在镜头开场的近空白过渡。代价是每个 play 多一条相机动画，动画缓存整体失效一次；低分辨率预览仍是首选验证手段。

## D-060 撤回补偿性相机漂移；用导演节拍与字幕分层解决静止与遮挡

**背景**：D-059 用“每个 play 附带 1.4 %/s 相机缩放”把冻结指标压到 2 段，但这不是导演设计：观众看到的是无动机的持续缩放与移动，产生眩晕。同一版成片还有两个问题：底部灰色说明行与烧录字幕重复；双语字幕块与图表下半部重叠。

**决策**：
1. 删除 `Scene.play` 的相机漂移覆写与 `zoom_fill`；全片相机固定在 14.22 画幅。需要镜头运动时再按“全景 → 推近 → 拉远”的动机单独设计，不以填满时间为目的。
2. 删除 21 条底部 `caption()`（与旁白/字幕重复）；每个镜头改为“指认式”视觉动作（逐行扫亮、逐层高亮、轮流压暗/恢复、分开再合并），并写入 `engines/manim/<slug>/beats.md` 作为导演节拍表。
3. `Subtitles.bottom_margin` 可配置（默认 190 px，本课 60 px）：ASS 锚点从 `height-190` 改为 `height-bottom_margin`，双语字幕块整体下沉，图形主体回到字幕带之上。
4. 冻结指标只作为技术检查，不再用运镜凑数；接受镜头末尾 ≤1.5 s 的停顿。

**后果**：成片不再有无动机运镜，字幕与图形分层，镜头内等待时间从最长 8.4 s 降到 ≤2 s（多数 ≤1.5 s）。`media-qc` 的冻结区间为 59 段（WARN）：`freezedetect(n=0.002)` 把稀疏线段生长、慢淡入都算作冻结，原来的 2 段是相机漂移把整帧“推”过阈值的结果；不为此重新加入假运动。3B1B 式“同一场景图持续变形”仍需把句子行、focus token、分数矩阵做成跨镜头长寿命对象，并把图表放大到覆盖更多画幅，见 `docs/evaluations/样片-注意力-3B1B差距与路线.md` 第 6 节。

## D-061 后处理复用 three.js 官方 addons；捕获增加 GPU/JPEG 显式开关

**背景**：P1 要给衰老模拟镜头加景深、泛光、调色与颗粒。第一版自写了 `postfx.js`（自研五段式合成链）。自研 shader 没有经过社区验证，且同样的效果在 three.js r160 官方 addons 里已有成熟实现（`EffectComposer`、`BokehPass`、`UnrealBloomPass`、`FilmPass`、`VignetteShader`、`ColorCorrectionShader`、`OutputPass`、`FXAAShader`）。按 D-062 的准入规则，删除自研模块，改为 vendored 官方 addons。

**决策**：
1. 后处理链全部使用 three.js r160 官方 addons（版本与已 vendored 的 `three.module.js` 一致），文件放在 `CodeVideoStudio/shots/primer-aging/vendor/three/addons/`，`index.html` 用 import map 把 `three` 指回本地核心。链序：`RenderPass → BokehPass → UnrealBloomPass → ColorCorrection → FilmPass → Vignette → OutputPass → FXAA`。
2. 保留唯一一处自定义逻辑：`FilmPass` 自带累加时钟，渲染前把 `time` 覆盖为 `t`，保证整片仍是 `t` 的纯函数。
3. `capture.mjs` 增加 `--gpu`（宿主 GPU 光栅，默认仍 SwiftShader）与既有 `--jpeg`；适配器读镜头目录下的 `capture.json` 决定是否传这两个开关，未知键直接失败。每个开启的镜头必须在 `VERIFY.md` 重新验证确定性。
4. 不改变课程内容与 HUD 布局；后处理只作用于世界片。

**实测（1080p，1920×1080）**：

| 路径 | 捕获耗时 | 全片（4,362 帧） |
| --- | --- | --- |
| SwiftShader + PNG（原路径） | 777 ms/帧 | ≈56 min，超适配器 1800 s 上限 |
| 宿主 GPU（A750 / ANGLE D3D11）+ PNG | 352 ms/帧 | ≈26 min |
| 宿主 GPU + JPEG 中间帧 | 36 ms/帧 | ≈3 min |

分项成本（SwiftShader，仅渲染）：基准 68 ms；Bokeh 约 252 ms、Bloom 119 ms、Vignette 54 ms、FXAA 45 ms、调色 8 ms、颗粒 <1 ms。

JPEG 中间帧代价：同一帧与 PNG 路径成片对比 PSNR 40.34 dB vs 40.56 dB（差 0.2 dB）。JPEG 输入是全范围 `yuvj420p`，必须在 ffmpeg 里用 `scale=in_range=pc:out_range=tv` 转有限范围并标 `-color_range tv`；否则镜头 QC 会因 `pix_fmt yuvj420p` 直接失败（首轮重建即因此中断）。确定性：GPU 路径两次 30 帧捕获 sha256 一致（`b99e2782…`）。

**后果**：后处理可在 3 分钟内整体重渲，景深不再受性能预算挤压；代价是捕获结果依赖宿主 GPU 驱动，`capture.json` 与 `VERIFY.md` 必须成对维护。未启用该开关的镜头行为不变。

## D-062 第三方依赖准入：复用优先、负面效果否决、更新要校核

**背景**：本轮出现两次“要不要自己写”的判断：一是后处理 shader，二是为性能改渲染路径。自写实现缺少验证、维护成本和回归风险都由本项目承担；但盲目引入同样会带来许可、体积、确定性和维护停滞问题。

**决策**：
1. 能由成熟实现完成的，不自己写；自写仅限：无对应实现、许可不兼容、或与本项目数据契约冲突且有实测证据。
2. 引入前按 `docs/第三方依赖准入规范.md` 的检查表逐项核：上游身份、SPDX 许可、口碑（star/fork/open issues）、近 6 个月活跃度、与既有版本的契约一致性、负面效果实测。
3. **负面效果一票否决**：引入后若造成性能回退、产物不可确定性复现、许可污染或离线不可用，直接 pass 掉或降级为显式开关。
4. 依赖登记表记录锁定版本、来源、校核日期与判定；每次迭代开始重新取数（`gh api` / `npm view`），落后 ≥2 个 minor 版本必须开升级任务或写明不升级理由。
5. 版本一致优先于“用最新”：three 核心与 addons 必须同版本；当前锁定 r160，落后上游 0.187.0，升级作为独立任务并需重跑 `VERIFY.md`。

**后果**：不再出现未登记的即兴依赖；依赖带来的收益与代价都有实测数字。代价是每个新依赖多一道评估工序，且升级需要回归验证。

## D-063 品牌层独立于内容生产，复用既有色板，片头片尾在成片之后拼接

**背景**：需要一套可复用的频道片头片尾（课程 3.5 s 片头 / 12 s 片尾、新闻 6 s 片尾、竖屏 1 s 签名）。外部方案提出独立色值（`#F7F7F8` / `#18191C` / `#F25F22`）与 Space Grotesk / Inter / JetBrains Mono 字体组合。

**决策**：
1. 视觉主品牌 `WAYNE`，副标题 `ENGINEERING & COMPUTATION`；频道名继续用 `Wayne-CFD`。
2. 品牌色角色映射到 `shared/design-tokens/tokens.json`（paper / ink / orange / border），**不引入第二套 hex**；字体只用已打包的 Noto Sans SC（新增 Latin 600/700 子集），不新增字体依赖。
3. 品牌资产放在 `RemotionStudio/src/brand/`，配置放 `shared/design-tokens/brand.json`，Remotion 与 `CourseControl` 读同一份文件。
4. 品牌阶段在 compose / burn（可选）之后运行，产出 `final/course-video-delivery.mp4`；不改 `shots.json`、`timeline.spec.json`、旁白或字幕；`verify` 以 V-36 重新计算 `body + brand`。
5. 新闻不开片头（第一句口播即开场）；竖屏只用 `short_signature`；时长越界、分辨率不匹配直接报错。
6. 拼接先 `-c copy`，校验失败回退重编码，模式写进 `final/brand.json`。

**后果**：片头片尾与课件共享同一色板与字体，不会在剪辑点出现色差；代价是品牌不能使用第三方字体个性，并且组件固定 1920×1080 / 1080×1920，4K 需要后续参数化。

## D-064 教材知识库用页级事实 + SQLite FTS5，claim 验证保持 pending

**背景**：需要把上千页教材变成可按章节调用、按知识点生产的本地知识库，且每节课有可追溯的原文依据。

**决策**：
1. 新建独立工程 `KnowledgeStudio`，按“原件 → 页 → 单元 → 索引 → 检索 → 证据”分层；不把教材管理塞进 Producer / Director。
2. 第一版不引入向量库/RAG 框架：目录、章节、页码是明确结构，SQLite（标准库）+ FTS5 + Markdown + JSON 足够，且可复现；语义检索后续只作为补充。
3. 检索是确定性的词法匹配，按 `max_pages` 截断，只读需要的页；返回 0 页视为失败，不是成功。
4. 每条引用指向 PDF 页并记录页哈希；claim 只能引用本次检索读过的页，`verification` 固定 `pending`，工具不自动标 `verified`。
5. 新增依赖 `pypdf==6.9.2`（BSD-3-Clause）。7.0.0 于 2026-11-06 发布，过于新，暂不升级；扫描件走 `import-text`，OCR 不在本模块。
6. 导出只写 lesson 的 `authoring/sources/KS-*.md` 与 `sources.ks-*.yaml` 片段，不修改 `sources.yaml`；`knowledge/` 全部本地，`local_only` 默认 true。

**后果**：课程生产在进入 LLM 之前就限定了阅读范围与引用来源；代价是中文检索依赖按字拆分的 FTS 短语，同义词与跨语言召回仍需人工扩词或后续语义补充。

## D-065 多视觉语法生产系统：质量统一、语法分档、镜头为生产基元

**背景**：目标参考视频（亚里《AI 配音怎么选？》，12:28）采用 3–6 秒硬切、每拍换构图、无长寿命对象的语法。现有 `beats.py` + `animation_score.py` 把 5–16 秒长镜头、长寿命对象 ≥50%、8–12 秒理想节奏写成了通用质量定义，导致该风格结构性只能拿约 55/100，低于 85 分发布线。问题不在模型、语言、音色或渲染器，而在契约把艺术语法与质量标准焊在一起。

**决策**：
1. 确立 **One Production System, Multiple Visual Grammars**：统一生产基础设施，允许多种视觉语法；风格不是质量。
2. 四层解耦：内容表达目标（purpose） / 视觉语法（逐镜头 grammar + techniques） / 渲染能力（renderer registry） / 质量验收（Hard + Grammar + Metrics + Human）。
3. 三份契约：Production Contract（Course → Lesson → Sequence → Shot）、Style Profile（只描述视觉语言）、Quality Profile（统一质量要求，按语法选择检测方式）。
4. Shot 成为生产、渲染、验收、重渲的第一等公民；Page 只在 deck/scene 模式保留，不再是视频生产的唯一时间基元。
5. 质量门禁分层：Hard 不可豁免；Grammar 可豁免但须书面理由与批准人；Metrics 只报告；人工审美验收是发布决定。**废止统一 85 分发布线**。
6. 长镜头语法（`long_take`）保持现有阈值与 94.7 分基线，仅从“唯一标准”降为“一个 profile”。
7. 兼容优先：`beats.yaml` 不写 grammar 时按 long_take 解释；deck/scene/recording 行为不变；新增能力全部可选；失败显式 blocked，不静默换引擎。
8. 本轮只做审计、架构设计与四支真实样片验证，**不修改生产代码**；施工按 P1–P4 分阶段，每阶段以真实渲染收尾。

**后果**：评分器不再把某一种艺术偏好伪装成通用质量标准；代价是必须维护多个 grammar profile，且人工签核不可省略。冻结检测等历史指标降为 metric，需重标定后才能再作门禁。

## D-066 多视觉语法生产系统 P1–P4 落地

**背景**：D-065 只定义了目标架构。目标参考片（短切、每拍换构图、无长寿命对象）需要把“镜头”变成第一等生产单位，并把质量拆成硬约束、语法约束、指标与人工签核。

**决策**：
1. 新增 `production.py`：Lesson → Sequence → Shot，镜头 `duration_s` 是唯一时间权威；新增 `compose.mode=shots`，`deck/scene/recording` 保持不变。
2. 新增 `shared/grammars/visual-grammars.yaml` 与 `grammar.py`：7 个语法；`beats.py` 按镜头 grammar 校验，未写 grammar 时仍按 `long_take`，旧节拍表行为不变。
3. 新增 `quality_gates.py` 与 `quality-gate`：Hard 不可豁免，Grammar 可书面豁免，Metrics 只报告，Human 必须签核；`animation-score` 降为指标工具（`release_gate=metric_only`），统一 85 分线废止。
4. 镜头转场进入契约与时间线（`hard_cut/fade/dissolve/match_cut/wipe`），只改视觉、不改时间基。
5. 逐词字幕：`Subtitles.mode=word` 消费 `asr-align` 的 `words`，V-16 按 word 模式检查；burn-in 不支持 word，显式报错。
6. 长片捕获：`capture.mjs --chunk-seconds` 分块渲染后无损拼接；adapter 对 >120 s 镜头自动启用。
7. 参考驱动：`reference.py` + `references/*.json` + `golden/golden.json` + `reference-compare`；composition/hierarchy/typography 固定 human_review。
8. 兼容优先：旧模式、旧节拍表、旧字幕路径、旧评分输出键全部保留；未知 grammar/renderer/capability 一律 blocked。

**后果**：质量判定不再是单一分数；代价是每门课需要声明 grammar（可缺省）、每个 grammar 需要维护 profile，且发布必须人工签核。shots 模式与逐词字幕尚未完成端到端渲染验证，状态记为 PARTIAL。

## D-067 品牌画面全英文、片尾只做 CTA、正片为原子资产并核验音频对齐

**背景**：审片指出片头出现分类编号与中文副题、片尾把课程元数据与下一课全部堆上屏、片头淡出后再接正片；同时怀疑正片音频在片头里抢跑。

**核查**：对成品音频执行 `silencedetect`：0–3.085 s 静音，第一句人声出现在片头结束后的 85 ms（原片开头的自然停顿），正片音画整体后移，未发现抢跑。片头尾部空白与片尾信息堆砌成立。

**决策**：
1. 品牌画面只允许英文；`Branding` 删除 `series` / `next_title` / `episode` / `BrandSegment.subtitle`，写入即校验失败；文案固定 `Thanks for watching.` / `Subscribe for more deep dives.`。
2. 课程片头 3.0 s：顶部 lockup + 居中英文单集标题；末帧保持标题卡，正片硬切。不做淡出、不做纸面遮罩、不出现分类编号或中文字幕。
3. 课程/新闻片尾只保留 lockup + 致谢 + CTA；新闻保留英文栏目与真实日期。删除 `NEXT`、课程标题、中文口号与重复订阅标签。
4. 正片是原子资产：不裁剪、不交叉淡化、不提前播放；品牌只做 `片头 → 正片 → 片尾` 线性 concat。
5. 拼接后程序核验音频对齐：片头静音轨音频时长与视频差 ≤ 1 帧；正片首段非静音 `body_first` 与成片 `actual` 的差 ≤ 0.2 s；结果写入 `brand.json.audio_alignment`，V-36 遇 `fail` 直接失败。
6. 移除 CJK 700 注入与字体文件：品牌帧不再需要中文粗体，避免合成粗体与多余字体包。

**后果**：品牌帧信息密度显著降低，但片头/片尾各自只承担一个任务；中文课程标题不再进入品牌画面，依赖必填的 `title_en`。D-063 中 3.5 s 时长、分类标签与元数据相关描述由本条取代。

## D-068 品牌拼接必须经 MPEG-TS 重封装，并用帧间距门禁

**背景**：审片发现成片前 20 秒画面快闪、音画字幕对不上。定位：直接对 MP4 段做 `concat -c copy`，两段 timescale 不同，concat 没有重缩放映时间戳——正片所有帧被压到 2.921 s 起、每帧只递增 11 微秒。文件时长、DTS 单调与音频都正常，所以先前的时长/音轨检查全部通过。

**决策**：
1. 不再直接 copy 拼接 MP4：每段先 remux 为 MPEG-TS（`-c copy -bsf:v h264_mp4toannexb`），按**视频流时长**写 concat 的 `duration`，再 remux 为 MP4；编码帧与音频样本仍复制，不重编码。
2. 新增 `video_timing` 门禁：读取全部视频 PTS 排序，`clustered_intervals`（间距 < 半帧）> 2，或唯一帧数与 `时长 × fps` 相差 > 2%，判 `fail` 并回退重编码；V-36 同样拒绝。
3. 结论：时长、DTS 单调、音频对齐不足以证明画面正确；必须单独校验显示时间戳的帧间距。
4. 抽样逐字节核验：正片第 30 帧与成片第 120 帧 `framemd5` 相同；正片音频包 `data_hash` 序列在成片中逐一对应。

**后果**：交付时长 307.367 s、9221 帧，帧间距正常（clustered 1，为片段边界被显式 duration 截短的 12 ms，在阈值内）。代价是每段多一次 TS 重封装（copy，秒级）和临时文件。

## D-069 片尾主轴按像素对齐，标签不得依附局部文本

**背景**：片尾里 `ENGINEERING & COMPUTATION` 与细线只对齐了 `WAYNE` 文本，整组视觉中心右移约 40 px；而致谢句在全屏中心，上下不在一条轴上。

**决策**：
1. 新增 `CenteredLockup`：`[W 图标] + [WAYNE]` 作为整体行居中，图标按字标中心对齐；tagline 居中于整组宽度，不依附 WAYNE。
2. 细线、致谢、CTA 各自独立居中，全部由 `flex-direction: column; align-items: center` 约束，不使用局部 `text-align` 猜测。
3. 抵消字距在末字后留下的空隙（tagline `marginRight: -0.22em`），否则墨迹中心偏左 2–3 px。
4. 新增 `scripts/brand-centers.py`：对渲染静帧逐行扫描非背景像素，输出每个内容带的墨迹 `center_x`，偏差 > 1 px 即 exit 1。

**后果**：片尾 5 个内容带中心为 959.5/959.5/959.5/959.0/959.0，全部在 1 px 内。片尾是同一套组件，新闻片尾与竖屏签名同步获得居中约束。

## D-070 垂直领域接入：品牌帧移除内容分类标签，领域方案只写内容

**背景**：接入经济学内容线时发现 `shared/design-tokens/brand.json` 的 `content_kinds` 各带一个人读标签（ENGINEERING COURSES / ENGINEERING EXPLAINED / INDUSTRY BRIEFING）。这套标签把频道钉在工程语义上：经济学找不到合适标签，每接一个新领域都要改一次品牌契约。

**决策**：
1. **品牌帧不承载内容分类标签。** 片头片尾只有 lockup、单集英文标题、致谢与 CTA；内容归属由标题与封面承担。新闻的动态栏目与真实日期是内容字段，保留。
2. 删除 `brand.json` 的 `content_kinds.*.label`，`content_kinds` 只保留 intro/outro 路由；`branding.py` 校验、Remotion 品牌组件与快照测试同步修改，label 出现即报错。
3. 新领域**不新增 `content_kind`**，不 fork 品牌；领域方案只写内容、来源、选题、资产与验收（`<内容根>/projects/`），不改引擎、语法、门禁与品牌。
4. 实施顺序：先完成标签移除并跑通品牌回归，再开经济学样片；在此之前经济学生产不启用 `branding`。

**实施状态**：决定已记录，**代码未改**。改动点见本机 `<内容根>/projects/economics/经济学系列-第一季生产方案.md` §1（不入库）。

**后果**：品牌语义不再随内容线扩张；D-067 关于分类标签的约束继续有效并扩展到数据层。

## D-071 质量以交付为准，运动语法阈值降为诊断指标

**背景**：现有 `beats.yaml` 与 `quality-gate` 把镜头时长、动作间隔、长寿命对象比例、冻结段数当成放行条件，实际效果是"必须做满几秒动画""每 4 秒必须有一个动作"。这类约束与解释质量无关，还会把讲得清楚的长镜头拆碎。

**决策**：
1. 发布条件只有三条：**把问题讲明白、把画面做好、把交付做硬**。其余指标都是它们的代理，不是替代。
2. 语法阈值（单镜时长、动作密度、长寿命比例、冻结段数）**只报告，不作放行**；`quality-gate` 的 grammar 层可逐条 `--waive` 并写明理由。
3. `beats-validate` 的硬失败只保留结构缺陷（旁白覆盖漏洞、镜头重叠、越界、配色对比度）；时长与动作密度类改为 warning。
4. 新增门禁必须是**可证明的缺陷**（解码失败、帧数不符、音画漂移、字幕缺失、文件哈希不符），不是审美偏好；不新增"秒数/帧数"型硬约束。
5. 人工看片与签字不可替代：自动化只能证明产物符合契约，不能证明讲得对、看得下去。

**实施状态**：**2026-11-10 已实施**。`beats.py` 拆为 errors/warnings，`beats-validate` 只对 errors exit 1；`quality_gates` 的 grammar 失败不再阻断，warnings 单独报告；`animation-score` 去掉无相机/冻结豁免的免费分。详见 `docs/stabilization/ANIMATION_QUALITY_MODEL.md`。

**后果**：`animation-score` 与语法归档退为诊断工具；发布结论回到"三条真实约束 + 人工签核"。


---

## D-072 Production Stabilization：两种生产单元、质量状态机与标准交付包

**背景**：审计（`docs/audit/`）发现同一门课有多套镜头/时间表示，质量结论有四种语义，交付包没有哈希与缺项失败。继续加功能会让"通过"更不可信。

**决策**：

1. **两种生产单元**：`deck`/`scene` 以 Page 为权威（`storyboard.yaml`）；`shots` 以 Shot 为权威（`authoring/production.yaml`）。导演计划、节拍表、`shots.json`、`TimelineSpec` 是视图，不是第二套权威。
2. **导演计划显式接入**：`build --storyboard-source director` 读取 `storyboard.director.yaml`；默认仍读 storyboard/production。`plan-audit` 只读报告计数差异。
3. **质量状态分离**：`BUILD_PASS`、`VERIFY_PASS`、`VERIFY_WARN`、`VERIFY_INCOMPLETE`、`VERIFY_FAIL`、`QUALITY_VERIFIED`、`REVIEW_APPROVED`、`RELEASE_APPROVED`。`WARN` 展示但不阻断；`SKIP`/`INCOMPLETE` 不得当作 `pass`；发布需要 review + release 两次带哈希的签核。
4. **标准交付包**：`course-control package` 复制已生成资产到 `build/<slug>/package/`，每个文件记录 SHA-256；缺必需项失败；`package-verify` 可独立复核。`build-report` 增加 `run_id` 与 artifact `sha256`。
5. **字幕**：显式 `subtitles.bilingual`；V-31 覆盖 burn-in 与 Remotion；中文行宽按显示宽度（CJK=1、拉丁=0.5）；`subtitles-rewrap` 只改行宽与过短 cue 合并，不改语义。
6. **渲染器 QC**：`verify_media` 统一 Manim/Motion/Blender 的分辨率/帧率/时长检查；CodeVideo 保持原有完整 QC。

**后果**：05 的评分从 100 降到 84.7；nvda/06 的 `INCOMPLETE` 阻止发布；01 的字幕草稿被重排并接受；05/06 生成可复核交付包。代价是发布前多两次人工签核，且旧课程需要重新构建才能获得 `run_id`。

**实施记录**：`docs/stabilization/MIGRATION_PLAN.md`。

**后续**：D-085 将最终交付包移到 `deliver/<slug>/`；`build/<slug>/` 只作临时区。D-072 第 4 条中 `build/<slug>/package/` 的路径表述由 D-085 取代。

## D-073 配置解析一次、快照不可变、指纹进入 resume

**背景**：课程时长、字幕语言、合成模式、模型路由分散在 `lesson.yaml` 与五个 `config/*.yaml`；模块各自读取，导致同一门课出现四个时长值，且无法判断哪次构建用了哪套配置。

**决策**：
1. 每次 build 调用一次 `resolve_config`，把生效值、来源文件、来源 SHA-256、冲突与警告写入 `build/<slug>/logs/config-resolution.json`。
2. 快照不覆盖、不合并后续修改；配置变化产生新指纹。
3. `build-report.config_fingerprint` 记录本次指纹；resume 只复用指纹相同的检查点。
4. 冲突分级：字幕语言声明不符、课程/新闻带 BGM、DeepSeek 非 flash、实测时长越界为 blocking；目标时长偏差与时间线偏差为 warning。
5. 环境变量只记录"是否存在"，不记录值。

**后果**：05 的 target 293 / measured 292.38 / timeline 292.37 / beats 286.08 有唯一解释；新增配置项必须同时更新 `CONFIGURATION_STANDARD.md` 与测试。

**实施状态**：**2026-11-10 已实施**。`config_resolve.py`、`config-resolve` 命令、`test_config_resolve.py`。

## D-074 Build 阶段检查点与顶层 resume

**背景**：构建在第一个失败阶段返回，重跑从零开始；"阶段完成"没有输入/输出哈希，无法安全跳过。

**决策**：
1. 每个可复用阶段写 `runtime/checkpoints/<stage>.json`，记录配置指纹、输入哈希、输出哈希与 run_id。
2. 复用条件：状态 pass、指纹相同、输入哈希相同、输出存在且哈希相同。任一不满足即重跑。
3. `--resume` 复用全部有效检查点；`--resume-from <stage>` 复用之前阶段，强制重跑该阶段及其后。
4. 每次运行写 `runtime/last-run.json`，记录 reused / replayed / invalid 原因；`build-report` 写 `resumed` 与 `reused_stages`。
5. `validate` 与 `verify` 每次运行，不缓存。

**后果**：中断后可只重跑受影响阶段；输出被删或被改不会被当作有效。已知限制：尚未在 01 的 20 分钟构建上做真实杀进程注入。

**实施状态**：**2026-11-10 已实施**。`checkpoint.py`、`pipeline.py`、`test_checkpoint.py`。

## D-075 Blender 任务统一入口，两代 Schema 并存但不可混淆

**背景**：v1 课程任务与 v2 场景 IR 使用不同校验器；调用方按目录猜测格式，未知字段可能被静默忽略。

**决策**：
1. `blender_task.load_blender_task` 是唯一入口，按 `schema_version` 分派。
2. v1 使用严格模型，未知字段拒绝；输出必须在 `build/<lesson>/blender/`，blend 必须在工作区内。
3. v2 继续使用 `validate_scene_task`，保留 IR 校验与输出路径约束。
4. 未知版本直接失败并列出支持版本；不提供"猜格式"回退。
5. v2 不进入课程默认链路，除非课程显式引用。

**后果**：`BlenderStudio/tasks/<lesson>/<task>.json` 等 v1 任务在渲染前完成输入验证。

**实施状态**：**2026-11-10 已实施**。`blender_task.py`、`blender-task-validate`、`test_blender_task.py`。

## D-076 V1 时间线的 legacy 字段必须登记，未登记即失败

**背景**：Remotion 仍读取 `timeline.spec.json` 中的 `legacy_*` 字段；没有清单，新增字段会形成第二套契约。

**决策**：
1. `legacy_registry.py` 为每个字段登记消费者、替代字段、退出目标与原因。
2. V-43 扫描 `timeline.spec.json`，发现未登记 `legacy_*` 即失败。
3. 退出顺序：先迁移消费者，再删除字段；迁移完成前字段保留，不并行维护第二套业务逻辑。

**后果**：桥接层可枚举、可审计。当前 9 个字段全部登记。

**实施状态**：**2026-11-10 已实施**。`legacy_registry.py`、`verify.py` V-43、`test_legacy_registry.py`。

## D-077 缺失证据必须分类，未分类即失败

**背景**：文档引用 88–90 个已不存在的 `build/` 路径；无法区分"该恢复"与"历史记录"。

**决策**：
1. `docs/audit/evidence-decisions.yaml` 按最长前缀给每个缺失路径一个处置：retained / regenerable / retired_poc / historical / stale_ref / external。
2. `scripts/check_evidence.py` 输出分类报告；未分类缺失路径使检查失败。
3. 不批量删除文档引用，不补空文件；先分类，再按处置修复。
4. 规则变化必须有理由与所有者。

**后果**：2026-11-10 引用 182、缺失 90、全部已分类、未分类 0。

**实施状态**：**2026-11-10 已实施**。

## D-078 八类镜头能力是生产边界

**背景**：视觉生产逐镜头手写，没有能力清单；新增模板靠直觉，无法判断哪些能力经过验证。

**决策**：
1. `shared/grammars/shot-taxonomy.yaml` 固定 8 类：concept、mechanism、comparison、data、structure、transformation、narrative、summary。
2. 每类必须有输入契约、视觉目标、适用/禁用场景、动画规则、质量检查、真实样片。
3. 样片只有同时具备 `SPEC.md`、`VERIFY.md` 且无 `| fail |` 才算验证。
4. Agent 可以组合类型，不得发明未登记能力；新增类型先补契约与样片。
5. 镜头模板服务知识解释，不以模板数量为目标。

**后果**：`shot-taxonomy` 命令同时检查契约完整性与样片覆盖；当前 8 类全部有已验证样片。

**实施状态**：**2026-11-10 已实施**。Agent 生成对照实验仍未做。

## D-079 WARN 分类与统一裁决队列

**背景**：WARN 把"可接受提示"和"必须人工判断"混在一起；ContentQA、cross-review、teaching QA 各自产出，没有裁决记录。

**决策**：
1. `quality-report` 为每个 WARN 标注 `warning_class`：`human_review` 或 `blocking`。
2. `blocking` 使 `quality-gate.verification_status=incomplete`、`releasable=false`；`human_review` 只置 `NEEDS_HUMAN_REVIEW=true`。
3. `review/decisions.json` 是唯一裁决队列，取值 accepted / rejected / fixed / deferred。
4. 未裁决、unknown 值、accepted、deferred 都使 Q1 保持 WARN；全部 rejected/fixed 才 PASS。
5. 不新增第六个审查器。

**后果**：审查意见有可追溯的人工裁决；自动化仍不批准发布。

**实施状态**：**2026-11-10 已实施**。`review_decisions.py`、`review-status`、`review-decide`、`test_review_decisions.py`。

## D-080 外部资产进入交付包，three.js 只保留一份

**背景**：BGM 与声线参考在工作区外；换机后无法复核。three.js 在 5 个镜头目录各有一份 5 万行副本。

**决策**：
1. 资产用 `asset_id + sha256 + origin + license_status` 描述；绝对路径只作本机映射。
2. `package` 把外部资产复制到 `assets/external/`，写入 `manifest.external_assets[]`；缺失即失败。
3. `CodeVideoStudio/vendor/three/three.module.js` 是唯一 checked-in 副本。
4. 镜头目录的副本由 `vendor-sync` 或 `render:code_video` 生成，`.gitignore` 排除。
5. `vendor-check` 校验副本哈希；升级只改 vendor 一处。

**后果**：交付包自包含；three.js 从 5 份降为 1 份。

**实施状态**：**2026-11-10 已实施**。`assets.py`、`vendor.py`、`test_assets.py`、`test_vendor.py`。

## D-081 探针与生产入口分离

**背景**：Remotion Root 同时注册生产合成与 POC 探针，生产构建可能误用未验证 composition。

**决策**：
1. `src/index.ts` / `src/Root.tsx` 只注册生产 composition：CourseVideo、CourseTimeline、ScenePage 与四种品牌片段。
2. 探针移至 `src/probes/`，使用 `src/probes/index.ts` 独立入口。
3. `ChapterCard`、`BrandPreview` 属于探针，不进入生产入口。
4. 基准脚本引用探针入口时必须写明。

**后果**：生产入口暴露的 composition 从 14 个降到 7 个；`tsc --noEmit` 通过。

**实施状态**：**2026-11-10 已实施**。

## D-082 C-16 片头延期，不阻塞 V1

**背景**：20 秒工作室原型已完成颜色/层次修正并重渲，但 Gate 3 仍未通过：角色比例偏小，品牌 W 与角色动作未形成同一叙事；视觉概念与 3D 角色设计尚不成熟。

**决策**：
1. C-16 标记为 `DEFERRED`，本轮不再修改片头。
2. 保留 `BrandIntro/` 设计记录、`CodeVideoStudio/shots/brand-intro` 源码、角色资产与 Gate 3 前后帧；不删除有效资产。
3. 片头不进入生产默认链路，不以 Gate 3 阻塞 V1 课程生产。
4. 后续单独重新设计片头，不在当前方案上继续打补丁。

**后果**：V1 以课程生产、内容、质量与交付为主；品牌片头作为独立项目重启。

**实施状态**：**2026-11-10 已记录**。

## D-083 知识视频质量基准：以成片质量为准，不以时长或动画类型作为契约

**背景**：内容线扩展到经济学与 AI 产业后，需要一套跨领域的质量参照。此前的视觉与动画规范分散在总纲、视觉指南、工业化工作流与 D-071 中，缺少“什么算好”的统一基准，容易把参考频道的风格当成目标，也容易把镜头时长、动作密度重新写成门禁。

**决策**：
1. 建立 `docs/知识视频质量基准.md`：参考频道只校准知识质量、教学逻辑与视觉表达；对标不等于复刻，不按“像不像”评分。
2. 质量分 L1（必须达到）、L2（每集挑 1–2 个段落努力）、L3（长期探索）；发布只认 L1 与“把问题讲明白、把画面做好、把交付做硬”。
3. 视觉语法按知识对象选，不按频道选；品牌视觉与场景视觉分两层，权威仍是 `shared/design-tokens/themes.json`。
4. 验收只加内容、视觉、交付三层，映射到现有 `quality-gate`、`media-qc`、V-31/V-44、`package-verify` 与人工签核；不新增 `FR-*` / `NFR-*`、模块、语法、评分器或门禁。
5. 每集写一份 `acceptance-standard.md`，首个实例为本机 AI 经济系列 E01（`runtime/course-content/`，不入库）。
6. **镜头时长、动画类型、语法选择不得写成契约或验收条件**；它们只是制作手段，D-071 继续有效。

**后果**：知识系列有了统一质量口径；领域方案只写内容与证据，不再各自发明质量标准；成片验收回到画面、证据与人工签核。

**实施状态**：**2026-11-11 已记录**。基准文档已写入 `docs/`；E01 标准为 `design`，证据未采集，未进入生产。

## D-084 所有视频英文制作，字幕英上中下

**背景**：各垂直领域方案把语言写成待定，脚本、配音、字幕链路容易反复；已有课程也存在中文旁白或中文字幕的历史配置。

**决策**：
1. 所有新生产视频的画面文字与旁白用英文；英文稿直接写，不从中文逐句翻译。
2. 中文只做字幕与文章版本；默认不做中文配音。需要中文配音的单集必须显式批准，不进入默认链路。
3. 字幕固定英文在上、中文在下；术语按全季术语表统一；行宽、CPS、cue 数按 V-31 / V-44 检查。
4. 规则适用于长视频与 Shorts；不新增运行时字段或门禁，验收时人工核对。
5. 已有课程若用于正式发布，先核对语言与字幕；不符合的重做或补字幕，不静默保留。

**后果**：脚本、TTS、字幕与审片统一按英文主产品执行；中文版本基于同一知识结构重写，不做逐句直译。

**实施状态**：**2026-11-11 已记录**。质量基准、知识系列总纲、叙事规范、视觉指南、三个垂直领域方案与本机课程方案已同步；未新增代码检查。

## D-085 构建临时区与最终交付区分开

**背景**：最终交付分散在 `build/<slug>/final/`、`build/<slug>/package/`、`build/<slug>/delivery/`，引擎缓存又在 `RemotionStudio/public/staging/`、`ManimSandbox/media/`、`MotionStudio/output/`、`CodeVideoStudio/shots/*/out/`。清理与归档容易误删，或把中间产物当成交付。

**决策**：
1. `build/<slug>/` 是唯一临时区：可删除、可重建；不承载最终交付。
2. `deliver/<slug>/` 是唯一最终交付区：`course-control package` 默认输出到这里，含 master、captioned、字幕、报告、证据、review、metadata、manifest 与 checklist。
3. 制片清单从 `build/<slug>/delivery/` 改名到 `build/<slug>/producer/`，避免与最终交付混淆。
4. 引擎缓存归入 `build/_engine-cache/`；Remotion 的 `public/staging` 是渲染器要求的临时镜像，构建结束清理，不作为事实源。
5. `deliver/` 与 `build/` 一样不入库。
6. 当时的 `organize-build.ps1` 负责迁移：`package/` → `deliver/`，`delivery/` → `producer/`，可选 `-EngineCaches`；不删除任何交付。

**后果**：清理 `build/` 不会删除最终交付；交付包可独立校验、归档；旧路径由迁移脚本处理。

**实施状态**：**2026-11-11 已实施**。`package` / `producer` 路径、tests、`.gitignore`、迁移脚本与现有产物已更新。
## D-086 汽车空气动力学：以 14 章 PDF 为结构基准，样板 B01+B02 直接做 20–24 分钟

**背景**：外部课程方案按“20 章、30 集”设想；实际英文第五版 PDF 为 14 章、1312 页，德文第六版同为 14 章。第一阶段已完成结构审计与课程知识地图，确认 Ch4 是核心（216 页、215 图），Ch13/14 是差异化模块，不能平均分配资源。样板研发前需要把三个边界定死，避免 B04/B06 重复、E03/E04 撑不满、以及用短校准片代替完整样板。

**决策**：

1. **版本基准**：以英文第五版 2016、14 章、1312 页为唯一结构基准；德文第六版 14 章用于彩色图源；“20 章”说法废弃。
2. **B04/B06 按物理机制切分**：
   - B04 研究上车体后部流动、C 柱涡、后窗及尾部流动分离、基底压力与尾流形成；
   - B06 研究车轮旋转、轮罩、车底流动、地面效应、底部扩散及其对整车气动的影响；
   - 两集可以共享尾流概念，B06 引用 B04 的结论作前置，但不重新推导；B04 不展开车轮与车底的独立阻力贡献，B06 不重讲上车体尾流形成机制。
3. **E03/E04 合并**（已由 D-088 取代）：合并为 **Motorcycle and Rider Aerodynamics**，按“摩托车整体绕流—骑行者气动—头盔气动”三层展开；头盔不单独成集。Line 1 从 23 集调整为 22 集，30 集预算相应调整为 29 集（A4、B7、C4、D4、E3、F7）。
4. **样板直接做完整课程**：样板为 B01+B02，英文标题 **Why Is a Car a Bluff Body?**，目标 20–24 分钟；不先做 8–10 分钟校准片替代。交付分五段：
   - 完整 Knowledge Pack；
   - 20–24 分钟完整讲稿；
   - 60–90 秒关键场景视觉样片（只作视觉方案验证，不是成片替代）；
   - 完整分镜与生产；
   - 完整成片与验收。
5. **样板知识边界**：只建立后续课程所需的共同认知，不提前讲完 B04 的涡结构、B05 的阻力分解与 F 模块的数值方法。四种流动现象只做“地图”，重点展开死水区与基底压力；A/C 柱涡细节留给 B04；阻力分量账本留给 B05；风洞与 CFD 方法细节留给 F。
6. **三条质量要求**：每个重要物理结论可追溯（页码/图号/公式/补充文献）；每个动画标明科学属性（实验、CFD、理论示意、艺术化）；每个工程结论写明适用条件（车型、风洞、Re、偏航、地面条件）。

**后果**：课程地图与样板方案按此调整；样板研发按五段交付推进，短样片只验证视觉，不作为课程完成。知识体系（地图、证据、公式、案例、视觉资产）是长期资产，视频只是载体。

**实施状态**：**2026-11-11 已记录**。`COURSE_MAP.md` 与 `STRUCTURE_AUDIT.md` 已同步；B01+B02 知识包 v0.2、讲稿 v0.1（2818 词，约 21 分钟）与 75 秒样片方案已建，样片未渲染。

## D-087 主生产路线：Slide-first, Motion-enhanced, Narration-led

**背景**：此前的生产容易把“动画生成成功”当成课程制作的里程碑，一集可能卡在某个三维镜头或复杂动效上；幻灯片、旁白、动画、合成之间也缺少固定的先后关系。系统课程与短篇解释视频还被同一套内容逻辑要求，导致 20 分钟课程为了不像 PPT 而堆动画。

**决策**：

1. 系统课程按“先完整课程、再提升视觉”的顺序生产：内容设计 → 完整幻灯片（视觉骨架）→ 实测旁白 → 必要动效 → 视频化 → 字幕、音频与合成。
2. 两条产品线分开：Explainer（短篇解释视频）与 Course（系统课程）。共享工具、素材、配音、字幕、渲染与质检，不共享内容生产逻辑，也不互相套用成功标准。
3. 画面分四类：信息表达页、过程解释页、沉浸式展示镜头、叙事与案例页。动画比例按知识对象决定，不要求每页都动画。
4. 里程碑按课程完成度排：M0 内容与证据 → M1 完整课程初版 → M2 动效升级 → M3 交付。动画渲染成功不是里程碑；单个镜头失败不阻塞 M1，可先用静态版本替代并登记为待补。
5. 解决“像 PPT”靠连续的视觉语言（元素延续、镜头运动、内容重组、遮罩擦除、节奏停顿），不靠增加转场特效。
6. **本决策是指导性路线，不是契约或门禁**：不新增运行时字段、命令、评分器或检查；偏离路线不需要批准，在集方案里记录理由即可。发布判定仍只看最终质量交付，按知识视频质量基准三层与 ACCEPTANCE 执行。
7. 先以 AI 经济学 E01 做完整试验，不先改架构。

**后果**：课程生产先保证完整、讲得明白，再逐步提高视觉上限；视觉工程失败不再阻塞课程交付。短篇与课程各自按适合的逻辑生产，共用底层能力。

**实施状态**：**2026-11-11 已记录**。路线文档 `docs/生产路线.md` v1.0 已写入并更新索引；质量基准 §9、AI 经济系列混合动效流程与 CLAUDE.md 已加交叉引用；未改代码、契约或门禁。

## D-088 汽车空气动力学：恢复 30 集预算，E03/E04 各自成集

**背景**：D-086 第 3 条把 E03（摩托车与骑行者）与 E04（头盔）合并为一集，Line 1 由 23 集降为 22 集、总预算 30 → 29。所有者复核后认为该合并与最初的生产方向（六模块约 30 集、E 模块 4 集）冲突，决定回归最初计划。

**决策**：

1. **撤销 D-086 第 3 条**：E03 与 E04 各自成集，E 模块恢复 4 集——E01 高性能车、E02 商用车、E03 摩托车/骑行者、E04 头盔。
2. **规模回到 30 集**：A4、B7、C4、D4、E4、F7；Line 1 23 集 + Line 2 的 F 模块 7 集。
3. **集间边界**：E03 用 Ch11.3–11.5（摩托车整体绕流、骑行姿态与迎风面积、骑手—车耦合）；E04 用 Ch12.1–12.4（头盔外形与分离、尾流与升阻力、通风与风噪、测量与模拟）。E04 可回指 E03 的骑手—车耦合，但不重复“摩托车—骑行者—头盔”三层合并叙事。
4. D-086 其余条款继续有效：版本基准、B04/B06 按物理机制切分、样板（B01+B02，20–24 分钟）与五段交付、知识边界、三条质量要求。

**后果**：COURSE_MAP、STRUCTURE_AUDIT 与第一季方案同步为 30 集；E 模块恢复独立头盔集，需在正式排集时确认 E04 的素材量。

**实施状态**：**2026-11-11 已记录**。本机 `runtime/course-content/automotive-aerodynamics/` 下 COURSE_MAP v0.3、STRUCTURE_AUDIT v0.3、第一季方案 v0.2 已同步；未改代码、契约或门禁。

## D-089 采纳工业化生产流程 V2.0，按工作包逐步落地

**背景**：所有者 2026-11-12 提出工业化生产流程 V2.0 建议稿（v2/工业化生产流程V2.0-建议稿.md，已归档删除），要求结合本项目实际逐步落实，而不是一次建成。P0 基线审计（v2/P0-基线审计.md，已归档删除）已把建议稿的六个工作包与现有代码逐条核对。

**决策**：

1. **采纳方向与工作包**：WP-0～WP-5 与 P0～P6 的顺序成立，按 P0 → P6 逐步落地，不做一次性大改。核心原则照原稿：交付质量是唯一验收标准，时长、镜头数、动画数不作闸门。
2. **四处实施细节按现状调整**（理由见审计 §5）：
   - Shot Sheet 不新增 `shot-sheet.yaml`，改为 `storyboard.schema.json` v2 增量扩展 + `production.yaml` 同步扩展，保持"一模式一权威"（§5.1）。
   - Animatic v1 的输入用 `shots.json`，不等 Shot Sheet；P1 先做 Animatic（§5.2、§5.7）。
   - Voice Bible / Lexicon 按 `sha256` 寻址，不按文件路径；放在内容根（§5.3）。
   - 五个 `*_VERIFIED` 状态做映射表，不改 `quality.py` 的现有状态名（§5.6）。
3. **先修后建**：P0 审计 §6 的 D1～D3（音色参考死路径、`shots` 模式引擎源不走内容根）必须在 P1 之前修完，否则 Animatic 会读错路径。
4. **每个工作包落地时更新权威文档**（PRD / ARCHITECTURE / TRACEABILITY / ACCEPTANCE），`docs/v2/` 只留规划与审计，不成长为第二套规范。

**后果**：CourseControl 在现有粒子上新增 `animatic`、声音资产与 lock 三类能力，不引入新的调度系统；旧课程不需要一次性迁移。试点课程定为 `<slug>`（1260 s，`scene` 模式，构建产物齐全）。

**实施状态**：**2026-11-12 已记录**。P0 完成：基线审计、文档不一致修正、§6 的 D1～D3 与 D7 修复并复测。P1 完成：`course-control animatic`（FR-40）已实现并在三门真实课程上跑通，见 `docs/动画预览-Animatic.md`。P2 完成：Voice Bible / Lexicon（FR-41）已实现并接进合成缓存键，见 `docs/声音资产-VoiceBible与Lexicon.md`；CourseControl 533 用例通过 / 7 跳过，真实 TTS 合成本轮未执行。D4/D5 属课程内容，待所有者决定。P3 第一段完成：镜头表已落为 `storyboard.yaml` 的 `schema_version: 2`（FR-42，`docs/镜头表-ShotSheet.md`）；导演计划合并未开始。P4 完成：Picture / Dialogue Lock 与失效映射（FR-43，`docs/锁定与失效.md`）。另按 FR-44 完成仓库与项目分离（`docs/仓库与项目边界.md`）。P5 真实课程全链路验证未开始。

## D-090 汽车空气动力学样板口径：书为内容权威、真实 CFD 为案例证据、C 版旁白默认、Cp 上限 1

**背景**：B01+B02 样板在重设计中确认了三类事实：书内结论经过多方校核，应作为系列内容的主依据；本机 DrivAer STAR-CCM+ 求解结果目录有可用的真实结果，但其 DrivAer Fastback 案例的尾板 Cp 只有约 −0.05，不能拿来支撑“尾板大低压决定阻力”的普适说法；A01 的 C 版旁白改善了韵律，但字幕必须按处理后的音频重建。另有一批跨 30 集共用的参数、单位、色标与出图规范被反复口头交代。

**决策**：

1. **书为内容权威**：Schuetz (ed.), *Aerodynamics of Road Vehicles*, 5th ed. 作为系列内容主依据；德文第六版用于彩色图源。真实 CFD / 风洞案例作为具体工况证据，不以单案例推翻书的一般结论，也不把书的一般结论写成单案例的实测值。
2. **30 集预算不因样板合并而减少**：B01+B02 可作为**制作样板**合并验证；正式集仍拆成 B01、B02，保持 30 集。样板通过后按 `STRUCTURE_AUDIT.md` §4 拆分。
3. **三维模型走 Blender**：能用现成 DrivAer 模型就用；Manim 贴图不可用时，用 Blender 渲染、打光、材质与相机，再由 Remotion/ffmpeg 合成；不因引擎限制退回低质量示意。
4. **ParaView 出图统一口径**：平行投影；`fill≈0.9`，车铺满画面；对外数值与图例 **2 位有效数字**；Cp 色标上限 **最多到 1**（不可压缩流表面 Cp 一般不超过 1），默认 `−1…1`，不用自动范围；STAR 导出的 `Pressure` 是相对 101325 Pa 的表压，`PressureCoefficient` 已是 Cp，ParaView 不再重复减 p∞。
5. **C 版旁白默认**：B01 起所有集默认做 C 版（A01 的响度/语速/停顿/局部音高配方），不再先做基线版；字幕必须在 C 版音频之后用 ASR 词级时间戳重建，`subtitles-qc` 不过不进合成。
6. **时长**：每集至少 **20 分钟**，以最终实测输出为准，不设硬上限。
7. **共性参数入子项目**：标准大气、Cp/q/Re 定义、STAR/ParaView 压力口径、色标、有效数字、出图规范、书源与真实案例资产统一写入 `<内容根>/projects/automotive-aerodynamics/空气动力学-通用参数与口径.md`，各集引用，不重复交代。

**后果**：B01+B02 样板按真实数据重做压力页；书与案例的分工写进每集知识包；C 版与字幕顺序固定；30 集预算保持不变。**实施状态**：**2026-11-12 已记录**；通用参数文件已建，样板重设计进行中。

## D-091 落地 V2 契约层与质量闭环（M1–M6），产品边界不变

**背景**：2026-11-13 所有者要求按外部架构审计与最新产品方向"全量落实"，随后明确具体课程先跳过。本轮把能独立验证的部分落成代码与契约，避免继续停留在文档层。

**决策**：

1. **M0 六份文件作为规划基线，不是生效规范**：`docs/v2/m0/` 只用于指导迁移；任何结论要写进 PRD / ARCHITECTURE / TRACEABILITY 并经决策记录才生效（与 D-089 第 4 条一致）。
2. **M1 闭环修补落地**：字幕 QC 成为 `subtitles-build` 后的自动门；`quality-gate` 校验报告新鲜度；animatic 增加 0.083 s 验收阈值告警；新增五态映射表并修正文档漂移。
3. **M3–M6 以增量契约落地，不改现有构建路径**：ProjectSpec、ArtifactRegistry、RunRecord；阶段 DAG 只影响 `--resume-from` 与失效范围；质量缺陷/修复计划/回归/证书；Knowledge IR 与课程规划校验。现有 80 个命令不改名、不改变默认行为。
4. **产品边界仍不生效**：PRD §1 目标、§1.2 非目标、硬约束 1 与 4 的改写（无人值守、无人工审批）继续等待所有者决策，本轮不修改。
5. **M2 真实 P5 暂缓**：所有者明确"具体课程先跳过"，因此不选课、不重跑渲染、不宣称 P5 通过。

**后果**：CourseControl 605 用例通过 / 7 跳过，KnowledgeStudio 38 通过，当时的 `check.ps1` = `check ok`。新增契约暂不被构建流水线读取；M5 修复执行器、M6 自动研究与 Mode B、A3 执行器仍未实现。执行台账见 `docs/v2/m0/EXECUTION_PLAN.md`。

## D-092 PRD v2.0：双生产模式与无人值守目标

**背景**：2026-11-13 所有者要求更新 PRD，把项目从"人工撰写内容 → 成片"升级为"原始材料 → 精品课程或主题视频"。M1–M6 的契约与质量闭环已在同日落地（D-091），产品边界具备改写条件。

**决策**：

1. **PRD 升到 v2.0**：产品目标改为双模式（Course / Topic Video）共用一个八阶段内核；质量验收是唯一交付门槛；无人值守是目标等级 A3，当前实现等级 A1。
2. **非目标重写**：删除“无人工确认的整课内容直接落盘”与“让 LLM 直接判定事实”两条旧表述；改为“LLM 不得单独裁决事实，事实结论必须有可定位来源与程序化规则；无法验证即不交付”。自动发布、多机调度、云渲染、自研模型/引擎仍在范围外。
3. **硬约束同步**：CLAUDE.md 第 1 条改为“存量内容归用户所有 + 生成内容带证据链、所有者保留拒收权”；第 4 条改为“AI 输出必须经程序校验与可定位证据验证，无法验证不得交付”。
4. **新增 FR-45～FR-51**：项目契约、制品/运行记录、阶段 DAG、质量缺陷闭环、知识概念层与课程规划、自动化等级与停机条件、主题视频模式（PLANNED）。
5. **不宣称未完成的事**：P5 全链路、A3 实跑、自动研究、自动修复执行器、Mode B 流程仍为未满足项，写进 §3.1、§9 与 OPEN-07～10。

**后果**：PRD 与代码、文档、CLAUDE.md 的边界一致。D-091 中“产品边界仍不生效”的表述由本决策取代；D-091 的契约落地内容继续有效。历史记录 `P5-全链路验证.md` 与 `V2-工业化完成度评估.md` 已归档到 `<内容根>/archive/docs-2026-11/v2/`，仓库只保留现行契约与指导。

## D-093 汽车空气动力学改为 10 分钟单集、9 集入门专题

**背景**：旧方案为 30 集 × 每集 20–30 分钟。a01 在 21.5 分钟、307 条字幕处失败并整集归档；B01+B02 20–24 分钟样板反复重做。长单元放大了字幕、音画同步与返工成本。所有者 2026-11-13 决定改用更小的交付单元，并重新组织第一套课程。

**决策**：

1. **Episode 是最小交付单位**：8–12 分钟，目标 10 分钟，只回答一个核心问题；不注水，7 分钟能讲清楚就按 7 分钟交付。
2. **Course（专题）是产品单位**：8–9 集，约 80–90 分钟。
3. **第一专题（入门）9 集**：基础 2 集、气动力 2 集、流动现象 2 集、气动设计 2 集、验证 1 集；编号 T1-01～T1-09，见 `COURSE_MAP.md` v1.0。
4. **旧 30 集方案作废**：不再作为生产排期；旧节点转为知识素材库，供进阶专题与工程实践专题取材。旧文件归档到 `<内容根>/archive/projects/automotive-aerodynamics/plan-2026-11-11-30x20/`。
5. **取代范围**：D-088 的 30 集预算、D-090 第 2 条（30 集）与第 6 条（每集至少 20 分钟）由本决策取代；D-090 关于书为内容权威、真实 CFD 为案例证据、C 版旁白、Cp 上限与通用参数的其他条款继续有效。
6. **质量优先于数量**：集数增加不降低单集标准；每集独立 QC、独立交付，一集不合格不重做专题。

**后果**：`COURSE_MAP.md` v1.0、`第一季方案.md` v0.3、`系列口径统一.md` v2.0、`汽车空气动力学-生产方向.md` 与 `空气动力学-通用参数与口径.md` 已同步；`STRUCTURE_AUDIT.md` 保留为书目结构依据。本轮不改代码，不宣称第一专题已生产。

## D-094 汽车空气动力学全书定为 90 集大纲

**背景**：D-093 只定了第一专题 9 集，全书规模未定。所有者 2026-11-13 明确：整本书按约 90 集拆，每集约 10 分钟；后续提到这本书，以该大纲为准。

**决策**：

1. **全书 90 集**：10 个专题 × 9 集，每集 8–12 分钟（目标 10 分钟），总计约 900 分钟。
2. **大纲权威**：`COURSE_MAP.md` v2.0 是这本书的集号、标题与核心问题的唯一来源；专题为 T1–T10，集号为 T1-01～T10-09。
3. **T1 是第一套产品**：D-093 的第一专题即 T1（9 集 / 约 90 分钟），内容按 v2.0 大纲重写；先做 T1-01 作为 10 分钟样片。
4. **取代范围**：D-093 第 3 条关于“第一专题 9 集即全部”的范围表述由本决策取代；D-093 关于 Episode 是最小交付单位、旧 30 集方案作废、质量优先的条款继续有效。
5. **旧方案仍然作废**：30 集 × 20–30 分钟方案不恢复，归档位置不变。

**后果**：`第一季方案.md` v0.4、`系列口径统一.md` v3.0、`汽车空气动力学-生产方向.md`、`STRUCTURE_AUDIT.md` 头部与项目 README 已同步为 90 集口径。本轮不改代码；生产从 T1-01 开始，不宣称任何一集已完成。

## D-095 汽车空气动力学：书为唯一依据，本轮不做真实仿真案例

**背景**：2026-11-13 所有者明确：这套课程只用书里的内容展开，不加任何实际仿真案例；图片可检索论文或直接用书图，保证准确；动画二维或三维都可以，说明问题即可，不要做成 PPT。

**决策**：

1. **书为唯一内容依据**：本轮 90 集只基于书中的概念、图、试验结果与工程结论展开，不使用本机 STAR-CCM+/ParaView 结果，不另造车型或仿真案例。
2. **论文只作核对与补图**：公开论文可用于事实核对或补充图片，必须标注来源（DOI/图号/页码），不得包装成“我们的仿真结果”。
3. **图片规则**：书图优先，论文图次之；画面内保留出处条，账本记录书名/版次、图号、PDF 页、用在哪一集哪一镜；可以裁切、排版、重绘，不改图注、坐标、单位、图例与科学内容。
4. **动画规则**：二维或三维均可，标准是把机制讲清楚；每集至少一个解释性动画；禁止 PPT 式整页文字、逐条弹字与只会翻页。
5. **取代范围**：D-090 第 2 条的“真实 CFD 为案例证据”与第 4 条的 STAR/ParaView 口径在本轮 90 集中暂不使用；D-090 关于书为内容权威、C 版旁白、Cp 上限与通用参数的其他条款继续有效。

**后果**：`COURSE_MAP.md` §3.5、`第一季方案.md` §3.5、`汽车空气动力学-生产方向.md` §4 与 `空气动力学-通用参数与口径.md` §7 已同步；真实案例资产保留给后续需要案例的专题，不在本轮引用或上屏。

## D-096 新闻类升级为调查报道标准，作废“新闻禁用 BGM”

**背景**：2026-11-14 所有者对新闻类生产提出升级方向：从成熟的短篇商业新闻解说升级到专业纪录片 / 商业调查水准，并要求按“内容研究 → 叙事 → 视觉导演 → 声音设计 → 后期 → 成片验收”的优先级排布，与既有文档冲突处改旧内容。首个实例为 `nvidia-huang-file`（262 s，82 分为主观粗评）。

**决策**：

1. **建立编辑标准**：[新闻与调查报道标准.md](新闻与调查报道标准.md) 为新闻类唯一编辑标准；[新闻视频生产流程.md](新闻视频生产流程.md) 改为它的执行步骤。
2. **证据优先**：`authoring/fact-check.md` 必含证据矩阵、时间线交叉验证、反方证据检索（找不到也写检索范围）、数字口径与「本片明确不主张」；做不完不开工。
3. **六幕叙事**：Cold Open → Context → Discovery → Mechanism → Counterargument → Implications；机器契约仍是 `narrative-plan` 的六个 beat，映射见标准 §2。
4. **视觉语法库**：实景 / 关系动态图 / 地理空间 / 数据可视化 / 证据展示 / 三维机制六类，信息变化才换画面。
5. **声音四层**：旁白 / 音乐 / 音效 / 环境声分开设计，音乐分段进退、关键证据处让路。**“新闻类禁用 BGM”作废**。
6. **发布线**：100 分制 ≥ 75 才发布、≥ 85 为专业线；研究与事实准确性 < 16/20 直接不发布；另回答双验收问题（关闭旁白画面是否成立、打开旁白逻辑是否完整）。

**取代范围**：D-073 第 4 条把“课程/新闻带 BGM”列为 blocking 的口径，对新闻类由本决策取代（正式课程仍禁用 BGM）；`docs/内容类型与音频策略.md` 的新闻行、`docs/声音导演层.md` 的 `news` 音乐策略同步修改。D-073 的其余配置快照条款继续有效。

**后果**：文档已同步；**代码未改**——`voice/audio_plan.py`、`sound/planner.py`、`sound/checks.py` 仍按旧策略拦截新闻音乐，缺口登记在标准 §10。在门禁放开前，新闻音乐只做设计与试混，不得写成“已通过检查”；是否改门禁由所有者决定。

## D-097 交付质量为唯一门禁，音乐策略不再拦截

**背景**：D-096 记录的新闻音乐层被 `content_kind` 门禁拦截。所有者 2026-11-14 明确：**改门禁，除了交付质量是最终门禁，没有其他门禁。** 内容类型只决定默认口味，不决定能不能用音乐。

**决策**：

1. **移除音乐的内容类型门禁。** `voice/audio_plan.py` 不再因 `content_kind` 报错（`bgm_allowed` 恒为允许）；`sound/checks.py` 删除 `sound.bgm_policy`；`sound/planner.py` 的静默 cue 改为“未声明音乐时的默认”，不再声明策略禁令。
2. **配置层降级。** `bgm_policy_violation`（blocking）改为 `bgm_policy_advisory`（warning）：正式课程 / 新闻声明 BGM 时提示确认，不阻断构建。
3. **保留的阻断项都属于交付质量或法律风险**：未知许可、CC BY 缺署名、未核实授权标商用；响度与峰值目标；解码、冻结、字幕结构等 `media-qc` 检查。风格、模板、语法、镜头时长一律不作为门禁（与 D-071 一致）。
4. **同时修复** `build_lock._pid_alive`：Windows 上 `CTRL_C_EVENT == 0`，`os.kill(pid, 0)` 会向控制台进程组发 Ctrl+C 而不是探活；改用 `OpenProcess` + `GetExitCodeProcess`，`test_stale_lock_is_reclaimed` 恢复稳定。

**取代范围**：D-073 第 4 条把“课程/新闻带 BGM”列为 blocking 的口径整条作废（不只新闻类）；D-096 的“代码未改、门禁待定”后果由本决策关闭。其余条款继续有效。

**后果**：`test_audio_plan.py`、`test_config_resolve.py`、`test_sound_design.py` 已按新口径改写；`docs/内容类型与音频策略.md`、`docs/声音导演层.md`、`docs/stabilization/CONFIGURATION_STANDARD.md`、`docs/新闻与调查报道标准.md` §10、`CLAUDE.md` §2.5 已同步。正式课程的音乐仍是“默认不用”，只是不再由代码强制。

## D-098 编辑口吻定为「有锋芒的调查解说」，反讽为调味不是门禁

**背景**：2026-11-14 所有者提出把新闻/商业/科技内容做成 **Intelligent Satirical Documentary**：用调查建立可信度，用视觉建立沉浸感，用反讽建立锋芒，用幽默降低理解门槛；配比 40% 调查与事实 / 30% 视觉与叙事 / 20% 观点与反讽 / 10% 情绪与幽默。要求“有机结合，后续按照这个来”。

**决策**：

1. **建立语气层**：[docs/creative/编辑口吻与反讽指南.md](creative/编辑口吻与反讽指南.md)。调查为底座、解释为主体、反讽为调味；反讽必须从事实矛盾中产生，之后回到证据。
2. **密度**：一个叙事片段最多一个反讽点，整片 2–5 处；没有合适的就写直白，不硬凑。
3. **四种表达**：deadpan / 逻辑反差 / 反问 / 荒诞类比 / 制度性讽刺；优先前两种与制度性讽刺。
4. **四条边界**：已证实可讽；合理推论可调侃但须同屏给依据与反方；未证实指控不包装成事实；阴谋论只分析传播逻辑。禁区为外貌、口音、身份、隐私。
5. **视觉反讽**：严肃版式配荒谬内容、关系图扩张、标题对照、冷停顿；画面说，旁白不说破。
6. **不新增门禁**：语气标注（`deadpan` / `irony` / `straight`）只影响读法，不改变事实层级；验收用“指向证据 / 指向结构 / 对方只反对语气”三问。

**同步**：`docs/新闻与调查报道标准.md` 新增 §2.2；`CLAUDE.md` §1 索引与 §2.5 第 7 条；`docs/README.md`、`docs/阅读顺序.md` 索引；系列 bible §13 增加一条语气规则。

**范围**：从下一集开始适用。`data-center-power-bill`（2026-11-14 在产）按旧口吻完成，不为此返工。

**后果**：无代码改动；语气层不改变证据、结构、视觉语法、声音四层与 100 分制。

## D-099 新闻素材不设授权门禁，切片与网页滚动直接用

**背景**：2026-11-14 所有者明确：新闻解说就是找资料整合；引用公开报道的短片段、官方发布、新闻网页滚动是常规做法，要求“先授权”等于让自媒体没法做。审计后确认：代码层没有拦视频素材（`RenderArtifact` 支持 `video`，`compose.mode=recording` 接受 `base_video`），真正拦人的是两处编辑规则。

**决策**：

1. **删除素材授权门禁**：新闻视频切片、官方发布、网页滚动与截图、静帧都可以直接使用；不设授权审批、不设素材准入门槛。
2. **只保留两条红线**：不伪造、不错配来源；不改原声以改变语义。
3. **出处照标**：画面或片尾标来源即可，不作为前置条件。
4. **同步范围**：`projects/beyond-headlines/README.md` 规则 4、`docs/新闻与调查报道标准.md` §3.1/§3.3、`CLAUDE.md` §2.5 第 8 条。

**取代范围**：系列 bible 原“不使用未授权的新闻视频”、新闻标准“未授权新闻画面”与新故事风格评估中“无 broadcaster footage”的限制，全部不再作为规则。音乐许可与声线授权不在本条范围内。

**后果**：剪辑流程改为“找素材 → 切片/滚动 → 配讲解 → 标来源”，不再为每段素材找授权。样片见 `build/news-cut/`。

## D-100 预览/发布双模式：先缩短反馈循环，再谈自动化

**背景**：2026-11-14 所有者转发生产线建议并明确：按建议落地；除客观事实必须校验外，门槛只剩交付质量，不设比例、秒数、素材禁用一类的门禁。核验后确认：480p 全片预览（`animatic`）已存在，缺的是 P0/P1、引擎单镜头预览缓存、统一入口与发布三态；视觉设计只传主题、声音设计不进构建；主题视频仍在线外生产。

**决策**：

1. **两种模式**：`preview` 与 `release` 共用场景、镜头、动画、字体、构图与时间线；预览只降分辨率、采样与编码成本。预览产物写 `build/<slug>/preview/`，永远不进 `deliver/`。
2. **三个层级**：P0 单镜头、P1 段落、P2 全片。层级不是门禁；成熟模板可以只做 P2 或抽样。触发预览的条件是变更，不是日历。
3. **统一入口**：`course-control render shot|segment|project`；`--project` 走 `ProjectSpec` 的 `topic_video`。课程与主题视频共用预览清单、缓存与构建记录，不强行统一底层引擎。
4. **设计消费**：`design/visual_design.json` 的完整镜头设计写入 `shots.json`，Remotion 消费构图焦点与运镜；引擎侧保留 `design.json` 供场景读取。改设计会改变画面并触发对应单元重渲。
5. **发布三态**：`release-check` 串起 `media-qc`、`subtitles-qc`、`quality-report`、`quality-gate`、缺陷与证书；`PASS` / `FAIL` / `INCOMPLETE`，缺项不通过。
6. **只保留交付质量与法律风险**：不新增风格、比例、秒数、素材类型门禁；预览层级、镜头数量、动画比例都不作为发布条件。主题视频的许可声明进入 `production.topic_video.licences`，`unknown` 或 CC BY 缺署名阻断发布。

**落地**：`CourseControl/src/course_control/preview/`、`release/check.py`、`cli/preview.py`；`shared/schemas/project-spec.schema.json`、`storyboard.schema.json`、`shots.schema.json` 已再生成；`RemotionStudio/src/components/DesignMotion.tsx` 消费设计。实测：`02-car-aerodynamics` P0 854×480；`06-attention-sample` P0（Manim/CodeVideo）与 P1；`fengshui-wind-water` P0 480×854、P1、P2 152 s；`aging-evolution` release-check 停在人工复核（`INCOMPLETE`），符合“skip ≠ pass”。

**补测（同日）**：Blender 单镜头预览在 `lesson-blender-only` 夹具上实跑（854×480 / 1.0 s）；同时修掉当时的 Blender PowerShell 包装器与 `BlenderStudio/scripts/render_common.py` 把 `build/` 相对路径解析到工作区而不是内容根的旧缺陷。

**未完成**：主题视频的 P0/P1 时间窗需要在 `project.yaml` 声明；10 分钟端到端试生产仍待真实课程；设计字段中的 `keyframes` / `continuity` 只传递、尚未被引擎逐项消费。

## D-101 三条生产方向：课程、新闻、3 分钟 Vibe

**背景**：2026-11-14 所有者给出三条后续生产方向，并要求结合实际展开，方便分别使用现有流程。所有者同时明确：**硬性门禁只有最终交付质量；没有什么东西是不能引用的。**

**决策**：

1. **三条线并存，共用控制层，不共用内容标准**：
   - 01 完整课程：10–20 分钟，知识递进，`duration.profile: standard` 默认 target 1200 s / max 1320 s。
   - 02 新闻与调查：4–12 分钟，六幕，证据矩阵 + 机制解释 + 独立判断。
   - 03 3 分钟 Vibe：2–4 分钟，一个核心点 + 一次视觉体验，Blender / Remotion / Manim 按内容选择。
2. **门禁只有交付质量与事实/法律红线**：不设比例、秒数、素材类型、风格、语法、镜头数量门禁；预览层级是工作方式，不是审批关卡。素材引用不设准入，只保留“不伪造、不错配来源、不改原声语义”。
3. **不另建第二套代码**：三条线都用 `ProjectSpec`、`render shot|segment|project`、预览缓存、`release-check`。新闻/主题视频用 `production.topic_video`；课程用 `production.course.lesson`。
4. **参考对象只校准方法**：课程线参考 CrashCourse / MRU / Great Courses / Wendover / Economics Explained / 3B1B / Yale / StatQuest / Swedish Investor；新闻线参考王志安 / Johnny Harris / Vox / DW；3 分钟线参考微型视觉纪录片 + 科学可视化。拆解记录写五问，不复制内容与风格。
5. **保留两个待所有者决定的点**：新闻 100 分制的 75/85 数字阈值是否继续作为发布条件；风水频道“无旁白”是否改为旁白驱动。两者都不在本文暗改。
6. **素材权利记录不设门禁**：D-099 继续有效。来源登记可记录 `rights_note` / `usage` 作为风险记录，不作为准入或发布条件；音乐作为背景使用时，许可与署名仍按 D-097 记录。

**后果**：新增 `docs/v2/生产方向-00-总览.md`、`生产方向-01-完整课程.md`、`生产方向-02-新闻调查.md`、`生产方向-03-三分钟Vibe.md`。后续三条线分别用同一套预览/发布流程；10–20 分钟、4–12 分钟、2–4 分钟都是默认预算，不是秒数门禁。

**补充（2026-11-14）**：

1. `preview-pilot --project` 已支持主题视频，P0/P1/P2 成本记录不再只服务 lesson。
2. 新增 `docs/v2/任务书-风水AB测试.md`：38.09 s 段落、三版共用脚本/节拍/音乐、共同评价 + 方向性评价、交付物与验收。
3. 方向 02 的版权表述改为三层：来源使用、内容引用、素材再利用；只有“复用风险”被记录（`rights_note` / `usage`），不是门禁；D-099 不因表述调整而改变。
4. `visual-design` / `sound-design` 的 `--project` 适配器仍未做；等 A/B/C 样片跑完，根据实际字段需求再定。

**补充（2026-11-18，长课视觉强度分层）**：

1. 10–20 分钟长课默认 **结构化板书 ≈80% + 关键机制动画 ≈20%**。稳定页不是“稀疏模板页”：必须有证据大图、多级文字、注记和来源；动画只放在因果关系最抽象、最反直觉的节点（T1-01 是分离线 → wake → vortex 这一段）。
2. 2–4 分钟短视频维持高密度、高动效；4–12 分钟新闻用组件化卡片/代码/图表/网页。三者共用控制层，视觉强度分开。
3. T1-01 应用：15 页 2:12 golden sample 是关键机制摘录，允许动画占比高于 80/20；12 分钟正片按 80/20 铺稳定板书，只在第 8–11 页（分离/wake/vortex）和第 12–14 页（证据揭示）动。
4. 不新增门禁；本条是视觉策略，不是审批关卡。

## D-102 主题视频源码与素材归内容根

**背景**：2026-11-14 所有者明确：临时文件和实际课程文件相关内容都应放在内容根。此前一次性主题视频的 Remotion 源码与 public 素材在仓库内，和“远程仓库只放工作流”的边界不一致。

**决策**：

1. **源码归内容根**：`fengshui`、`fengshui3d`、`compound`、`guofeng`、`vibe` 与 A/B/C 实验源码移到内容根；仓库只保留程序。
2. **Remotion 用本地 junction**：`RemotionStudio/src/<name>` 是指向内容根的本地 junction，不提交。`tsconfig`/webpack 按原路径解析，换机器需重建 junction。
3. **public 用生成副本**：Remotion bundler 在 Windows 上不能跟随 `public/` junction（EPERM），所以 `TopicPlan.public_assets` 在渲染前把内容根源目录复制到 `RemotionStudio/public/<name>/`；副本 gitignore，源仍在内容根。
4. **git 索引移除**：已提交的主题视频源码从索引移除并加入 `.gitignore`；仓库克隆后不含这些课程内容。
5. **Blender 任务用绝对路径**：实验任务放在内容根，`blender-render.ps1 -Task` 用绝对路径；`scene_system` 与 `render_common` 增加 `content_root` 参数，`build/` 解析按内容根。

**后果**：仓库只剩程序、夹具与契约；内容根持有课程源码、素材、构建与交付。`check.ps1` 仍通过；主题视频渲染前需保留 junction 或运行内容根同步。

## D-103 复用优先写入硬约束：能用现成的绝对不重复造轮子

**背景**：2026-11-14 所有者明确：后续项目里，Blender、Three.js、Remotion、Manim、前端组件、模型/材质/HDRI/贴图/插件/模板，能用现成的就绝对不要重复造轮子。此前 CLAUDE.md 第 12 条已有“复用优先”，但没有明确覆盖 3D 资产与场景组件。

**决策**：

1. **扩展硬约束 12**：从“代码依赖复用”扩展到 3D 模型、PBR 材质、HDRI、贴图、字体、音频、Blender/Three.js 插件、场景配方与前端组件。
2. **默认动作**：先查本地资产库（`<内容根>/assets/3d/library.json`）与现成实现；能下载、能引用、能组合的，不自建。
3. **允许自建的唯一条件**：现有资产无法满足需求（许可、风格、特定机制、精度），并在集方案或决策记录里写明理由。
4. **自建产物必须可复用**：进资产库或组件库，登记来源、许可、尺寸/面数/用途，不能一次性用完就丢。
5. **同步**：项目 `CLAUDE.md` 第 12 条、全局 `~/.claude/CLAUDE.md` 新增“复用优先（所有项目）”、`docs/第三方依赖准入规范.md` §1/§5、`docs/本地3D资产库.md`。

**后果**：后续场景优先用资产库 + 场景配方；没有合适资产时先补库，不先写几何表达式或手搓模型。引入资产仍按准入规范校核许可、体积、版本与负面效果。

## D-104 三维场景拆成资产库 / 环境 / 镜头三层

**背景**：2026-11-14 所有者要求按电影/动画标准流程构建 A 方案，并采纳“内容生产 / 3D 资产环境 / 影视交付分离”的建议，先做 vertical slice，不先开发庞大平台。

**决策**：

1. **三层文件，层间只走 id 与 spec**：
   - Level 1 资产库：`<内容根>/assets/3d/library.json`；唯一知道模型/贴图/HDRI/heightmap 路径的地方。
   - Level 2 环境：`assets/3d/kits/<series>/environments/<place>.json`；拥有地形、天空、布景、固定灯光；可被多个镜头复用。
   - Level 3 镜头：`assets/3d/kits/<series>/shots/<shot>.json`；引用一个 environment，拥有相机、帧数、时长、profile 与输出。
2. **AI 只写 Scene Specification，不逐镜头写任意 Python**：AI Planner → JSON spec → 固定 Builder (`scripts/build_asset_scene.py`) → Validator (`asset-scene-validate`) → Blender Renderer。
3. **契约与能力注册表**：`shared/scene-specs/` 下的 JSON Schema + `capabilities.json`；相机模板是受控词汇（`static_hold` / `dolly_in` / `dolly_out` / `pan` / `tilt` / `crane` / `orbit` / `tracking` / `parallax`）。
4. **轻量链接优先**：当前 shot 构建时把 environment 合并进来；规模变大后切 Blender Library Linking + Overrides，不改变 spec 格式。
5. **资产元数据升级**：`version`、`quality_level`（proxy/standard/hero）、`dependencies`、可选 `preview`；`asset_library.py` 支持 `--quality` 与依赖检查。
6. **风格 preset**：`shared/grammars/style-presets.yaml` 定义 `cinematic_realism`、`scientific_visualization`、`stylized_diorama`、`technical_cutaway`；是默认值，不是门禁。
7. **只做 vertical slice**：风水 e01 的 ridge / valley / water 三个环境 + a1/a2/a3 三个镜头，先 blockout/animatic，再只推进两个 hero 镜头；不先建通用平台。

**后果**：环境改一次，所有引用镜头复用；镜头可独立调相机与输出；AI 产物可校验、可复现。旧的单文件 `scenes/*.json` 仍兼容 `--recipe`，但新场景写 environment + shot。发布门禁仍是最终交付质量，Schema 只保证可构建与资产存在。

## D-105 内容哈希只覆盖可复算事实，审批状态单独存放

**背景**：`quality-report.json` 的 `content_sha256` 曾包含 Q5 的审批派生状态与理由，review 批准写入后哈希改变，release 批准又要求 review 绑定当前哈希，形成 review/release 互锁；package 读取的 `RELEASE_APPROVED` 又是批准前写入的旧值。

**决策**：

1. **内容投影**只含 Q1–Q4 的状态与理由、Q5 的产物事实、由这些事实派生的 risks；Q5 的审批字段不参与哈希。
2. **审批状态**（review/release 是否具名批准、时间、绑定哈希）单独存放；报告里的派生布尔值读取时复算，不作为证据。
3. **证书、门禁、release-check、release-approve、package、package-verify 共用** `course_control.quality.evidence` 的封闭 Q 枚举与 `evidence_problems`，不再各自复制判断。
4. **具名审批**：`human`、`owner`、`system`、`claude` 等角色/机器名一律拒绝；审批必须带 `lesson`、`stage` 与三方哈希。
5. **schema 2**：`quality-report`、`certificate` 与 approval 升到 schema 2；schema 1 是历史记录，读取端要求重新生成或重签，不静默兼容。

**后果**：review → release 路径上内容哈希恒定；批准不会让被批准的内容失效；旧 `"human"` 记录不再被接受，已有课程再次发布前需具名重签。

## D-106 交付顺序：release-approve → package → package-verify

**背景**：原文档把 package 排在 release-approve 之前，而 package 只有在 release 已批准时才能是 pass，于是交付包永远停在 incomplete；`release-approve` 又只读已有报告，没有跑完整链。

**决策**：

1. **顺序**：`release-check`（自动全链）→ `release-approve`（具名，内部先跑同一全链）→ `package`（全部检查与审批成立才 pass）→ `package-verify`（重算证据）。
2. **写审批不改内容**：批准文件写入后复算内容哈希，必须与批准时一致，否则删除该批准并退出 2。
3. **包 schema 升到 2**：凡是 `present` 的条目必须有有效 sha256；分镜要求从质量报告的 Q5 产物事实推导并完整复算签字链；包内路径拒绝 symlink/junction 与其祖先；旧 schema 1 包作为历史记录不再验证，`package-verify` 明确提示重新打包。
4. **非 pass 不覆盖**：`incomplete` 与 `fail` 都写在 `deliver/<slug>.attempt/`，已安装的 pass 包与清单保持不变。

**后果**：交付包不再依赖人工重跑报告；schema 1 旧包需要重新打包才能通过 `package-verify`。

## D-107 开发回归与生产检查分开，路径边界先于修复

**背景**：`check.ps1` 过去直接对生产内容根做 frame audit、写真实异常队列与生产日志；测试与开发证据因此可能混进课程内容根。

**决策**：

1. **开发回归**：`check.ps1` 创建 `%TEMP%/CourseWorkspace/run-<id>` 隔离内容根，设置 `COURSEWORKSPACE_MODE=dev`、`COURSEWORKSPACE_DEV_ROOT`、`COURSEWORKSPACE_DEV_WORKSPACE`；单元测试、夹具、合成课程全链测试只读写该根；成功后删除运行根，日志留在 `%TEMP%/CourseWorkspace/state/last-check.log`。
2. **生产检查**：`release-check`、`release-approve`、`package`、`package-verify` 必须显式指定生产内容根（`COURSEWORKSPACE_CONTENT_ROOT` 或 `config/local-paths.yaml`），dev 模式直接拒绝；`package` 只写 `<内容根>/deliver/<slug>`，不开放任意 `--out`。
3. **路径**：源码在仓库；开发临时在 `%TEMP%/CourseWorkspace/`；生产临时在 `<内容根>/build/`；最终交付在 `<内容根>/deliver/`；开发回归日志不写 `<内容根>/runtime/logs/`。
4. **测试**：`review → release → package → package-verify` 的全链测试在合成课程中构造；junction 用例在 Windows 上不能创建时直接失败，不静默 skip。

**后果**：开发回归不再产生或修改任何生产内容；生产证据只由生产命令写入。真实内容根的 41 个本地课程测试在 dev 模式显式跳过，并计入跳过数。

## D-108 汽车空气动力学改为 14 章 / 13 模块 / 180 集

**背景**：D-094 以"10 个专题 × 9 集 = 90 集"定规模，是在只读了 T1 的阶段做的估算。按全书 14 章逐章核过页数（正文 22–1195 页，1174 页）与带图注原图（1120 张）之后，90 集无法覆盖第 4 章这类占全书 18% 的主干，也无法容纳风洞与数值方法。

**决策**：

1. **规模**：14 章 → **13 个模块 / 180 集**，每集 8–12 分钟（目标 10 分钟），约 32 学时。原书第 12 章 Helmets 并入 T11，编号 `T11-H01～H05`；模块编号保留原书章号，因此没有 T12。
2. **分配**：集数按章节页数加权（`页数 / 1174 × 180`），再用带图注原图数量校核。章节边界取 Docling 书签，小节边界取正文 `## N.M` 标题，两者交叉核对——本书书签不完整，只靠书签会整节漏掉。
3. **第 4 章**：拆 33 集，其中 `4.5.2 Cooling Air Effect`（p.341–354）2 集（4.5.2.1 Inlet Losses、4.5.2.2 Radiator / Engine-Compartment Pressure Loss），`4.5.1`（p.273–340）10 集，`4.5.3` 5 集。T7 讲冷却系统内部流与工程布置，与 T4 交叉引用，不重复。
4. **发布波次**：Pilot 5–10、Core（T1–T4）63、Applied（T5–T10）58、Rider（T11）18、Methods（T13–T14）41。139 是核心、应用、骑行三波之和，不是首发包。T13/T14 保留在总图，不进第一批发布。
5. **素材**：原图优先；每集至少一条可追溯证据链，图数不是硬指标。原图索引与页码映射留在内容根，不进仓库。

**仍然有效**：D-093 的单集质量要求、8–12 分钟目标、旧 30×20 方案作废；D-095 的"书为唯一依据、原图优先、不伪造 CFD 与动画数据"。

**后果**：D-094 的 90 集规模失效、D-093 的 T1 九集编号失效、D-095 的"本轮 90 集"表述失效；三者正文保留为历史，不修改。`COURSE_MAP.md` 需按 180 集重写，`第一季方案.md` 在 T1 细排完成前标记为 superseded。

## D-109 T1-01 唯一 canonical lesson 与主题锁

> **D-113 更新（2026-11-18）**：T1-01 的主题改为 Hucho 5th ed. Ch. 1 §1.1；本条的能量主题、Ch.3 定量动机与 Fig. 1.67/3.9/3.25 不再作为 T1-01 依据。canonical slug 仍为 `t1-01-why-aerodynamics`。

**背景**：T1-01 反复被重建到不同目录和不同主题。canonical 内容同时存在 `t1-01-why-aerodynamics` 与临时 `aero-t1-01`，并且“§1.1 scope 概览”和“高速空气能耗”两种主题都曾被当作第一集。继续这样会出现多个“第一集”，评审也可能落在错误 slug 上。

**决策**：

1. **唯一 slug**：canonical lesson 是 `t1-01-why-aerodynamics`；`aero-t1-01` 只能作为历史实验目录，不得作为第一集交付入口。
2. **唯一主题**：第一集必须先建立高速空气代价：约 60 km/h 空气阻力超过滚动阻力的 B-Class 例子、阻力随速度平方增长、所需功率随速度立方增长、100 km/h 中型车约 75–80% 行驶阻力来自空气、`cD·A` 决定阻力、140 km/h 下 `cD 0.30→0.26` 约有 0.6 L/100km 收益。任务谱、形状、分离和烟流/CFD 只作后续解释与预览。
3. **来源范围**：定量动机使用 Ch.3 §3.1、§3.2.2、§3.2.5–3.2.6、§3.6.7；Ch.1 §1.1、Fig. 1.1、Fig. 1.67、Fig. 1.66 用于任务与设计约束。不得把尾部造型、边界层或 CFD 方法细节提前扩写。
4. **卡片与地图同步**：T1-01 card 的 core question、concepts、figures 与 180 集 `COURSE_MAP.md` 中的 T1-01 五视觉事件按本条维护。
5. **自动防漂移**：`config/course-chain.yaml`、`CourseControl/src/course_control/production/course_chain.py` 与 `scripts/check_course_chain.py` 检查 180 集计划、canonical slug、主题词、卡片图源、Ch.3 motivation claim、禁用重复 slug 和地图入口。lesson 用 `course_id` / `episode_id` 显式绑定课程身份；构建与签字共用同一 SHA-256 链路指纹。**（D-111 更新：关键词表与 slug 反查已撤销，改为显式绑定与结构断言；主题锁本身不变。）**

**后果**：第一集不得通过新建 slug 或重写 scope 来“重启”。改主题必须先改 D-109、card/map 与 canonical identity 配置；否则回归失败。`aero-t1-01` 只能保留为历史材料，不能报为第一集交付。

## D-110 180 集合同、身份绑定与审核冻结

**背景**：现行规模是 180 集。链路此前只按 T1-01 slug 反查，未知 slug 可以绕过；分镜签字也只冻结 storyboard 和截图，没有冻结课程计划、card 与 episode spec。结果就是审核看过的内容和生产最终使用的内容可能不是同一版。

**决策**：

1. **现行规模固定 180 集。** `config/course-chain.yaml` 的 `expected_episode_count` 固定为 180；`COURSE_MAP.md` 用模块集数展开为 180 个唯一 episode slot。模块总数、编号范围或 T11 头盔编号不一致时，构建必须在 `V-48` 失败，禁止猜测或回退。
2. **身份写进 lesson。** 课程内 lesson 必须声明 `course_id` 与 `episode_id`。一旦声明，缺配置、缺计划、slug 漂移、card 缺失、主题漂移都必须阻断；不再允许通过改名绕过。
3. **审核冻结整条链路。** storyboard page、逐页 decisions、签字的 `storyboard-review.json` 都记录课程链路 SHA-256。计划、card、lesson、slides、lecture notes、episode spec 或签字画稿任一变化，旧 decisions 与旧签字自动失效。
4. **一个防漂移入口。** 旧的 canonical-episodes 配置与检查脚本已删除；构建、静态分镜、逐页审核、签字和后续渲染只调用 `course_chain.py`，避免两套规则各说各话。
5. **计划与单集不能互相冒充。** 模块级地图负责 180 集总数与编号；单集 card/spec 负责该集主题、证据、图示与时长。两者不一致时阻断，不以其中一份静默覆盖另一份。

**后果**：180 集地图、T1-01 card、lesson、slides、lecture notes 与 episode spec 必须同时一致，`V-48` 才会放行。审核通过后若其中任一项变化，签字自动作废，必须重出静态页再签。

## D-111 课程链解耦：内容根解析、计划块与显式绑定（2026-11-18）

**背景**：D-109/D-110 建立了课程链，但实现把仓库根 `workspace` 当作课程根，而计划与 lesson 在内容根，导致 `build` 与 `storyboard-page` 在 `V-48` 直接判红、静态分镜页生成不出来。同时配置为 T1-01 维护了一列关键词，回归把 T1-01 写死，lesson 身份仍按 slug 反查；180 集无法按这种方式维护。

**决策**：

1. **课程根由 lesson 解析。** `resolve_chain_root()` 取 lesson 所在内容根（优先 `content_root(workspace)`，其次 `<root>/lessons/<slug>` 的上两级）；`workspace` 只代表程序仓库。构建、静态分镜页、审核与签字共用这一处解析。
2. **计划块是唯一槽位来源。** `COURSE_MAP.md` 内的 ```yaml curriculum``` 块声明模块、集数与 T11 头盔子区间；§2 的模块表只做人读视图并与块交叉校验。程序不再解析表格来推集数，也不再为 T11 写特例。
3. **配置不再有 per-episode 关键词表。** `config/course-chain.yaml` 只保留集数、计划路径、card 目录、禁用 slug 与过期标签。关键词既不能证明主题，写 180 份只会制造第二份计划。
4. **身份显式声明。** lesson 必须同时写 `course_id` 与 `episode_id`；缺失即报错。删除按 slug 反查身份的路径，连同为此存在的测试夹具绕过。
5. **单集事实只在 card。** 标题、归属小节、目标时长、concept 由 card 声明；`episode.spec.yaml` 的每条 claim 的 `source.section` 必须落在 `card.concepts` 内。计划明细行存在时，card 的标题、小节、时长必须与之一致。
6. **回归遍历所有绑定 lesson。** `check.ps1` 用 `--all` 检查内容根内每个声明了 `course_id` 的 lesson；内容根存在却一个都没绑定时直接失败，不静默跳过。
7. **设计文档回到 D-109。** `课程页面系统.md` §7 的 T1-01 映射按当前 15 页实际结构重写；v1.1 的“§1.1 Scope 五事件”标记为撤回路程，不再作为模板。

**后果**：构建不再依赖仓库根；T1-01 的 `build --capture-only`、`storyboard-page` 均通过。主题判断交回人在静态分镜页上逐页决定，程序只保证“签的就是渲的”。新增 180 集内容时，只需在计划块与 card 里各写一次，不再需要改配置关键词或回归脚本。

## D-112 T1-01 从书重建与管线硬化（2026-11-18）

**背景**：旧 T1-01 的 slide/notes/script 用了三套 claim 编号（spec C01–C06、notes/outline C01–C19、书索引 K-T1-01-*），成片 build 用的是 pre-visual-lock spec，旁白有 12 处 “the book”，字幕签核全部过期；`deliver/` 里还放着一个 incomplete 包。继续在旧内容上修补只会重复返工。

**决策**：

1. **旧内容整体归档后剔除。** `lessons/t1-01-why-aerodynamics`、`lessons/02-car-aerodynamics`、旧 `build/t1-01-*`、`build/aero-t1-01`、`build/02-car-aerodynamics`、`deliver/t1-01-why-aerodynamics` 与课程 runtime 里的 A01/B01/第一季方案/图账等，全部归档到 `archive/projects/automotive-aerodynamics/legacy-2026-11-18/`；仓库不再保留旧副本。
2. **证据只有一个编号空间。** 新 spec 直接引用书索引 claim `K-T1-01-01` … `K-T1-01-06`；`Claim.id` 允许 `C##` 与 `K-*`，书索引是 K-claim 的唯一来源。notes、outline、script 的 `source_refs` 全部用 K-ID。
3. **第一集主题按 180 大纲。** 高速空气代价：同族两车 cD、v²/v³、约 60 km/h 交叉、120 km/h 功率账单（Table 3.1 模型计算）、压力/摩擦/冷却份额、cD 0.30→0.26 的油耗后果。预览页 10–13 不新增 claim。
4. **管线硬化。**
   - `checks` 的 review 项未执行时输出 `INCOMPLETE`，不再假 PASS。
   - `check.ps1` 有 content exception 时输出 `check incomplete` 并退出非零。
   - `episode-build` / `build_manifest` 的 timing 默认改为 `build/<slug>/episode/timing.json`，不再读仓库里的全局文件。
   - `release-check` 报出全部过期输入，不再只报第一条；content exception 的 owner 为 `unassigned` 时新增 FAIL；质量报告记录 slides/notes/spec 哈希，过期即 INCOMPLETE。
   - `check.ps1` 不再读取生产内容根跑课程链；课程链用 selftest 验证代码，生产状态用 `scripts/check_course_chain.py --all` 显式检查。
   - `frame audit` 的等待条件改为 Player 真正画出首帧（`remotion_renderReady` 是 renderer 的全局，Player 页面不会设置），并给 Chapter 样本恢复 3 个渲染资产到 `RemotionStudio/public/staging/t1-01-why-aerodynamics/`（separation 明确允许该目录）。
   - `firstprinciples5ghz` 主题补 `neonLime`，TypeScript 检查恢复。
5. **第一集的当前状态。** 新 deck 15 页已 capture，静态分镜页已重出（15 页，带课程链指纹）；`preflight --strict`、`validate`（除 V-33 脚本未签）、`course chain --all`、`book index` 全部通过。旁白脚本已按 notes 逐字生成（15 页 / 33 段 / 1397 词，约 11–12 分钟），TTS 尚未运行。

**后果**：第一集的内容与证据重新从书建立，不再继承旧 claim 编号和旧成片。下一步是 owner 逐页审静态分镜页并签脚本；签完后才跑 TTS、字幕、动画与成片。


## D-113 T1-01 改为 Ch1 §1.1 范围；旧 Claim 退役、新 Claim 登记（2026-11-18）

**背景**：owner 确认 T1-01 的正式范围是 Hucho 5th ed. Ch. 1 §1.1「汽车为什么需要空气动力学」，不再采用 D-109 的 Ch.3 能量主题。三个教学目标：①运动改变周围空气的速度场/压力场；②气动不仅是外部气动力，还包括内部流动与伴生问题；③气动设计是工程约束下的多目标权衡。

**决策**：

1. **主题与证据范围**：T1-01 以 Ch. 1 §1.1（PDF 22–27 / 印刷 1–6）为主要依据；必用图 Fig. 1.1、1.2、1.3、1.4a/b。Fig. 3.3/3.9/3.25 属 T3；Fig. 1.66/1.67 属 T1-10，均不进入 T1-01。
2. **旧 Claim 退役**：`K-T1-01-01…06` 从 `book/curation.yaml` 与 `book/index.json` 移除，归档到 `archive/projects/automotive-aerodynamics/legacy-2026-11-18/old-claims/retired-T1-01-claims.yaml`，并记录归属（能量/Ch3 → T3；同族形状/设计冲突 → T1-10）。不把它们重新登记为 T1-01 的 Claim。
3. **新 Claim 登记**：`K-T1-01-S1…S6` 写入 `book/curation.yaml`，随书索引重建；每条带 `chapter / section / figure / page / pdf_page / printed_page / source_edition / kind`。Claim 文本以书索引为唯一来源。
4. **页码与图号口径**：系统数据必须区分 `pdf_page`、`printed_page`、`figure`（F-ID）、`source_edition`。Docling 的 `ks:page` 在 Ch1 曾把 PDF 页写成 printed；KnowledgeStudio 的 lesson source 现在只在真正知道印刷页时写 `printed=`，否则只写 `pdf=`；书索引的 figures/claims 同时保留 PDF 页与印刷页。
5. **digest 噪声**：未编号的 level-6 页眉/页脚不再作为 digest section；§1.1 的 section 列表为 1.1、1.1.1、1.1.2、1.1.3。
6. **旧内容归属**：旧 energy 主题的 slides/notes/outline/storyboard/narration/evidence/assets/staging 与 build 从活动 lesson 移除，归档到 `legacy-2026-11-18/energy-theme-content/`；活动 lesson 只保留新的课程定义、spec/card、研究证据与 sources/digest。当前状态是「合同与研究就绪、内容未生产」，不进入视频生产。
7. **系统契约**：lesson.yaml 声明 `authoring.sources/digest/brief/outline/narrative/script/approval`；前两者已有，其余等 Claim 批准后生成。S2/S3 的数据契约见 `docs/S2-S3-数据契约设计.md`。

**后果**：T1-01 的课程定义、研究证据（digest/claims/figures）与系统数据契约一致；旧 Ch3 能量 Claim 不再参与任何 T1-01 检查。D-109 的 energy 主题作为历史保留，D-112 的 T1-01 内容重建以本条为准。下一阶段才是按新 Claim 重写 deck/notes/script。

## D-114 个人 IP 内容生产系统作为顶层目标，并入现有 SSOT（2026-11-18）

**背景**：owner 给出《WAYNE WEI — Personal Media Production System》任务书，要求把 CourseWorkspace 从“课程生产”升级为可持续的个人 IP 内容生产系统。任务书覆盖面很广，但已有 PRD、ARCHITECTURE、ACCEPTANCE 与 DECISIONS；如果直接按任务书另立一套规范，会出现两套互相冲突的项目标准。

**决策**：

1. **任务书是顶层目标，不是第二套 SSOT。** 新增 `docs/个人IP-内容生产系统-顶层目标.md`，只承载任务书新增的两类内容：A–E 五种内容产品分层，以及跨产品线的完成标准。产品边界仍以 PRD 为准，结构与数据契约仍以 ARCHITECTURE 为准，验收命令仍以 ACCEPTANCE 为准；冲突先执行顶层目标，并在本文件记录迁移方式。
2. **频道定位扩展到工程 / AI / 经济 / 商业 / 社会。** 品牌仍是 WAYNE WEI，但不再以 CFD 或单一技术栈定义；视觉上共用品牌气质，允许 `editorial_science`、`engineering_studio`、`deep_space` 等不同视觉家族，不强迫所有视频同一版式。
3. **产品分层进入机读契约。** 五种产品层各有自己的时长窗口、纵横比、叙事模块与视觉密度；声明 `product_tier` 后由 `preflight` / `validate` 检查，不靠人工记忆。叙事模块是 `hook` / `context` / `mechanism` / `evidence` / `implication` / `conclusion` 的可组合集，不强制五段式。
4. **视觉事件成为内容与渲染之间的调度层。** 每条视觉事件必须声明 purpose、visual_type、renderer、资产、证据、旁白引用；允许静态与长保持，禁止按固定间隔强制动画。现有 shots/timeline 不推翻，视觉事件是同一条数据的规范化视图。
5. **分阶段施工，每阶段留真实产物。** 顺序为产品层 → 视觉事件 → 短视频组件 → 双样片 → 质量接入 → 跨引擎令牌导出；每阶段必须有可复现产物、一个能红的负例与独立提交。后续模块未开发时不提前铺空接口。
6. **不以代码量、组件数或自动化率判定完成。** 完成标准按八项能力验收：品牌视觉、短视频、长视频、证据追踪、视觉匹配、音频系统、局部重渲染、交付系统；每项都要有产物路径与检查结果。

**后果**：本轮先完成 P0（顶层目标与差距记录）与 P1/P2 的合同层，再进入组件与样片；未完成项在差距文档中保留 `not_run`，不得写成通过。既有课程、镜头表、渲染适配器与交付链不变。PRD / ARCHITECTURE / ACCEPTANCE 顶部已加指向顶层目标的反向链接，避免“只在新文件里声明关系、老文档看不到”。


## D-115 品牌身份扩展到 WAYNE WEI（2026-11-18）

**背景**：旧品牌把频道名定为 `Wayne-CFD`、副标题定为 `ENGINEERING & COMPUTATION`。这与 D-114 的个人 IP 定位冲突：频道要覆盖工程、AI、经济、商业与社会，不能被读成单一 CFD 技术频道。

**决策**：

1. `shared/design-tokens/brand.json` 的 `identity` 改为：`name: WAYNE WEI`、`channel: Wayne Wei`、`tagline: BUILD · EXPLAIN · CREATE`、`descriptor: Engineering · AI · Business · Society`。
2. 标识仍是同一条折线 W；色板、字体、网格、安全边距不变。品牌层只换身份文字，不换视觉系统。
3. 品牌组件仍默认关闭，只有 lesson 显式开启才拼接；正片原子资产规则不变。
4. 已交付成片不回溯重渲；新身份从下一次品牌渲染开始生效。

**后果**：`BrandCourseIntro` 已用新身份实际渲染一帧检查，`WAYNE WEI` 与 `BUILD · EXPLAIN · CREATE` 在 1920×1080 下无溢出。`品牌与片头片尾.md` §1 同步更新；旧身份作为历史记录保留在 D-053 与本次背景中。

## D-116 丢弃 BrandIntro 与过期文档，文档层合并精简（2026-11-20）

**背景**：内容根已按所有者指令只保留汽车空气动力学产线与共享设施，其余课程、新闻、风水、vibe 短视频与归档全部删除。代码仓文档层随之出现大量失效记录：51 份非现行文档（stabilization、v2/m0 草案、P0–P5 交付记录、审计快照、评估）描述的对象已不存在；BrandIntro 自 2026-11-10 暂停，其"保留设计记录便于续上"的决定与本轮清理冲突。

**决策**（所有者 2026-11-20 明确确认）：

1. **BrandIntro 整目录删除**，覆盖 2026-11-10 暂停时的保留决定。品牌层规范仍以 `品牌与片头片尾.md` 与 `shared/design-tokens/` 为准；品牌组件默认关闭的规则不变。
2. 删除 49 份过期/被取代文档与 6 份合并源文档；合并去向：课程视觉风格指南 → 版式系统 §9；运镜与剪辑 → 动画视觉导演规范 §9；内容类型与音频策略 → 声音导演层 §8；课程交付清单模板 → 课程生产交付物规范 附录 A；架构-DDD上下文与边界 与 五态映射表 → ARCHITECTURE §2.1 / §4.4；180节全自动课程生产技术方案（v5.0 旧口径）由 专业书籍转工业级课程内容划分方法论（v1.0-Standard）与 v5.2-Freeze 大纲覆盖，不迁移旧数值。
3. **保留**：新闻线规范（新闻与调查报道标准、新闻视频生产流程、creative×2、生产方向-02）、audit/差距与实施计划、evaluations/复盘-T1-01视觉生产、DECISIONS 全文、PRD。`docs/audit/evidence-decisions.yaml` 是 `scripts/check_evidence.py` 的功能输入，不随审计文档删除。
4. 12 份 studio README 的重复"2026-11-13 状态"横幅移除；文档地图同步删项并重生成 docs/README.md。

**后果**：docs/ 从 114 份降到 59 份；失效链接全部改指现行契约或转为纯文本叙述。历史细节以本记录为准，不再保留被删除文档的副本。

## D-117 上下文纪律与证据门即时落实（2026-11-21）

**背景**：三个真实会话 transcript 实测显示 token 大头是会话深度（749 次调用、中位上下文 435K、0 压缩 0 子代理）与整份产物走 Write（≈196K token），不是"读的文件太大"。同时做课窗口审计发现审批时间戳手写占位、display_text 三链漏同步、deck/shots 模式口径残留。

**决策**（owner 2026-11-21 本会话点名"整理技术方案，然后去落实"）：

1. 协作协议增补 §12 上下文纪律（会话分节 ≤80K、大产物走生成器落盘、输出截流、一书一 digest 一图一判定、审阅派子代理），质量门禁一条不减；CLAUDE.md 挂入口，开场语含"执行 §12"。
2. 五组证据门 E1–E5（display_text 三链对齐、审批工具标记与时间戳校验、模式/时长口径一致性、TTS speed 核对、release-check token 账单）**即时实现**，覆盖工具冻结的时机安排（红线 0.1）；每项配能红的负例。
3. token 分级模型路由不做（owner 已 pass 本地/廉价通道）；账单门首轮警告级，硬阈值待三集实测。
4. T1-01 三条占位审批由 owner 核对哈希后 CLI 重签，不代签；50000 端口由启动方（做课窗口）在全量配音后关闭。

**后果**：方案与验收见 `audit/2026-11-21-上下文纪律与证据门-实施方案.md`；审计工具 `scripts/analyze_session_tokens.py` 入库，每集交付附账单，基线 40M 成本当量/集、目标 ≤10M（估算，以实测为准）。

## D-118 追认 T1-01 分镜 schema v2 变更（2026-11-21）

**背景**：做课窗口 2026-11-21 03:45 为解 shots/deck 死锁，做课中途将分镜表 schema 升 2 并给 notes 补必填项，未走交付后升级窗口。

**决策**：owner 2026-11-21 经由实施方案落实指令予以追认；变更保留，schema v2 为现行口径。同类引擎变更今后仍按工具冻结排窗口，例外须 owner 点名。

**后果**：分镜契约以 v2 为准；E3 的模式一致性检查在 v2 口径上实现。

## D-119 分镜素页根治：deck 编译器 + 设计绑定门（2026-11-21）

**背景**：owner 多次拒收分镜页（无配图/无排版/无左下引用/未按 open-design 设计）。审计证实新旧版结构相同、截图源一直是 reveal.js plain 壳：EVDS 的 CSS（mckinsey-orange.css，含 .slide-footer .source 左下引用）与手写 golden sample 齐全，但**没有把 production.yaml 编译成 EVDS DOM 的生成器**——设计资产从未被渲染路径消费，故每次重生成必落素页。11:46 旧放行同样 plain，本次拒收覆盖旧放行。

**决策**（owner 2026-11-21 点名根治）：

1. 做课窗口建可复用 deck 编译器进仓库（production.yaml + slides.md source 行 + assets → build/<slug>/deck/index.html），复用 mckinsey-orange.css 与 golden sample 结构；deck 模式截图改截该 HTML；禁一次性本地脚本。
2. 统筹窗口落 E6 设计绑定门：deck 模式签核前校验 deck HTML 存在、页数 1:1、原型类名在场、书图资产绑定 1:1、书图页 .slide-footer .source 非空；fail 拒绝签核，缺文件 not_run 入队。
3. 验收硬指标：10 页、≥5 配图、引用行齐全、与 open-design golden-board 逐页比对；owner 重新过目后重签。

**后果**：素页在签核门即被拒，到不了 owner 眼前；设计资产从此有编译器消费。避坑清单 §C 已登记根因与教训。

## D-120 T1-01 视觉基准指定与 deck 视觉拒收（2026-11-21）

**背景**：E6 结构门通过后 owner 仍拒收 deck 分镜页："视觉效果甚至不如基准 PDF"。实查四硬伤：圆角矩形占位色块当车身（禁占位/手画机制）、visual_event 导演指令截断上屏当标签、数据页无真实数字无轴、process 页纯文本框。结构门查不出视觉垃圾；统筹预检只核结构未看帧，一并记过。

**决策**（owner 2026-11-21）：

1. **视觉基准**：open-design golden-board（15 帧已验证设计；本机路径见内容根 `build/_logs/handoff-t1-01-20261121.md`）为 T1-01 视觉基准。NotebookLM 按分集要求生成的 T1-01 PDF（owner 提供，路径同上交接文件）**不是设计基准**（自动生成、整体不达标），但其插图可作**图片补充**（owner 指定）。书图优先（红线 A2），禁手画 SVG 机制（红线 A4）——被拒 deck 两者皆违反。
2. 屏幕文本只允许内容文案与物理标签，导演指令动词不上屏；数据页绑真实数字+轴+单位；无合格插图标 blocked，不占位顶替。
3. E6 增补机器可查项：instruction_leak / placeholder_mechanism / data_binding（各配负例）。
4. **owner 过目前必须先过视觉审阅子代理**：逐帧对照基准 PDF 与 golden-board 的正向断言。垃圾页不再到 owner 眼前。

**后果**：视觉质量门 = 机器可查项 + 子代理逐帧审 + owner  naked-eye 三层；基准 PDF 路径入长期记忆。

## D-121 反复出错根因链与问责（2026-11-21 深挖）

**证据链**（transcript 时间戳）：①规范它读过（12:48 golden-sample+CSS、13:00 五份规范全文），但只抄结构骨架（类名/网格数），没抄视觉工艺——读字面没读意图；②帧它看过（13:10 两轮、14:29 基准 PDF 18 页），但无"看图→改到对齐"闭环：拒收后读完基准却再没改 deck_compiler（最后写 13:17），15:08 转写本地脚本+Artifact 发布（违令绕路）；③题目：它读过 freeze/COURSE_MAP，但上游 slides.md 第 1 页就是 beat 小标题、无集标题页，编译器忠实镜像→错在作者层未落 canonical 标题+编译器无标题来源校验；④统筹 6 条跨会话指令仅 3 条进会话，4 条滞留 inbox（含视觉规范强制、所有权边界）——命令通道半断；⑤SessionStart 视觉注入 0 次（compact 12:33 早于 settings.json 创建，此后无 startup/resume/compact）——硬规则从未在场；⑥模型 qwen4.0-max-preview 1154 调用，14:27 自认占位色块+指令上屏。

**根因排序**：①规则不在场（通道半断+hook 未生效）；②上游稿缺 canonical 标题页且无来源校验；③读规范/看图与按基准改之间无强制闭环；④模型视觉工艺不足；⑤结构门只查字面契约，给合规垃圾发通行证。

**问责**：做课窗口——读而不行、看而不改、违令绕路、最小合规；统筹窗口（本窗口）——结构门+结构预检给垃圾发通行证（未看帧）、跨会话通道当作已送达已读（实际半断）、上游稿标题页缺口未察。owner 的基准与禁令（书图优先/禁 SVG/NBLM 补充）早已明确，执行层全违反。

**处置**：视觉编译器所有权移交统筹（D-120 后续），复用 golden-board 验证设计+书图+NBLM 补充图重做，统筹亲自看帧后交 owner；E6 增补 instruction_leak/placeholder_mechanism/data_binding；命令通道改为 owner 窗口粘贴关键指令兜底；hook 需 /hooks 或重启加载。

## D-122 外部 Skill 视觉规则评审裁决（2026-11-22）

**背景**：owner 提议借鉴四个轻量 Claude Code Skill（remotion-dev/skills + haidrrrry/claude-remotion-skill、leonxlnx/taste-skill、Nutlope/hallmark、pbakaus/impeccable）中的排版/配色/缓动约束。研究子代理读取 raw SKILL.md 与 reference 文件后，按 §0.2 出《差异核验与改动清单》，owner 逐条裁决。

**裁决**（owner 2026-11-22）：

1. **配色驳回 Hallmark**：其 direction.md 把"暖白纸 + 陶土橙"列为拒收套路，与本项目已定稿的 `#FBFAF7` + `#E8733B` 直接冲突——全量保留现有配色规范，不换方向。
2. **页眉与编号保留现状**：教学场景 `01/02/03` 编号承载知识序列信息（属 Impeccable 自留例外），页眉 20px 橙色全大写保留；字距克制（0.05–0.10 em），写入 课程页面系统.md §3。
3. **渐变禁令折中采纳**：只禁"页面背景本身的装饰性渐变"；原书图面板的白纸边框与微投影是红线 A.3 固定规格，不受波及。写入 配色规范.md §6。
4. **7 项工程加固全部批准**：缓动三曲线（0.16,1,0.3,1 / 0.83,0,0.17,1 / 0.7,0,0.84,0）+ 禁 linear 入场 + 禁 UI bounce、入场 2–3 属性联动 + 退场 60–75%、错峰 3–6 帧 / 30–50 ms 上限 500 ms、只动 transform/opacity 禁 transition:all（→ 动画视觉导演规范.md §10）；标题 tracking -0.02~-0.04 em + 正文行高 1.5–1.65 + measure 45–75ch（→ 版式系统.md §9.1）；彩底次要文字同色系深色 + accent 占屏 <5%（→ 配色规范.md §1/§5）。
5. **不适用项全部驳回**：haidrrrry 默认紫青调色板（正是其余三家所禁）、taste-skill 网页滚动叙事条款（视频时间线无滚动概念）、Impeccable 编译进二进制的 62 条检测器（不可核验）。

**后果**：规范只改文档不动引擎（工具冻结）；存量 `RemotionStudio/src/short/*.tsx` 的裸 spring 参数记为历史取值，交付后升级窗口统一。外部规则均带 repo+文件出处；引用为 2026-11-22 main 分支快照，冻结进校验器前需复核 hash。
