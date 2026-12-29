# 本地模型与视频生产架构交接

下文命令使用 PowerShell。先将 `$env:AI_ROOT` 设为本机共享 AI 目录，`<content_root>` 对应本机配置中的内容根。

更新于 2026-12-29。适用于 CourseWorkspace、AutoBattleVideoPipeline 和本机 $env:AI_ROOT。本文记录开发状态，不构成业务成片验收或发布授权。

## 下次从哪里开始

**第一项做本地视觉模型适配和只读预检。** 先让两个项目能按用途明确选型、报告缺件和显存占用，用模拟执行器验证输出与缓存。随后再做素材关系、审核与增量索引。不要在开发阶段制作真实课程、修改历史集、启动游戏或 OBS。

1. 阅读各仓库 AGENTS.md 和当前 README，检查三个仓库的 git status 与相关 diff。此前已有未提交改动，保留用户现场，本文不代表已提交版本。
2. 核对 [课程检查规范](scene-production-guards.md)、[游戏检查规范](../../AutoBattleVideoPipeline/docs/VISUAL_GUARDS.md)、本机 $env:AI_ROOT\README.md 与 $env:AI_ROOT\contracts\media_library.md。
3. 运行下文只读命令。记录当时注册表、文件就绪状态、锁和服务状态。不要依据旧对话重新下载已退役模型。服务未启动与权重缺失应分别报告。
4. 用临时目录和合成夹具开发。经济史单集另按 docs/economic-production-audit.md 及项目交接确认范围。禁止为了测试补齐真实单集、改基线、换镜、封包或自动发布。

## 责任边界

| 位置 | 职责与当前边界 |
|---|---|
| $env:AI_ROOT | 共享权重、工具、服务、A750 锁、浏览器、素材与查询入口。模型以 contracts/capabilities.yaml 和 scripts/invoke_capability.py 实际输出交叉核对 |
| ../OpenMontage | 接替通用视频制作。参考 tools/_local_ai.py、tools/graphics/local_ai_image.py、tools/video/local_ai_video.py、tools/audio/local_ai_*.py 和 skills/creative/local-a750-production.md。复用调用思路，不要求业务项目加载整套框架 |
| CourseWorkspace | 课程、科普与纪录片。CourseControl 负责项目规则、声音、引擎选择、断点和放行。数据图解优先代码渲染，机械空间优先 Blender |
| AutoBattleVideoPipeline | 保留 core.orchestrator、真实录制、事件、剪辑、隐私与交付。生成内容限经审核的包装候选，禁止替代实录或编造战况 |
| ../VisualRenderingAdapter 与 explainer-video | 游戏使用前者的受控模板和 data.json。课程定制镜头使用后者的 readcheck 与渲染工具。官方 Demo 只供预览 |
| 旧短剧仓库和产出目录 | 已退出两条业务运行链。未删除或物理归档。旧目录内实验、数据库、交付和工程不在共享资产迁移范围，清理由用户自行处理。StoryGen-Atelier 仅作状态管理参考 |

## 本地模型清单与接入差距

2026-12-29 实读 models 返回 12 条 production 注册记录，含 Wan 两个档位。注册状态只描述底座。业务适配和本轮验证程度见下表。

| 注册名 | 后端与用途 | 当前业务状态和下一步 |
|---|---|---|
| qwen4_35b_a3b、gemma4_26b_a4b | llama.cpp Vulkan，8080，文本、规划及已配置的视觉任务 | 两仓已有本地调用。优先沿用 Qwen4 配置，游戏自动管理器感知显存锁及 ComfyUI 队列，核对 CPU 预设可用性 |
| z_image_turbo | sd.cpp SYCL，快速出图 | 首个候选适配器。先跑模拟和预检，后续经授权用独立样张测速度与构图 |
| ideogram_4_6_dev_t2i | sd.cpp SYCL，设计、海报、标题图 | 按明确用途选型。文字、年份和数字由程序绑定或人工核对 |
| qwen_image_2_1 | sd.cpp SYCL，通用生图 | 已登记。核对执行器参数、量化文件和输出，不假设 OpenMontage 的双模型封装已支持它 |
| ideogram_4_6_edit_snapback | ComfyUI XPU，局部编辑 | 待接工作流校验、输入图哈希、任务恢复和输出核验 |
| kandinsky_imagesr_2_0 | ComfyUI XPU，超分 | 默认先评估 2K 硬边素材。柔和渐变先比较原生输出。RAVU 2x 可作工作流备选，未计入 12 条注册 |
| wan22_i2v_a14b_lightx2v_4step、wan22_i2v_a14b | sd.cpp SYCL，Wan 2.2 I2V，fast 与 quality | OpenMontage 有调用实现。底座历史记录约 9.6 / 41 分钟每 49 帧，未在两业务仓复测。只考虑确需动态的叙事镜头，游戏主流程不启用 |
| ace_music_v1_flash | ACE Music V1 Flash，Vulkan 4-bit LM 与 XPU DiT 分阶段执行，48 kHz 双声道 | 当前配乐主入口 audio.bgm。权重 models/audio/ace-music-flash。旧 ACE-Step 仅历史可选，不自动回退。已接候选生成，未接自动混音 |
| voxcpm2 | CPU，50000，48 kHz | 保留原服务与各项目声线，speed=1.0。参考录音与文本必须对应，跨项目使用前核对授权 |
| earshot | CPU，程序化音效 | audio.sfx 已接候选生成。独立审核时长、响度、重复感和用途 |

### 运行约束

- Intel Arc A750 8 GB。重型 GPU 任务串行，AI_GPU_LOCK_PATH 指向 $env:AI_ROOT\runtime\a750.lock。明确锁归属，ACE 底座自行加锁。rank 出现 gpu_blocked 时等待或报告阻塞，不能因返回 selected 就执行。
- SD 主路径为 tools/sd-cpp-sycl，保留 GGML_SYCL_FA_ONEDNN=1。复杂工作流使用 tools/ComfyUI，端口 8188。Intel XPU 避免已知会崩溃的 SDE 采样器。先核对服务归属和队列，不能清空他人队列或停止借用的服务。
- 共享无头浏览器位于 $env:AI_ROOT\cache\browsers。课程 scripts/shared-browser.mjs 支持 COURSE_CHROME_EXECUTABLE 和 AI_ROOT，Remotion 保留目录联接。Playwright 自带 Chromium 曾缺失，已验共享 Shell。readcheck 需要 NumPy 和 Pillow，可由 EXPLAINER_PYTHON 指定。
- 音频候选默认只预检。显式执行才生成到 assets/candidates/项目/任务目录，与正式资产索引隔离。正式课程默认无配乐，TABS 保留原声，游戏独立音乐库及各自授权门禁继续生效。

### 只读接手命令

```powershell
$cap = (Join-Path $env:AI_ROOT scripts/invoke_capability.py)
$lib = (Join-Path $env:AI_ROOT scripts/media_library.py)
python -B -X utf8 $cap status
python -B -X utf8 $cap models
python -B -X utf8 $cap rank --task image.t2i --require-model z_image_turbo
python -B -X utf8 $cap rank --task image.edit
python -B -X utf8 $cap rank --task image.upscale
python -B -X utf8 $cap rank --task video.i2v --preset fast --gpu-busy
python -B -X utf8 $lib candidate course bgm --prompt fixture --seconds 12
python -B -X utf8 $lib candidate battle sfx --prompt fixture --seconds 1
python -B -X utf8 $lib search serenity --source shared
```

rank 是离线排序，不能代替生成。当前共享调度脚本有音频执行命令，尚无覆盖上述视觉模型的统一生成命令。

## 已落地的工程改动

| 工序 | 输入、产物和位置 | 验证及边界 |
|---|---|---|
| 资产迁移 | 两处旧来源合并到 $env:AI_ROOT\assets。62 个素材和 32 个元数据、授权及说明文件。checksums.json 保存迁移摘要 | 94 个文件逐一核对。8 条撤销配乐只保留历史，3 首拒绝使用，v2 声线缺历史摘要。目录受 Git 忽略，需单独备份 |
| 课程资产 | config/local-paths.yaml 本地配置与 example、voice/audio_mix.py。中文参考为 assets/audio/prompts/my_voice_clean_v1.wav，曲库为 assets/audio/bgm。英文参考仍由课程内容根维护 | 共享曲库按 ID、许可标记和哈希筛选。We Never 未获共享商业入口放行。声音权文件仍适用 |
| 模板防误用 | CourseControl/src/course_control/rendering/scene_binding.py、adapters/code_video.py、scripts/render-bound-scene.mjs。以 validation.explainer、SPEC、场景 HTML 和采样文字核对关键事实 | 合成夹具验证错误数字被拒、正确内容可渲染。只覆盖识别到的 Explainer 场景，采样无法证明完整语义，需人工对照旁白 |
| 游戏插片 | core/visual_bridge.py 校验数据，强制排版和视频检查，输入、模板和输出哈希保护缓存。修复 HOI4、AoE2、战锤3无数据占位 | 隔离图表渲染 24 帧并验证缓存。字体或外部运行库变动仍需关闭缓存重验 |
| 运镜 | core/video_composer.py 高光改为 perspective 三次插值，静帧优先浏览器浮点变换。两仓增加 zoompan 回归检查 | 合成边缘连续 60 帧变化，未做实际成片观感验收 |
| 模型与声音 | shared/ai_runtime、ModelingStudio、游戏 core/local_llm.py 已有显存协调。$env:AI_ROOT\scripts\media_library.py 提供候选预检和独立记录 | 旧链路曾生成 12 秒 ACE 样片，约 119 秒、48 kHz、24 位双声道，未试听放行。新候选入口只做真实预检和模拟执行 |
| 断点保护 | CourseControl 的 platform/checkpoint.py 已有阶段依赖与哈希，游戏 core/orchestrator.py 有 VIDEO_REVIEW_REQUIRED | 尚未实现统一的单镜锁定、全链素材引用和审核版本。旧短剧实现不能算两仓已接入 |

## SQLite 入口与更新语义

| 库 | 用途 | 更新 |
|---|---|---|
| $env:AI_ROOT\assets\catalog.sqlite3 | 共享资产 ID、路径和状态。首版 102 条，其中 94 个已登记文件、8 条撤销历史 | media_library.py sync 只重建已登记资产，失败回滚。audit 全量校验，get 校验目标 |
| <content_root>\runtime\course-search\catalog.sqlite3 | 当前路径、FTS5 正文、版本、来源及交付。scripts/course_search.py find 查正文 | 授权变更后显式 sync。assets、trace 默认读索引，--verify 才核实相关原件或上游 |
| AutoBattleVideoPipeline/workspace/pipeline.db | 游戏、实录、媒体、交付及经营统计 | main.py db-assets 只读，db-sync 重新盘点。原生产流程仍有写入和同步点 |

跨库使用 media_library.py search 关键词，可选 --source shared、course、battle，--limit 每库分别限制。默认查路径及部分 ID，不对所有正文做全文搜索。各库单独读取快照，不保证跨库同一时刻。索引未命中不证明无素材。不要以重新扫描、生成或下载代替核实同步状态。

## 后续开发顺序与完成条件

1. **P1 本地视觉适配**。定义请求和结果字段，至少含用途、模型与档位、输入摘要、种子、尺寸、输出、耗时、错误及锁归属。先接 Z-Image 和 Ideogram 生图，再补 Qwen、Snapback 与 ImageSR。测试缺权重、忙锁、超时、旧文件、错误尺寸和取消恢复。游戏仅允许明确的包装候选。
2. **P1 素材关系与增量索引**。在现有库分工上补同步批次、来源版本、变更与删除记录。用内容哈希关联资产、项目、镜头、渲染产物和审核。先做只读重复报告与影响范围查询，禁止自动删重。验证增删改、失败回滚和相同输入稳定排序。
3. **P1 单镜锁定与审核**。保存被审核版本、证据和依赖摘要。改动只使依赖链失效，锁定镜头缺件或输入变化时要求复核。不得自动重录、重生或代签。测试首尾帧连锁、断点恢复与未受影响镜头复用。
4. **P1 声音入库**。为候选加入试听、授权、署名、响度和项目适用范围记录。验证拒绝、撤销及审批后显式入库。原始声线和待审第三方录音不可自动开放。
5. **P2 路由与界面**。沿用课程 engine_router 和游戏视觉桥。优先图表、代码动效、Blender 和真实录像。待上述接口稳定后再做 Wan 选配和跨库检索审核界面。

## 回归与交接边界

此前分轮通过视觉架构 27 项、素材迁移与音频 27 项、索引与运行时 29 项。分轮有重复，不能相加当作独立用例。本次仅整理文档并读取模型注册表，未重跑全量测试。建议下轮先跑以下隔离测试。

```powershell
# 从 CourseWorkspace 根执行
$env:PYTHONPATH='CourseControl/src'
$py='.\CourseControl\.venv\Scripts\python.exe'
& $py -B -m unittest discover -s CourseControl/tests -p test_scene_binding.py
& $py -B -m unittest discover -s CourseControl/tests -p test_shared_bgm.py
& $py -B -m unittest discover -s scripts -p test_course_search.py
python -B -m unittest discover -s $env:AI_ROOT/tests -p test_media_library.py
# 以下从 AutoBattleVideoPipeline 根执行
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_db.py
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_visual_rendering_layer.py
```

下一轮报告分开列明输入、产物、测试、未验证项和人工批准状态。不要把环境就绪、预检成功或隔离样例通过当成业务发布许可。
