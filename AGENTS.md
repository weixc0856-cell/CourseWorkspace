# CourseWorkspace 制作入口

- **三维资产与 AI 系列** 策划、分镜、建模前先在仓库根运行 `.\CourseControl\.venv\Scripts\python.exe -B -X utf8 scripts/asset_review.py`，再用同一命令加关键词或集号查原件。读内容根 `asset-library/reuse.json` 和项目存在的 `ASSET_REVIEW.md`。先列可复用项、待核实项和缺口。扫描失败或未命中时查历史工程与生成脚本。新增或改造后登记来源、入口、用途、限制和候选集，复跑检查。候选用途不代表已采用或获准重制。

开始课程策划、撰稿、分镜、制作或验收时，先按 [课程分层](docs/课程开发管线-分层架构.md) 定位内容根。读取 `projects/<course_id>/project.yaml`、项目 README、当前课程地图和对应课程卡。制作规则随项目交接，不能只依赖聊天记录。

- **汽车空气动力学** 从 T3-02 起所有专题都遵循 `production.course.production_reference` 指定的项目指南和 T3-01 正课 `final-v2`。先看指南列出的成品和逐镜证据。沿用教学方法、浅色母版、英文声线、数据绑定、底部安全区与验收流程。内容、证据、时长和动作数按本集重新确定。早期课件及样片仅供追溯。T2-19 及之前为历史兼容区，禁止清理、迁移和重跑。
- **书籍拆解** 先读内容根 `templates/render-standard/书籍拆解课程制作指南.md`。用本学科证据说明问题、边界、关键动作和验收答案。无需照搬汽车课符号、算例或画面。
- **系列目录** 三个项目新增交付写入 deliver/<项目ID>/<slug>/，过程文件写入 build/<项目ID>/<slug>/。按项目 ID 分类，独立试作归 _experiments。两个根目录禁止建立逐集联接和快捷方式。历史保护仍适用于系列内原件。新增目录后运行 python -B scripts/series_catalog.py 刷新两个入口。
- **经济史纪录片** 从仓库根运行 `python -B -X utf8 scripts/documentary_handoff.py economic-stories brief`，临时文件写入 brief 指定的 build，审片包通过 scripts/documentary_package.py 写入 deliver，禁止在 lessons 内生成分发包。按内容根项目的 `HANDOFF.md`、`handoff.json`、`START.md`、`SOP.md` 接手。新窗口先核实当前集、阶段、证据和允许范围。冻结集只读，暂停集须作者明确恢复。禁止把自检通过、生成简介或其他集验收当作本集放行。
- **开工和放行** 按 [母版与合成前检查](README.md#t3-默认母版) 预演建课。保留项目引用与每集自己的证据。先审静态分镜，再做实际配音、字幕和关键帧预检，输入变化须重验。禁止替作者签字、沿用样课验收结果或擅自发布。

- 经济史工业化任务先读 [工序与回归入口](docs/economic-production-audit.md)，再按 brief 核对授权。开发管线与改单集分开。未明确指定改单范围时只用隔离测试数据和只读回归，禁止因缺口自动下载、生图、换镜、重渲、封包或改基线。每道工序分别报告输入、产物、测试和未验证项。

- 经济史选材先从 scripts/osint_search.py 发起批量检索。它默认调用上游 OSINT 的 reuse-inventory，再查课程库。上游失败须排查，不能当成无素材。先核对 osint_inventory、原件和候选线索，再用 scripts/osint_plan.py 处理缺口。权限与工序边界见 docs/economic-production-audit.md。
- 经济与金融史新集资料落实与剧本编排遵循 [维基 + OSINT 协同生产框架](docs/经济与金融史-维基OSINT协同生产框架.md)：OSINT 先复用、英文维基定骨架与 Commons 线索、核心数据与授权复核后再写本绑定渲染。
