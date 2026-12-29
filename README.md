# CourseWorkspace 课程生产工作区

工程回归从仓库根运行 `python -B -X utf8 scripts/review_tests.py`。各项目使用自己的虚拟环境。见[审查结果与后续验收计划](docs/scene-production-guards.md)。

[本地模型、架构改动与后续开发计划（2026-12-29）](docs/local-ai-architecture-handoff.md)

[共享运行环境、场景数据与推镜检查](docs/scene-production-guards.md)

**[工程维护与生产边界](docs/pipeline-entry.md#工业化交付计划)** · [目录归属与恢复](docs/workspace-slimming.md) · [可选风格库](#动画风格库)

日常工程检查在仓库根运行。迁移或依赖变更时另跑 `pipeline doctor` 和完整的 `pipeline check`。单集按项目交接和原有验收流程执行。

```powershell
.\CourseControl\.venv\Scripts\course-control.exe pipeline check --core
```

三个系列的 `<series>` 取自内容根 `projects/<series>/project.yaml` 的 `project.id`。分集源文件在 `lessons/<slug>/`，过程文件在 `build/<series>/<slug>/`，交付在 `deliver/<series>/<slug>/`。从仓库根运行 `python -B scripts/series_catalog.py` 刷新导航。


> **2026-12-10 状态**：7 套 Python 单元测试共 1,391 用例（含 `CourseControl`、`ModelingStudio`、`ContentQA`、`ManimSandbox`、`KnowledgeStudio`、`ReviewRunner`、`shared/ai_runtime`）+ Remotion/Motion TypeScript 类型检查与 `short-timing` 单测；`check_docs.py`、`check_paths.py`、`theme-check`、`separation` 全部纳入回归基线。仓库是**平台管线**；课程的计划、卡片、Claim 索引、声线与禁用词在内容根的 `projects/<course_id>/project.yaml`（ProjectSpec `production.course`），课程链先读它。生产检查（`release-check`、`release-approve`、`package`、`package-verify`）必须显式指定生产内容根。
把人工撰写的课程内容转换成带动画与三维场景的成片视频，并在每一步留下可核验的证据。

- **工程维护**：[流水线与迁移](docs/pipeline-entry.md) · [外部候选库](integrations/README.md) · [清理与恢复](docs/workspace-slimming.md)
- **文档索引**：[docs/README.md](docs/README.md)
- **唯一产品基线**：[docs/PRD.md](docs/PRD.md)
- **架构与契约**：[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- **验收与命令**：[docs/ACCEPTANCE.md](docs/ACCEPTANCE.md)
- **决策记录**：[docs/DECISIONS.md](docs/DECISIONS.md)
- **需求映射**：[docs/TRACEABILITY.md](docs/TRACEABILITY.md)
- **Claude Code 入口**：[CLAUDE.md](CLAUDE.md)
- **CI**：[Windows 回归](.github/workflows/check.yml)，运行 7 套 Python 单测、Node 类型检查与单测、文档/路径/主题一致性检查
- **质量基准**：[docs/知识视频质量基准.md](docs/知识视频质量基准.md)
- **资料采集**：[docs/资料采集与预处理.md](docs/资料采集与预处理.md)

## 动画风格库

**离线风格中心**　双击本机 `runtime/integration-checks/style-center/index.html`。首次使用或更新固定快照后，在仓库根执行下方命令。生成器只读已安装的元数据，不执行上游演示。缺少快照时先看[接入说明](integrations/README.md)。

```powershell
.\CourseControl\.venv\Scripts\python.exe -B -X utf8 integrations/style_center.py
node RemotionStudio/tests/style-center.cjs
```

按题材、画幅、关键词与预览状态筛选，选两项加入对照。展开评审记录，写下正反例、时码与退回原因，关闭前导出 JSON。清单导出当前筛选结果，评审导出选中项与意见。色带来自配色元数据，只有核对过文件摘要的本地样片可以播放。目录不修改审批状态。

[打开在线画廊](https://doorlessai.github.io/explainer-video/)挑选风格。项目固定版本收录 133 个候选模板，线上目录可能有更新。复制本地列表第一列的风格 ID，替换下方示例中的 `inflation-basket-shrink`。

在项目根目录打开 PowerShell，运行以下命令。首次使用请先按[接入说明](integrations/README.md)准备本地依赖。

```powershell
$cc = '.\CourseControl\.venv\Scripts\course-control.exe'
$styles = & $cc external catalog explainer-video
$styles                              # 查看全部风格
$styles | Select-String 'finance|map|inflation'  # 按关键词筛选
& $cc external preview inflation-basket-shrink
```

打开命令输出目录中的 `check.mp4` 查看 1 秒、12 帧的技术样片。预览不会修改课程或批准模板进入生产。正式使用前请按[项目评审流程](docs/economic-style-review.md)复核。

## 课程与项目材料

经济史纪录片跨窗口接手时，先运行 `python -B -X utf8 scripts/documentary_handoff.py economic-stories brief`。将 `brief` 换成 `status` 读取机器可用状态，换成 `check` 运行离线管线自检。其他目录调用时用脚本绝对路径。无本机工具的窗口只接收经授权的交接文本与任务输入。执行和验收留在工作区。

课程正文、系列方案、教材映射、讲稿与素材都在**内容根**（`<内容根>/lessons/`、`<内容根>/projects/`），不进仓库；结构、命名与备份约定见内容根自己的 README。远程仓库只保留生产系统、契约、夹具与规范。

## 仓库范围（远程 vs 本地）

远程仓库（`git@github.com:<OWNER>/CourseWorkspace.git`）**只包含项目开发工作流**：代码、契约、Schema、夹具、脚本、文档与测试。

| 内容 | 是否进远程 | 说明 |
| --- | --- | --- |
| `CourseControl/`、`MotionStudio/`、`ManimSandbox/`、`BlenderStudio/`、`RemotionStudio/` | 是 | 工作流与渲染入口 |
| `ModelingStudio/`、`ContentQA/`、`KnowledgeStudio/`、`shared/` | 是 | 内部能力、会话录制与运行时 |
| `CodeVideoStudio/` | 是 | Code2Video Skill（Apache 2.0）与镜头 POC；不含 27B 权重 |
| `scripts/`、`config/*.example.yaml`、`docs/` | 是 | 入口、模板与指导 |
| `<内容根>/lessons/` 真实课程 | **否** | 本地内容，不入仓库；内容根由 `config/local-paths.yaml` 指定 |
| `<内容根>/build/`、`deliver/`、`runtime/`、`knowledge/`；`ModelingStudio/workspace/` | 否 | 临时构建、最终交付、运行态与本地资料；`deliver/` 不随 `build/` 清理 |
| 模型权重、视频、音频、`*.blend1` | 否 | 大文件与媒体 |
| `config/tools.yaml`、`config/local-paths.yaml`、`config/content-qa.yaml`、`ModelingStudio/config/workflow.yaml` | 否 | 本机路径与凭据 |

克隆后是一个**没有课程内容**的工作流仓库：先按 [仓库与项目边界](docs/仓库与项目边界.md) 在本地建立内容根，再从 `config/*.example.yaml` 复制所需配置，填写本机路径。

课程内容不在仓库里：`lessons/`、`build/`、`deliver/`、`runtime/`、`knowledge/` 与 `engines/` 都相对**内容根**（见 `config/local-paths.yaml` 的 `content_root`，默认等于工作区；`course-control content-root` 可查询）。2026-11-12 起本机内容根在工作区外，仓库只剩程序、共用模块与夹具。下文路径除特别说明外都相对内容根。

### 双根物理隔离与实时直通架构 (Dual-Root Physical Separation)

为杜绝几十 GB 视频/音频/教材误推 GitHub，同时保证在 IDE 和 AI Agent 中能毫秒级实时浏览、对齐和读写实际课程，系统采用双根直通架构：

```mermaid
flowchart TD
    subgraph Repo["开发管线仓 (CourseWorkspace - 进 GitHub)"]
        CLI["统一生产与运维 CLI<br><b>scripts/course_pipeline.py</b>"]
        CC["课程控制核心引擎<br><b>CourseControl/</b>"]
        ENGINES["视听渲染引擎<br><b>Remotion / Manim / Blender / Reveal</b>"]
        CFG["路径与契约配置<br><b>config/*.yaml</b>"]
        JUNCTION["Windows 目录联接<br><b>content_data/ (mklink /J)</b>"]
    end

    subgraph ContentRoot["物理内容与产物根 (CourseContent - 本地独立/冷备/Git忽略)"]
        P1["<b>projects/</b><br>学科合同 project.yaml (目标集数/时长区间)"]
        P2["<b>runtime/</b><br>课程总图 COURSE_MAP.md / 卡片集 episodes/"]
        P3["<b>lessons/</b><br>单集正文 slides.md / 逐字稿 / 分镜 storyboard.yaml"]
        P4["<b>knowledge/ & audio/</b><br>Docling 教材知识库 / 声线 Bible / 读音词典"]
        P5["<b>build/</b><br>过程帧与历史制作源文件（禁止整体清理）"]
        P6["<b>deliver/</b><br>4K 成片 / 双语母带 / 最终课件包 (永久归档)"]
    end

    CLI --> CFG
    CLI --> CC
    CC --> ENGINES
    JUNCTION === ContentRoot
    CLI -->|"透明读写"| JUNCTION
    ENGINES -->|"资产消费与输出"| JUNCTION
```

#### 极速上手常用命令：
```powershell
# 1. 只读检查路径、目录联接、大纲与卡片、Git 已跟踪和未忽略的文件
python scripts/course_pipeline.py status
# 按需递归统计内容根 build 和 deliver 体积，统计结果包含受保护原件
python scripts/course_pipeline.py status --footprint

# 2. 仅在获准同步全部模块时执行，会写入课程卡
python scripts/course_pipeline.py --course automotive-aerodynamics sync --all

# 3. 预览三个缓存目录，去掉 --dry-run 才实际清理
python scripts/course_pipeline.py clean-build --dry-run
```

**历史兼容区，禁止清理**。汽车气动早期 POC 和 T0 至 T2-19 的 `build/<series>/<slug>/` 含制作源文件，禁止迁移、覆盖或按缓存删除。仅 `_engine-cache/`、`_logs/`、`_shared/tmp/` 属于 clean-build 白名单。T3-01 起制作输入存入内容根 `lessons/<slug>/`，单集缓存可重建，终稿在 `deliver/<series>/<slug>/`。

## T3+ 默认母版

**汽车空气动力学全系列** 从 T3-02 起，开工先读内容根 `projects/automotive-aerodynamics/project.yaml` 的 `production.course.production_reference` 和同目录《后续正课制作基准》。教学与验收对照 2026-12-14 确认的 T3-01 正课 `final-v2`。按本集课程卡重新确定核心问题、证据和时长。其他书籍拆解课程可直接参考内容根 `templates/render-standard/书籍拆解课程制作指南.md`，详见[课程项目合同](docs/课程开发管线-分层架构.md)。

建课时 `course-reference.json` 记录本集课程卡、项目指南和已验收版本。预检与放行会核对这些输入。若变更，先对照差异修订本集方案，经复核后按新卡重新生成绑定、重做预检。禁止删除绑定、手改摘要或复用别集的检查结果。未接入本集渲染组件的骨架不能交付。

从课程卡创建新课前，可运行 `python scripts/course_pipeline.py init-lesson T3-02 --dry-run` 查看目标路径。去掉 `--dry-run` 后，脚本校验内容根下 `templates/default-course.json` 指向的 V2 快照，复制课程配置、合成约束、版式与基线。已有目录禁止覆盖。其他课程用 `--course <course-id>` 放在子命令前。

新课沿用 `analysis_light`、`wayne-en-v1` 和终稿合成层独占的底部 160 px。每集单独准备事实表和 Python 计算、复核模块，渲染读 `computed_data.json`。T3-01 正课入口在内容根 `lessons/t3-01-longitudinal-resistance/rebuild_course.py`，在本仓库根目录执行。正课声明 `build.variant: course`，缓存与旧样片隔离。

### 合成渲染前

新课初始化同时复制合成前检查说明和 `preflight.json`，汽车课还复制 `symbols.json`。按课程卡填写目标、动作和预期图示，接入实际组件抽帧。空表不能通过。T3-01 的参考流程在工作区根目录运行。

```powershell
$contentRoot = python scripts/resolve_paths.py --content-root
$lesson = "$contentRoot/lessons/t3-01-longitudinal-resistance"
python -B "$lesson/rebuild_course.py" --preflight
# 审看 build/<series>/<slug>/course/quality/preflight.html 和 preflight.json 后执行下一条
python -B "$lesson/rebuild_course.py" --render-checked
```

先静音逐镜看因果、读图路径和显影顺序，再听数字与单位，检查双语同屏。预检失败或输入摘要变化会阻止渲染。预检不会代替成片解码和人工签核。

## 管线分层（2026-11-18）

```text
上游资料层   Docling Bridge output/<source_id>/ → KnowledgeStudio knowledge/<source_id>/
平台管线层   本仓库：CourseControl / KnowledgeStudio / 渲染器 / shared schema / docs
课程项目层   <内容根>/projects/<course_id>/project.yaml（ProjectSpec production.course）
单集层       <内容根>/episodes/<ID>/card.yaml + <内容根>/lessons/<slug>/
产物层       <内容根>/build/<series>/<slug>/ + <内容根>/deliver/<series>/<slug>/
```

- 一个仓库服务多门学科；课程规模、计划、card 目录、Claim 索引、声线、禁用词都写在课程项目里，不写进仓库。
- `config/course-chain.yaml` 只保留 legacy/测试回退；真实课程由 `project.yaml` 提供合同。
- 课程链：`python scripts/check_course_chain.py --content-root <内容根> --all` 遍历所有声明 `course_id` 的 lesson。
- 教材来源：Docling `to-knowledge` → `knowledge-studio retrieve --pages N-M --full-pages --register` → `course-control digest`；短资料可用 `to-lesson --register --digest`。
- 分层、命名与新课接入的完整说明：[docs/课程开发管线-分层架构.md](docs/课程开发管线-分层架构.md)。

## 生产闭环

```text
lessons/<slug>/                        课程契约：slides.md、lecture_notes.md、lesson.yaml、storyboard.yaml
        │
        ▼
CourseControl validate                 契约与路径检查（V-01~V-09）
        │
        ├─ capture_slides    → build/<series>/<slug>/slides/           Reveal 逐页截图 + manifest
        ├─ render:*          → build/<series>/<slug>/animation|blender  动画与三维成片
        ├─ render:code_video → build/<series>/<slug>/animation/<project>.mp4  Code2Video 镜头
        ▼
collect                                → build/<series>/<slug>/shots.json
        │
        ▼
compose（staging + Remotion）           → build/<series>/<slug>/final/course-video.mp4
        │
        ▼
verify                                 → build/<series>/<slug>/final/build-report.json（V-10~V-22）
        │
        ▼
package                                → deliver/<series>/<slug>/（唯一最终交付包）
```

Motion Canvas 已是自动节点：`MotionStudio/scripts/render-headless.mjs` 通过 core `Renderer`、帧接收器和 ffmpeg 直接产出 `build/<series>/<slug>/animation/<scene-stem>.mp4`；adapter 重试并 ffprobe，失败即 `fail`，不写 `skipped`。


## V2 契约与质量闭环（2026-11-13）

在不改变 `build` 默认路径的前提下，新增了一组增量契约与命令：

| 能力 | 命令 | 产物 |
| --- | --- | --- |
| 项目定义 | `project-validate` / `project-show` | `projects/<id>/project.yaml`；存量课由 `lesson.yaml` 合成 |
| 制品索引 | `artifact-index` | `<内容根>/runtime/artifacts/<id>/registry.json` |
| 运行记录 | `run-start` / `run-status` | `<内容根>/runtime/runs/<run-id>/run.json` |
| 缺陷与修复计划 | `quality-diagnose` / `quality-repair-plan` | `build/<series>/<slug>/quality/defects.json`、`repair-plan.json` |
| 回归与证书 | `quality-regression` / `quality-certificate` | `regression.json`、`certificate.json` |
| 知识概念层 | `knowledge-studio knowledge-ir-validate` / `curriculum-validate` | `knowledge-ir`、`curriculum` 契约 |

这些命令当前不被构建流水线默认调用；契约定义由 `CourseControl` / `KnowledgeStudio` 模型导出至 `shared/schemas/`。

## 内容形态与音频

- **科普视频**（单篇论文讲解、技术拆解）：允许低音量 BGM；默认 Serenity / Schubert，高潮段可短暂使用 We Never；
- **正式课程**（书章节、MIT/Stanford/高校或机构课程解读、二次录制）：不使用 BGM，旁白 + 静默为准；
- **新闻/资讯**：按 D-096/D-097 不再一刀切禁用 BGM，遵循声音导演层按集配置。

详见 [声音导演层 §8](docs/声音导演层.md)；曲目、许可与试听见 [音乐资产盘点](docs/音乐资产盘点.md)。

**语言**：所有视频英文画面与旁白；字幕英文在上、中文在下。中文只做字幕与文章版本，默认不做中文配音（D-084）。

## 工程分工

| 目录 | 职责 | 产物 | 是否主流程 |
| --- | --- | --- | --- |
| `<内容根>/lessons/` | 课程唯一入口 | 双文件内容 + 契约 | 是 |
| `CourseControl/` | 校验、调度、收集、报告；含 `director/` 与 `producer/` | `shots.json`、`build-report.json`、导演计划、制片清单、`deliver/<series>/<slug>/` 交付包 | 是 |
| CourseControl 课件编译器 | 编译课件并交给 RemotionStudio 截图 | `build/<series>/<slug>/deck/` 与 `slides/` | 是 |
| `MotionStudio/` | 结构动画（无头自动导出） | `animation/<stem>.mp4` | 是 |
| `ManimSandbox/` | 数学动画备选 | `animation/*.mp4` | 否 |
| `CodeVideoStudio/` | Code2Video Skill：动效/HTML/SVG 镜头 | `animation/<project>.mp4` + `VERIFY.md` | 是（镜头级） |
| `BlenderStudio/` | 课程渲染任务（v1）+ 场景系统（v2） | `blender/*.png|mp4|blend` | 是（可选引擎） |
| `RemotionStudio/` | 截图、staging、合成 | `build/<series>/<slug>/final/course-video.mp4`（临时）+ `deliver/<series>/<slug>/`（交付包） | 是 |
| `ModelingStudio/` | 图片 → Blender 模型 | `workspace/jobs/<job>/` | 否（内部能力） |
| `ContentQA/` | 内容审查（默认 Claude Code，API 可选） | `build/<series>/<slug>/review/` | 否（内部能力） |
| `KnowledgeStudio/` | 教材拆页、目录校准、按页检索与引用 | `knowledge/` 与 Docling 资料区（本地，不入库） | 否（内部能力） |
| `ReviewRunner/` | 独立代码与内容复核执行器（支持跨模型审查） | 复核报告 | 否（内部能力） |
| `shared/ai_runtime/` | 跨进程锁、服务生命周期、任务记录、上下文预算 | `runtime/` | 支撑 |
| `shared/scene_expr/` | 受限表达式：AST 白名单 + 解释器 | — | 支撑 |
| `shared/schemas/` | JSON Schema | — | 支撑 |
| `config/`、`scripts/` | 本机配置与工作区入口 | — | 支撑 |
| `docs/` | 权威文档；`<内容根>/archive/` 为历史 | — | — |

## 快速开始

> **开发回归 vs 生产检查**：Windows CI 在干净检出中运行六套单测和文档检查。`release-check`、`release-approve`、`package`、`package-verify` 是生产命令，必须显式指定生产内容根（`COURSEWORKSPACE_CONTENT_ROOT` 或 `config/local-paths.yaml`），dev 模式直接拒绝。

本地预览与课件截图使用下面的 CourseControl 入口。

```powershell
uv sync --locked --project CourseControl
uv run --locked --project CourseControl python scripts/check_docs.py

# 只校验课程契约
uv run --project CourseControl course-control validate --lesson <slug>
uv run --project CourseControl course-control render project --lesson <slug> --mode preview
uv run --project CourseControl course-control release-check --lesson <slug>
uv run --project CourseControl course-control director-plan --lesson <slug>
uv run --project CourseControl course-control producer-run --lesson <slug>
uv run --project CourseControl course-control producer-rebuild --lesson <slug>
uv run --project CourseControl course-control audio-plan --lesson <slug>
uv run --project CourseControl course-control layout-templates
uv run --project CourseControl course-control layout-validate --template process_flow
uv run --project CourseControl course-control simulation-run `
  --spec BlenderStudio/scenes/primer-poc/simulation.spec.json `
  --out build/primer-poc/simulation.json

# 配置解析 / 恢复 / 统计 / 字幕 QC / 交付包
uv run --project CourseControl course-control config-resolve --lesson <slug>
uv run --project CourseControl course-control build --lesson <slug> --resume
uv run --project CourseControl course-control stats --lesson <slug>
uv run --project CourseControl course-control subtitles-qc --lesson <slug>
uv run --project CourseControl course-control package --lesson <slug>
uv run --project CourseControl course-control package-verify --package deliver/<series>/<slug>

# 编译课件，随后截图
uv run --project CourseControl course-control deck-compile --lesson <slug>
uv run --project CourseControl course-control build --lesson <slug> --capture-only

# Manim 基线（E5 FFT / E6 Transformer）
uv run --project ManimSandbox manim render -r 1920,1080 --fps 30 `
  --media_dir build/manim-fft/media ManimSandbox/02-fft-baseline/fft_baseline.py FFTBaseline
uv run --project ManimSandbox manim render -r 1920,1080 --fps 30 `
  --media_dir build/manim-transformer/explainer/media ManimSandbox/04-transformer-explainer/transformer_explainer.py TokensScene

# 三维场景任务契约校验（IR v2）
uv run --project CourseControl course-control scene-validate `
  --task BlenderStudio/tasks/scene-system/demo-scene.json

# 本地自动建模
uv run --project ModelingStudio modeling-studio run --image tests/fixtures/sample-assembly.png

# 内容审查（默认 Claude Code；不可用或 API 无凭据时 blocked，退出码 3）
uv run --project ContentQA content-qa review --lesson <slug>
```

## 端口

| 服务 | 端口 | 约束 |
| --- | --- | --- |
| 本地模型（llama.cpp） | 8080 | 唯一实例；所有调用经 `shared/ai_runtime` 排队 |
| 课件截图 | 8081 | CourseControl 截图阶段会复用可访问的服务，或启动临时服务 |
| Motion Canvas 编辑器 | 5173 | 制作/预览 |
| Motion Canvas 无头导出 | 4173 / 4174 | Vite + 帧接收器；仅构建时占用 |
| Remotion Studio | 3000 | 预览 |
| VoxCPM2 TTS（外部） | 50000 | 唯一实例；谁启动谁停止 |

没有 8082 备用端口。

## AI 后端：Claude Code 默认，本地/远程回退

- **课程文本生产（brief/outline/script/content）、字幕翻译、ContentQA、ModelingStudio 文本规划与 Code2Video 镜头默认走 Claude Code。** 配置见 `config/claude-code.yaml`（示例：`config/claude-code.example.yaml`）；文本阶段禁用工具，镜头 Agent 阶段只写 `build/` 暂存目录。
- 本地 8080 仍由 `shared/ai_runtime` 持有跨进程锁，同一时刻只允许一个本地任务；它现在是显式回退/视觉阶段后端，不再是默认文本生成路径。
- 8080 被占用或本地启动失败时，可按 `config/model-routing.yaml` 回退到远程 OpenAI 兼容 API。`provider` 可为 `deepseek`、`openai-compatible` 或其他兼容实现；参考文件：`config/model-routing.example.yaml`。
- 当前本机用 DeepSeek：`deepseek-flash` 支持图像理解，视觉阶段也可回退（2026-11-07 实测）。**所有 DeepSeek 调用固定 `deepseek-flash`，`deepseek-v4-pro` 已禁用，配置层会拒绝。**
- API key 只从系统环境变量读取（变量名由 `config/model-routing.yaml` 的 `api_key_env` 指定），**不要写进 `.env`、YAML、日志或任何文件**。
- **`.env` 是本地实际配置（git 忽略）；`.env.example` 进远程，只含占位符与配置说明。** 通用变量为 `REMOTE_PROVIDER` / `REMOTE_BASE_URL` / `REMOTE_MODEL` / `REMOTE_VISION_MODEL` / `REMOTE_API_KEY_ENV`；DeepSeek 也可用 `DEEPSEEK_*` 别名。任何文件都不得出现明文 API key。
- 任务记录新增 `provider`（`local` / `remote` / `claude_code`）与实际模型名；任何后端都不会冒充另一个后端。视觉阶段只有在配置 `vision_model` 时才回退。
- 本机路径只允许出现在被忽略的 `config/*.yaml`、`.env`、`ModelingStudio/config/workflow.yaml`；跟踪文件由 `python scripts/check_paths.py` 检查。

```powershell
Copy-Item config/model-routing.example.yaml config/model-routing.yaml
Copy-Item config/claude-code.example.yaml config/claude-code.yaml
# 然后把 api_key_env 改成你实际使用的环境变量名
```

## License

- 本仓库代码采用 **AGPL-3.0-or-later**，全文见 [LICENSE](LICENSE)。
- **商业双许可**：如要在闭源产品或商业服务中内嵌本仓库代码、且不愿承担 AGPL 的源码公开义务，需向仓库所有者取得单独的商业授权。
- 第三方组件保留原许可：CodeVideoStudio Skill 为 Apache-2.0，Three.js 为 MIT，Noto Sans SC 为 OFL，HyperFrames 为 ISC；完整清单见 [NOTICE](NOTICE)。这些组件不会被重新标为 AGPL。
- `lessons/` 课程正文、`build/` 成片与仓库外音频/模型资产不在 AGPL 范围内，除非文件另有声明。
- 贡献前需按 [CONTRIBUTING.md](CONTRIBUTING.md) 完成 CLA；这是维持双许可的前提。

## 边界

- 课程正文归作者所有；自动化只做格式与路径处理。
- 本地模型严格串行：跨进程锁 + 单一 8080 服务；谁启动谁停止。
- 内容审查只产出候选意见；Claude Code 不可用或 API 无凭据时 `blocked`，不降级冒充。
- 所有 AI 输出都要经程序校验；最终事实判断由人工与来源证据负责。
- 不在 `<AI_ROOT>` 写入、迁移或删除任何内容。

## 文档

- 内容规范：[课件制作总指导](docs/课件制作总指导.md) · [课程生产交付物规范](docs/课程生产交付物规范.md)（含交付清单模板）
- 运行时：[本地模型与配音工作流](docs/本地模型与配音工作流.md) · [AI-Blender 本地建模工作流](docs/AI-Blender本地建模工作流.md)
- 三维契约：[Blender 场景任务 IR v2](docs/Blender场景任务IR-v2.md)
- 流程：[提交前检查清单](docs/提交前检查清单.md)
- 文档地图：[docs/README.md](docs/README.md) · 命令链：[生产流水线-阶段与中间交付物](docs/生产流水线-阶段与中间交付物.md)
- 导演/制片：[导演层](docs/导演层.md) · [制片层](docs/制片层.md)
- 版式/配色/运镜：[版式系统](docs/版式系统.md) · [配色规范](docs/配色规范.md) · [动画视觉导演规范](docs/动画视觉导演规范.md)
- 历史归档与项目材料在内容根下：`<内容根>/archive/`、`<内容根>/projects/<系列>/`（不入库）
