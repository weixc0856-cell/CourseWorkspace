# 共享运行环境与场景检查

## 工程审查与优化计划（2026-12-29）

从仓库根运行 `python -B -X utf8 scripts/review_tests.py`。入口只依赖标准库，各项目使用自己的虚拟环境。缺失环境或测试失败会返回非零退出码。课程交接等依赖 YAML 的脚本用 `.\CourseControl\.venv\Scripts\python.exe -B -X utf8` 启动。执行下文的共享工具命令前，将 PowerShell 的 `$env:AI_ROOT` 设为本机共享 AI 目录。

|工序|输入及本轮改动|隔离验收|剩余边界|
|---|---|---|---|
|混音与品牌合成|校验当前计划、音源许可与摘要、母版和混音报告。配置配乐但缺混音时阻止合成|替换音源、删除报告、切换字幕和修改计划均拒绝旧母版|沿用独立 audio-mix 工序。未自动生成或更新历史混音|
|渲染续跑|将共享浏览器脚本、选定浏览器文件和渲染入口纳入摘要|替换浏览器或指定不存在的文件，旧检查点不再复用|尚未覆盖引擎所有动态导入与 Playwright 内置浏览器版本|
|逐镜增量|帧率进入视觉摘要，拒绝重复 ID 与无效帧区间，空帧触发补渲计划|隔离帧目录验证强制重建、仅配音变化、空帧及缺帧|非空文件仍可能损坏，未做逐帧解码|
|GPU 互斥|本机存活进程持锁不按年龄回收，远端主机仍使用超时策略|同机存活、死进程、共享锁格式与并发测试|未做跨主机和真实长时间 GPU 压测|
|工程入口|统一七个 Python 项目和五个脚本测试模块，CI 增补检索和 T3 检查|文档地图、路径、主题、前端类型及短片时长另行检查|本地课程、旧成片及外部工具条件不满足时的跳过项不计通过|

最终本机回归共 1,505 项，1,454 项通过，51 项跳过，0 项失败。跳过项分布在 CourseControl（50）和 ManimSandbox（1）。两套 TypeScript 类型检查、3 项短片时长测试、主题、路径和文档检查通过。仓库根布局检查仍报告下列四处目录。以上结果仅用于工程回归。

### 后续验收顺序

1. P1 在隔离目录为各引擎建立依赖清单。替换外部运行时、模板与依赖后，验证仅受影响镜头重建。用截断的非空 PNG 验证坏帧检测。
2. P1 用合成输入覆盖渲染、字幕、混音、合成和断点恢复的连续执行，逐项比较全量与增量输出。进入真实课程前仍须单集授权。
3. P2 保留仓库根 build、runtime、.cache/t212-publish 和 .cache/t213 的布局告警。前两处需逐项核查写入方和引用。历史保护目录禁止迁移、清理或重跑。不得通过放宽检查消除告警。
4. P2 按运行时、课程管线、检索和文档分组核对新增文件，在干净检出环境验证入口。独立记录人工验收与发布决定。

从工作区根执行下列工程检查。测试只写临时目录，禁止用实际课程代替测试夹具。

```powershell
python -B -X utf8 $env:AI_ROOT/scripts/invoke_capability.py status
$env:PYTHONPATH='CourseControl/src'
.\CourseControl\.venv\Scripts\python.exe -B -m unittest discover -s CourseControl/tests -p test_scene_binding.py
.\CourseControl\.venv\Scripts\python.exe -B -m unittest discover -s CourseControl/tests -p test_code_video_adapter.py
```

- OpenMontage 用于通用制作和工具验证。课程发布、内容权限和审核仍由 CourseControl 管理。旧短剧仓库可离线，共享音频和字体已迁至 $env:AI_ROOT/assets。声线和曲库在本机 local-paths.yaml 配置。
- ComfyUI 在 $env:AI_ROOT/tools/ComfyUI。全局锁为 $env:AI_ROOT/runtime/a750.lock。状态命令只读，服务按需启动。ACE Music Flash 和 Earshot 使用底座的 audio.bgm 和 audio.sfx，候选素材须独立审核，正式课程禁配乐。
- Playwright 默认启动入口通过 scripts/shared-browser.mjs 解析 COURSE_CHROME_EXECUTABLE、AI_ROOT 下的 Chrome Headless Shell、Playwright 默认缓存。已有显式 Chrome、Edge 通道保留。Remotion 仍使用 .remotion 目录联接。无需为这些入口单独下载 Chromium。
- Explainer 的检查使用 EXPLAINER_PYTHON 或 AI_ROOT 下 ComfyUI 虚拟环境的 Python，仅依赖 NumPy 和 Pillow，不启动模型服务。

## 从预览到可制作场景

模板预览只供选型，禁止将预览 MP4、样例页或原始模板名当成镜头交付。把样板改写为分镜目录中的 index.html，沿用 SPEC.md 和 VERIFY.md。引用 Explainer 的 code_video 镜头在 ShotSpec 中声明以下字段。这里仅为测试数据。

```yaml
validation:
  explainer:
    template: example
    facts: ["Fixture", "142"]
```

template 必须是本机 EXPLAINER_VIDEO_ROOT 或工作区 vendor 目录里存在的模板 ID。facts 逐条列出标题、年份、数值和关键术语，至少两项。它们必须出现在 SPEC、HTML 及 readcheck 的可见文字框采样中。使用 Explainer 原生 READY、DUR、seekTo 和 __EXPLAINER_READCHECK__ 接口。渲染器只接收本地页面路径。当前只支持 16:9 和 9:16，强制重新检查并捕获。短暂出现的关键文字可能未被八次采样覆盖，须核查时序。

人工审核仍需逐镜核对旁白、单位、数据来源、画面语义及额外示例残留。普通 CodeVideo 保留原流程。静帧慢推使用 Remotion 或浏览器浮点 transform。禁止引入整数裁剪的 zoompan 滤镜。

## 共享素材

见 $env:AI_ROOT/contracts/media_library.md。使用 `python -B -X utf8 $env:AI_ROOT/scripts/media_library.py audit` 校验本机素材，候选命令使用项目名 `course`。默认仅预检，候选不得自动混入正式成片。
共享曲库按资产 ID、文件摘要和商用标记筛选。未通过的曲目禁止通过文件名回退。正式课程仍禁用配乐。

## 索引查询

跨库路径检索使用 `python -B -X utf8 $env:AI_ROOT/scripts/media_library.py search 关键词`。详见 $env:AI_ROOT/contracts/media_library.md。课程全文检索使用 `.\CourseControl\.venv\Scripts\python.exe -B -X utf8 scripts/course_search.py find 关键词`。默认读取最近一次索引，新增或修改内容后显式运行同一入口的 sync。assets 和 trace 的 --verify 才核实原件或上游来源。新索引不代表审核通过。
