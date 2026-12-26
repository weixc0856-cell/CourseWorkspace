# 经济与金融史 · 维基 + OSINT 协同生产框架

- **定位**：经济史 / 金融史纪录片与专题课程的标准化轻量生产流程。
- **核心原则**：**能用现成资料就用现成资料**——先通过 OSINT 与本地库复用已有研究资产，再以维基百科（优先英文主条目）作为结构化事实骨架与 Wikimedia Commons 素材索引，减少重复发散检索与 Token 消耗。
- **前置边界**：开工前仍须按 [AGENTS.md](../AGENTS.md) 与 [工序与回归入口](economic-production-audit.md) 执行 `scripts/documentary_handoff.py economic-stories brief` 核对单集授权；冻结集只读，未获准不得自动下载、换镜、重渲、封包或发布。

---

## 一、四步标准流程

### 1. OSINT 与本地库存摸底（先复用，零发散）
- **入口**：`scripts/osint_search.py`
- **动作**：批量检索前默认调用上游 OSINT 的 `reuse-inventory`，并比对本地课程库（`catalog.sqlite3`、单集 `assets.json`、`research/` 清单）。
- **产出**：
  - 已命中本地原件且权限清晰 → 直接复用（`local_review` / `review_rights`）。
  - 仅在研究库命中 → 核对原件与使用范围（`review_vault`）。
  - 确认缺口词 → 转下一步与 `scripts/osint_plan.py` 处理。

### 2. 维基百科定向取证（单次定骨架 + 抓图源线索）
- **优先源**：英文维基百科（`en.wikipedia.org`）主条目及核心关联子条目，必要时辅以中文维基对照术语。
- **提取内容**：
  1. **事件时间线与关键节点**：年份、地点、核心人物、机构与制度变更。
  2. **核心数据与事实清单**：价格、利率、发行量、危机起止节点等，并同步记录对应维基脚注（References）编号。
  3. **Wikimedia Commons 图像/文献线索**：直接收集条目内嵌与关联分类下的历史版画、票据、人物肖像、地图与报纸扫描件 URL。
- **Token 控制规则**：定向拉取目标词条正文与参考目录，不做多轮宽泛网页发散搜索；已有 OSINT 原件覆盖的节点不再重复查维基。

### 3. 轻量一手复核与授权核验（守住纪录片底线）
- **事实复核**：维基百科作为**骨架与线索索引**，不直接充当终审史料。凡进入旁白或数据图表的**关键统计数字、原始引语、因果定论**，须顺着维基 References、OSINT 档案或 Internet Archive 原件核对一手出处。
- **授权核验**：Wikimedia Commons 素材不能默认全免，入库前须按 [economic-production-audit.md](economic-production-audit.md) 记录 `rights`（如 Public Domain / CC0 / CC-BY-SA）与 `permission_record` 指纹，确认是否需要署名或存在地域限制。

### 4. 剧本 → 导演分镜 → 视频为主的动态整合 → 渲染交付
- **视频优先原则（拒绝静态幻灯片）**：
  - **B-roll 一律优先用真实视频素材**（Wikimedia Commons / Internet Archive 的现代实拍视频或历史新闻片），不拿多张静态照片 2–3 秒硬切充当“图片轮播”。
  - **历史档案/画作必须做“动态运镜 + 局部高亮”**：展示花谱、版画、账本原件时，用平滑推拉摇移（rostrum camera）+ 局部框选高亮 + 纸张/画框景深，配合 `xfade` 叠化/擦除/时间标尺转场，而不是干巴巴贴整张静图。
  - **机制与数据用真动效组件**：用 `RemotionStudio` 动画组件（如 `AnnotatedFigure`、`ChartOverlay`、`Chain`、`BigDate`）逐帧驱动折线、节点和数字高亮，并加 J-cut/L-cut 声画衔接。
- **缺口兜底**：仅对维基与 OSINT 均未覆盖的镜头，使用 `scripts/osint_plan.py` 生成 Commons / Internet Archive 受控检索草案（优先筛 `video` 路线）。
- **交付与审片**：沿用 `scripts/documentary_package.py` 与既有渲染/审片流程，过程文件写入 `build/<项目ID>/<slug>/`，审片交付写入 `deliver/<项目ID>/<slug>/`。

---

## 二、适用范围与交接提示

- **后续金融史重制 / 新开单集**：直接按上述 1 → 2 → 3 → 4 顺序执行，每个阶段只向下一阶段传递已落盘的清单（库存报告、维基事实与图源清单、复核记录、分镜绑定表）。
- **不改变既有保护规则**：EP01 冻结、EP02 只读回归及原 25 项基线保护维持不变；本框架不替代人工审片与作者放行签字。
