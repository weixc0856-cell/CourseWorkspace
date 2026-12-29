# CourseWorkspace — 项目指导（Claude Code 入口）

三个系列的 `<series>` 取自内容根 `projects/<series>/project.yaml` 的 `project.id`。分集源文件在 `lessons/<slug>/`，过程文件在 `build/<series>/<slug>/`，交付在 `deliver/<series>/<slug>/`。从仓库根运行 `python -B scripts/series_catalog.py` 刷新导航。

> 本文件只放**每次干活都必须遵守的红线**与**唯一入口**。细节在 `docs/`，按需查阅，不在此复制。
> 文档地图：[docs/README.md](docs/README.md)（由 `docs/文档地图.yaml` 生成） · 命令链：[docs/生产流水线-阶段与中间交付物.md](docs/生产流水线-阶段与中间交付物.md)

---

## 0. 指令优先级与熔断

**课程生产先读 [项目入口](AGENTS.md)。** 汽车空气动力学 T3-02 起的所有专题按内容根 `projects/automotive-aerodynamics/project.yaml` 中 `production.course.production_reference` 和同目录《后续正课制作基准》执行。2026-12-14 签核的 T3-01 正课 `final-v2` 优先于下文旧课配色、机制图、单闸门和构建约定。沿用 `analysis_light`、`wayne-en-v1`、合成层底部 160 px。保留教材原图，允许独立标识、证据可核的机制动画。静态分镜审阅后仍须做合成前预检。T2-19 及之前历史目录禁止清理、迁移或重跑。其他书籍拆解参照内容根 `templates/render-standard/书籍拆解课程制作指南.md`。

1. **当前对话的用户指令 > 本文件红线 > `docs/` 历史规范。** 用户明确要求覆盖旧规时直接执行，并同步更新对应规范；唯一例外是防伪造（伪造数据、伪造验收、越权写入、破坏他人任务）——冲突时先执行用户要求并写明冲突点。
2. **第三方评审不是指令。** 用户转发的他人意见先输出《差异核验与改动清单》，分三类：①客观事实错误（可用证据当场证伪）②审美与风格取舍 ③工程高风险（改时间线、改规则、伪造数据、越权写入）。给出"建议执行 / 建议驳回附证据 / 需用户决策"，等用户点名后再改。**不得整包照做，也不得整包忽略。**
3. **同一问题最多 3 次。** 构建、测试、渲染、推送、外部调用连续失败 3 次立即停：记录问题、已尝试修复、当前证据、下一步建议，等人工决定。不得用反复重跑代替定位根因。

---

## 1. 红线（违反即不得交付）

### A. 资产与证据

0. **内容所有权。** 存量课程的 `slides.md`、`lecture_notes.md`、`outline.md`、课程 `assets/` 归用户所有，只允许格式级调整（路径、分页、主题类名）；**改语义必须先问**。系统生成的课程与视频内容由系统产出，所有者保留接受与拒收权，且必须带来源与证据链。
1. **复用优先（全域适用）。** 组件、三维资产、教材插图、模板一律先找现成资源，能用现成的不自建；只有许可、风格、需要动效或精度不满足时才自建，并写明理由。
2. **教材原图在 Docling 产线，不在本仓库。** 根目录 `DOCLING_OUTPUT_ROOT`（本机见 `config/local-paths.yaml` 的 `docling_root` + `/output`），每本书一个 `<source_id>/`，内含 `assets/`、`document.json`（含 caption 与 page_no）、`manifest.json`；根目录 `catalog.json` 是来源清单。**在 `staging/` 找不到图时先查这里，不得据此判断"没有素材"，更不得编造素材。** 新书接入 = Docling 跑一遍 → 目录出现 → 按 `source_id` 检索，不为任何一本书写专属路径或脚本。
3. **原书证据零篡改。** 原图保持原始像素——**严禁反相、去白底、改线色**。统一置于暖白纸面板（实测 `#EDE7DA`）+ 细边框 + 投影 + 统一留白；只允许在其上叠加**聚光灯/高亮框、沿原图坐标的遮罩揭开、指向原图坐标的标签**。
4. **禁止手画物理机制。** `MechanismDiagram` / `CarFlowScene` 必须给 `base_image`（指向 `staging/ref_figs/`），或给出枚举理由 `formula_animation | summary_card | no_book_figure`；缺则装配直接报错。机制图的几何由原书作者负责，程序只加解释层。
5. **示意图三问自查（交图之前）。** 遮住标签看三件事：①车头方向与相对气流方向 ②每个场量相对车身的位置（低压区在车外、尾流在尾缘之后）③图注数值与图形一致。**答不出来就是图错了，自己打回。** 有数值可核时必须报数（如某点 Cp），不接受"看起来对"。
6. **图形尺寸绑数据。** 对比图（尾流大小、后备箱体积等）先写数据表，图高与箭头长度由数据生成，不在 SVG 里写死像素——数据不错，图注就不可能自相矛盾。

### B. 内容与视听

7. **全英文制作。** 画面文字与旁白用英文；中文只做字幕（英上中下）。唯一例外已在项目文档登记（风水频道引用古文）。
8. **去转述腔。** 讲稿用第一人称专家视角，**`the book` / `according to` / `chapter` 全片为 0**；出处只进画面 source 行与片尾。
9. **`display_text` 与 `tts_text` 分离。** 屏幕写 `~32×`、`c_D`；口播写 `about thirty-two times`、`C-D`。`tts_text` 若存在**不得短于 `text` 的 60%**（模型层校验），且覆盖时日志必须打印 `tts_override`。口播与屏幕数字严格一致。
10. **视听事件必须替某句话干活。** 每段声明 1–3 个视觉事件（何时 / 对什么 / 怎么变 / 服务哪句）。`淡入`、`fade in`、`展示图片`按未写处理。允许静态，但要写明为什么静、静多久、观众在干什么。
11. **叙事机器契约。** 长视频与 Shorts 必须提供 `authoring/narrative-plan.json` 并通过 `narrative-validate`；Shorts 30–90 秒、竖屏、独立脚本，不从长视频裁切。
12. **单闸门 + 工具冻结 + 素材规格。**
    - **闸门**：每集先出**静态分镜网页**（数据灌进组件、不带动效的翻页稿），用户逐页否决或放行；**签字后才注入动效、配音与渲染**。表格描述不作数——"车顶线分离填橙"这种写法，实际会被做成"图片+框+标签"。
    - **工具冻结**：内容生产期发现组件或模板瑕疵，**记进 Todo、不许停下来改引擎**；交付后开固定窗口统一升级。做课期间改渲染管线，等于用交付换整洁。
    - **素材规格**：进流水线的图统一尺寸与底板（16:9 或 1:1、≥2K、统一纸色或暗色），录屏统一圆角边框套壳。规格不合的素材先修再进，不靠版面临时补救。

**视觉强度分层（D-101 补充，2026-11-18）：** 10–20 分钟长课默认“结构化板书 ≈80% + 关键机制动画 ≈20%”；稳定页必须有证据大图、注记和来源，不是稀疏模板页；2–4 分钟短视频与 4–12 分钟新闻按各自策略。

### C. 验收与工程

13. **AI 输出不等于已完成；skip ≠ pass。** LLM 生成的结构化计划、脚本、审查意见都是候选结果，必须经程序校验与可定位证据验证；无法验证的内容不得交付。人工只在成品拒收复核时介入，不替代程序做逐条事实判断。未执行的阶段不得写成通过；`not_run`、`incomplete`、采样不足一律不是通过，必须显式打印并计入异常队列。
14. **视觉审计必须有正向断言。** 不能只查"0 重叠 / 0 越界"：必须同时校验**非背景像素占比 > 5%**、**页面无未捕获异常与 ErrorBoundary 节点**、**当前帧 `data-beat-id` / `data-asset-src` 与剧本一致**。每条规则必须配一个"能红"的负例。
15. **不伪造验收。** 不得为通过而改测试预期、跳过检查、补写内容、拿旧产物顶替；发布签核必须由具名的人签字。
16. **工程隔离。** 临时产物写 `build/<series>/<slug>/`；跨课程工具产物写 `build/_shared/<tool>/`，日志写 `build/_logs/`；`build/` 顶层出现其他目录或散落文件即回归失败。最终交付写 `deliver/<series>/<slug>/`；不全局安装依赖、不改系统 PATH；真实课程、模型权重与媒体不入库，远程仓库只放工作流。
17. **本地模型串行。** 所有本地模型调用走 `shared/ai_runtime` 跨进程锁，8080 唯一实例；**谁启动谁停止**，空闲时把端口让出来。VoxCPM2 在 50000、ComfyUI 在 8188，同样独占。
18. **远程回退必须显式。** 仅当 `config/model-routing.yaml` 启用且环境变量存在才回退；DeepSeek 固定 `deepseek-flash`，禁用 `pro`；API key 只读环境变量，不写入文件或日志。
19. **Claude Code 是默认文本后端。** 课程文本生产、字幕翻译、ContentQA 默认走 Claude Code（`--tools=`）；不可用即 `blocked`，只有 `claude_code_fallback: local_first` 才可回退，禁止静默降级。
20. **上下文硬上限 64K。** 禁止把整本书或整段历史塞进一次请求。
21. **片头片尾不影响正片。** 只允许线性拼接；正片的视频、音频、字幕与时间线是原子资产，不裁剪、不重编码、不交叉淡化。品牌默认关闭。
22. **本地生图（`Z-Image Turbo` / `Ideogram 4.6 Dev`，经共享底座）只出静帧**，图生视频写死禁用。动态画面走 Blender 或 Remotion，最终由 FFmpeg 编码。

### D. 新闻与调查（做新闻类前必读）

23. **未读标准不得开工。** 新闻类必须先读 [docs/新闻与调查报道标准.md](docs/新闻与调查报道标准.md) 与 [docs/新闻视频生产流程.md](docs/新闻视频生产流程.md)，按 **证据 → 叙事 → 视觉 → 声音 → 后期 → 验收** 执行。硬要求：每集 `authoring/fact-check.md` 含证据矩阵与"本片明确不主张"；六幕叙事；四层证据标注（DOCUMENTED / REPORTED / INFERENCE / CLAIM）；素材直接用、**不设授权审批，唯一红线是不伪造、不错配来源**；100 分制 ≥75 才发布，研究准确性 <16/20 直接不发布。

### E. 专著转课程大纲与编译红线

24. **认知装箱防注水。** 千页专著拆课严禁“按页平分”。按认知负荷装箱并压缩 80% fluff/编年史；实行三层弹性时长（Tier 1: 8–10m 概念机理、Tier 2: 11–14m 核心推导、Tier 3: 15–18m 闭环开发），平均 10.5–11.5 分钟。
25. **四类来源严禁混淆。** 逐集必须标定 `[B] Book-based`、`[C] Cross-chapter`、`[E] Engineering extension`、`[M] Modern update`。出版后新技术严禁冒充原书节次；工程经验数值（CMS $\Delta C_D$、扩散角等）必须带测试工况，严禁当作普适物理常数。
26. **工程开发闭环贯穿。** 严禁做成“视频版原书目录”。必须建立 `机理识别 (T4) -> 数值预测 (T14) -> 物理验证 (T13) -> 整车迭代` 的完整工程主轴，以标准参考体与量产车为贯穿线。
27. **状态机与五重门禁。** 生成必须由 SQLite 状态库驱动（`symbol_registry` 符号圣经、`covered_ledger` 强制前序仅一句引用防车轱辘话、`forward_guard` 防剧透）；逐集必须通过确定性五重 QA 门禁（动态词数、套话率 $\le 12\%$、查重 $\le 0.82$、LaTeX 符号核对、Slide/Script 1:1 对齐）。
28. **代码仓与内容根物理双根隔离铁律（严防资产与过程物污染开发管线）。**
    - **开发仓库 (`CourseWorkspace`)**：只进工程代码、编译脚本、规范与 JSON Schemas。**严禁出现任何课程正文、课程图表、CFD网格、临时渲染切片、测试视频或 SQLite 数据库**。
    - **内容根（`<content_root>`，本机路径见 `config/local-paths.yaml`）**：所有生产过程资产、临时排查物与最终交付物 100% 落地于此：
      - 课程科学图表与 CFD 仿真代码：`projects/<course_id>/ScientificFigures/`
      - 运行期状态数据库：`runtime/state/aerodynamics_pipeline.db`
      - 生产与构建过程物：`build/<series>/<slug>/`（临时排查切片写进 `build/<series>/<slug>/tmp/`）
      - 终版双版本成片与外挂字幕：`deliver/<series>/<slug>/`
    - **路径解析**：平台 CLI 用 `course-control content-root` 查询内容根，仓库工具脚本用 `scripts/resolve_paths.py`。新脚本应读取相同的内容根配置，产物路径按上面的目录约定。
    - **历史课时入口（原位保留）**：`scripts/build_lesson.ps1` 串联了为早期样片写的 `scripts/build_refined_subtitles.py` 和 `scripts/assemble_t1_01_video.py`。这套入口面向 T1-01 样片，字幕脚本另外处理 T0-00。后续课时使用本集讲稿、字幕和制作配置。 T0-00 的手工字幕断句保存在本地配置 `config/t0-00-subtitle-pairs.yaml`，无该配置时使用本集时间轴里的字幕。

---

## 2. 操作事实（本机）

- **空气动力学后续课时**从内容根 `lessons/<slug>/` 读取本集 `lesson.yaml`、`slides.md` 和讲稿。
  - T1-02 至 T1-04 的分集脚本位于 `build/<series>/<slug>/tmp/scripts/`。T1-02 有 `synth_t1_02_voxcpm.py`、`refine_t1_02_subtitles.py`、`assemble_t1_02_video.py`。T1-03 有 `build_t1_03_production.py`、`refine_t1_03_subtitles.py`。T1-04 有 `generate_t1_04_narration.py`、`refine_t1_04_subtitles.py`。
  - T1-05 和 T2-01 留有 CourseControl 截图链生成的 `slides/capture-manifest.json`。课件编译用 `deck-compile`，随后用 `build --capture-only` 调用 RemotionStudio 的 `capture-slides.mjs` 截取已编译课件。编译与截图命令见下方。
  - 配音、字幕和合成以各集现存脚本、`build/<series>/<slug>/` 的时间线及 `deliver/<series>/<slug>/` 的交付件为准。
- **端口**：8080 本地模型（唯一）、8081 课件预览、3000 Remotion、5173 Motion Canvas、50000 VoxCPM2、8188 ComfyUI。8082 不存在。
- **环境**：Python 3.12 + uv；Node 24 + npm；Blender 5.2；FFmpeg 8。
- **配置**（均不入库）：`config/tools.yaml`、`config/local-paths.yaml`（`content_root` / `docling_root` / TTS）、`config/model-routing.yaml`。
- **分发上传与频道分析**：YouTube/B 站草稿上传脚本在 `scripts/upload_youtube_draft.py`、`scripts/upload_bilibili_draft.py`，数据分析看板在 `scripts/sync_youtube_analytics.py`；本机凭证、合集/播放列表参数、NewsStudio 上传脚本及完整命令速查归档于 `<content_root>/runtime/analytics/YouTube运营与上传指南.md`（不入库），后续需上传或同步数据时直接按该文档执行，无需重新检索。
- **内容根**：`<content_root>/{lessons,build,deliver,runtime,knowledge,audio,projects,references,archive}`；`course-control content-root` 可查询。`build/` 顶层只允许 `_engine-cache/`、`_shared/`、`_logs/`、`<slug>/`、`<project-id>/`，其余由回归直接失败。
- **常用命令**：
  ```powershell
  python scripts/course_pipeline.py status                   # 双根隔离、Junction与课程对齐自检
  python scripts/course_pipeline.py sync                     # COURSE_MAP与episodes卡片毫秒级对齐
  python scripts/course_pipeline.py clean-build              # 清理 build 的 _engine-cache、_logs、_shared/tmp
  uv run --locked --project CourseControl python scripts/check_docs.py  # 文档与 CLI 引用检查
  course-control validate --lesson <slug>                     # 课程校验
  course-control validate --lesson <slug> --scope spec        # S0：只查 episode.spec + rubric
  course-control preflight --lesson <slug>                    # 开工前置
  course-control content-audit --strict                       # 生产内容根只读审计（布局/审批/链路/交付）
  course-control storyboard-page --lesson <slug>              # 静态分镜页（闸门）
  course-control author-accept --lesson <slug> --kind storyboard-page --by <name>  # 签字放行
  course-control author-accept --lesson <slug> --kind script --source current --expect-sha256 <hash> --by <name>  # 批准当前文件，不覆盖
  course-control author-accept --lesson <slug> --kind script --dry-run --by <name>  # 只打印哈希与差异
  course-control build --lesson <slug> --through collect      # 只跑到时间线，供 animatic 使用
  python scripts/check_docs.py --write                        # 从 文档地图.yaml 生成 docs/README.md
  course-control checks --lesson <slug> --book-index <path>   # 类型化检查 + 异常队列
  course-control retime --lesson <slug>                       # 按实测旁白重算时间轴
  course-control subtitles-rebuild --lesson <slug>            # 字幕重建（实测对齐）
  course-control release-check --lesson <slug>                # 发布三态
  course-control release-check --sample <spec.yaml>           # 内部样片交付检查
  course-control package --sample <spec.yaml>                 # 内部样片包（不含许可签核）
  course-control publish-bundle --lesson <slug>              # 发布交付包（双平台 JSON 契约 + 封面 + 外挂字幕 + 首评/动态 + 清单）
  course-control package-verify --package deliver/<series>/<slug>/publish_bundle  # 发布包哈希校验
  course-control release-approve --lesson <slug> --by <name>  # 课程 review/release 签核
  course-control release-approve --project <project.yaml> --by <name>  # 主题片候选签核
  course-control contract-validate --kind product|ledger|timeline --path <p>
  course-control product-check --lesson <slug>               # A–E 产品层窗口/纵横比/叙事模块
  course-control visual-events --lesson <slug>              # 视觉事件计划 + 校验
  course-control short-validate --path <json>               # 短视频 JSON 分镜校验
  course-control theme-check --workspace .                  # 跨引擎品牌令牌一致性
  course-control token-frames-check --a <png> --b <png> --layout <json> --tokens <json>  # Remotion/Manim 色板帧逐点比对（含期望色/几何）
  course-control deck-compile --lesson <slug>                # 生成 build/<series>/<slug>/deck/index.html
  course-control build --lesson <slug> --capture-only          # 截取已编译课件，生成截图清单
  scripts/check_segment_assets.py --lesson-dir <dir>          # 绑定扫描（缺参/复用图/禁令词）
  scripts/fetch_book_figures.py --source-id <id> --figure <n> # 从 Docling 取原书图
  node RemotionStudio/scripts/frame-audit.mjs                 # 帧审计（正向断言）
  python scripts/static_hold.py --film <mp4>                  # 死画面检测
  python scripts/check_docs.py                                # 文档地图/链接/命令/路径
  python scripts/analyze_session_tokens.py <session.jsonl>    # 会话token账单（协作协议§12）
  python scripts/check_build_layout.py <build> <lessons> <fixtures>  # build 顶层布局
  python scripts/verify_content_manifest.py --manifest <json> --content-root <root>  # 内容根变更清单复核
  ```
  其余子命令见 `course-control --help`；完整验收命令见 [docs/ACCEPTANCE.md](docs/ACCEPTANCE.md)。
- **协作协议**：[docs/协作协议-双会话流水线.md](docs/协作协议-双会话流水线.md)（作者 / 验证 / 统筹三分，交接三样证据）。做课会话一律执行其 **§12 上下文纪律**：会话分节（主会话 ≤80K）、大产物走生成器落盘、命令输出截流到 `build/_logs/`、一书一 digest 一图一判定、审阅派子代理；质量门禁一条不减，每集交付附 token 账单。
- **避坑清单**：[docs/课程开发避坑清单.md](docs/课程开发避坑清单.md)。Top5 默认执行、不需 owner 提醒：①改上游必重生成全链+残留扫描归零；②配置三查（字段位置/传 id 不传路径/一次改齐再重签）；③Windows 中文 `-X utf8`+脚本落盘（`-I` 忽略编码环境变量）；④语速时长实测，估算只作初值；⑤大产物生成器落盘，不整份 Write 重写。硬门只卡交付质量与法律风险；token 纪律走默认路径+每集账单反馈（WARN 级），不新增 blocking 门。
- **视觉生产闭环**：协作协议 **§13**——视觉工艺归强模型窗口亲自做+亲自看帧闭环（参考第一步 Read 在场、渲染→帧审对照基准→改到对齐→才交 owner）；结构门只是预筛不是质量门；弱窗口只做确定性管道；T1-01 验证后冻结模板。

---

## 3. 索引（按需查阅，不在此堆砌）

- **顶层目标**：[docs/个人IP-内容生产系统-顶层目标.md](docs/个人IP-内容生产系统-顶层目标.md)（个人 IP 定位、A–E 内容产品、完成标准） · [差距与实施计划](docs/audit/2026-11-18-个人IP系统-差距与实施计划.md)
- **命令链与文档地图**：[docs/生产流水线-阶段与中间交付物.md](docs/生产流水线-阶段与中间交付物.md) · [docs/README.md](docs/README.md)
- **架构与验收**：[docs/PRD.md](docs/PRD.md) · [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · [docs/ACCEPTANCE.md](docs/ACCEPTANCE.md) · [docs/TRACEABILITY.md](docs/TRACEABILITY.md)
- **视觉与版式**：[docs/动画视觉导演规范.md](docs/动画视觉导演规范.md) · [docs/课程页面系统.md](docs/课程页面系统.md) · [docs/版式系统.md](docs/版式系统.md) · [docs/配色规范.md](docs/配色规范.md)
- **生产合同与质量**：[docs/生产合同.md](docs/生产合同.md) · [docs/课程质量模型.md](docs/课程质量模型.md) · [docs/知识视频质量基准.md](docs/知识视频质量基准.md)
- **声音**：[docs/声音资产-VoiceBible与Lexicon.md](docs/声音资产-VoiceBible与Lexicon.md) · [docs/声音导演层.md](docs/声音导演层.md)
- **边界与准入**：[docs/仓库与项目边界.md](docs/仓库与项目边界.md) · [docs/第三方依赖准入规范.md](docs/第三方依赖准入规范.md) · [docs/资料采集与预处理.md](docs/资料采集与预处理.md)
- **专著转课程方法论与大纲**：[docs/专业书籍转工业级课程内容划分方法论.md](docs/专业书籍转工业级课程内容划分方法论.md) · [docs/v2/汽车空气动力学180节课程大纲地图-v5.2-Freeze.md](docs/v2/汽车空气动力学180节课程大纲地图-v5.2-Freeze.md)
- **完整清单**：[docs/README.md](docs/README.md)

- 经济史工业化任务先读 [工序与回归入口](docs/economic-production-audit.md)，再按 brief 核对授权。开发管线与改单集分开。未明确指定改单范围时只用隔离测试数据和只读回归，禁止因缺口自动下载、生图、换镜、重渲、封包或改基线。每道工序分别报告输入、产物、测试和未验证项。
