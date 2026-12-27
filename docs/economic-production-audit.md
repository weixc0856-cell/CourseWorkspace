# 经济史生产工序盘点 · P0

本表为工程开发顺序，沿用《生产流水线-阶段与中间交付物》和 G0–G7。完成一项工程检查不会改变单集授权。EP01 冻结，EP02 仅供回归。不得运行制作、同步覆盖或发布命令。

|阶段|现有入口与发现|最小增量与验收|
|---|---|---|
|P0 现状|scripts/documentary_handoff.py brief 决定权限。course_pipeline.py 已提供维护入口。pipeline_state.py 管理汽车课概念|确认内容根、状态、旧库可读，保留原验收体系|
|P1 素材|course_search.py 和 course_links.py 在 catalog.sqlite3 建立 provenance。实查当前资产64、主张84、本地线索107。item 有时是来源编号，文件名在 detail.file|只读查询现有视图，校验原件哈希，按路径绑定时段，重复指纹分组。漏标与冲突需回归测试|
|P2 检索|research/screen-leads.json 已有 shot、look_for、review。元数据和素材实体分开|只导出待查需求与已有线索，不能把预告片当成许可。检索不触发下载或换镜|
|P3 组件|RemotionStudio/src/components 有 AnnotatedFigure、ChartOverlay、Chain|先查适配参数、字幕安全区与测试样例，再决定是否加组件|
|P4 导演|episode-v5/shots.json 有帧区间、证据、声音。V6 另有局部绑定表|跨版本区间差异先审查，不按同名文件整段覆盖|
|P5 构建|CourseControl 的 rendering、quality、review 已分层。EP02 review_only.py 首跑可创建基线|回归只读原基线，丢失即报错。增量渲染须用隔离测试集验证|
|P6 交付|course_deliveries.py 和本集 package.py 负责不同环节|目录可查不代表发行许可。独立测试阻断与交付清单，不触发实际封包|

本轮只在工作区开发只读检查。下一工序必须消费上一工序明确的输出。缺口是观察记录，只有另行指定的修改范围才能进入生产。

## 只读回归与复盘

仓库根 PowerShell 下分别运行，各命令输出 JSON。退出 0 仅表示所选检查通过，2 为检查发现异常，其他非零含输入错误。始终 release=false。基线缺失不得重建。

```powershell
$python = '.\CourseControl\.venv\Scripts\python.exe'
$review = 'build/economic-stories/tulip-mania-v2/distribution-v6/review-only'
& $python -B -X utf8 scripts/media_review.py baseline tulip-mania-v2 --baseline "$review/baseline.json"
& $python -B -X utf8 scripts/media_review.py inventory tulip-mania-v2 --shots episode-v5/shots.json --observations "$review/observations.csv"
& $python -B -X utf8 scripts/media_review.py leads tulip-mania-v2 --shots episode-v5/shots.json --observations "$review/observations.csv"
& $python -B -X utf8 scripts/test_media_review.py
```

P1 实测。主台账 10 条，只覆盖 V5 正文 19 个镜头。按规范化相对路径关联同目录 registry.json 后，103 份不同源文件覆盖 122 个正文镜头，哈希一致，未发现同指纹副本。区间为成片帧号，结束不含，不能作为原视频裁切时间。开场观察单列。生成标记由 4 条来源标记与观察表交叉得出，共 20 份。负值表示未发现标记，不能据此推断非生成。镜头 28 保留分段观察，不修改绑定。基线 25 项一致。

P2 只接通已有线索检查。4 条 metadata_only 对应两个研究镜头编号。研究编号与正文 idx 未建立映射，不得猜测对应关系。没有联网抓取和授权裁定。后续先在独立测试数据上验证研究 ID 到分镜的映射、原视频片段范围和许可凭证，再进入组件适配。不得把 P1 的时段覆盖率当作实拍片段库完成度。

复盘。此前把缺口发现、选材和执行合并，导致只靠一张表漏报，还提前启动下载。现在只读脚本不包含下载、改片、签字和发布路径。5 项新增测试及 2 项原关联测试通过。此报告不替代人工审片。

## P1 原片片段索引与 P2 候选复核

接手先运行 documentary_handoff.py economic-stories brief。区分管线开发、只读复核和获准的单集变更。先列本工序的输入、允许写入处、禁止动作、验收和停止条件。技术检查不改变交接状态。基线缺失、指纹变化或上游失败时停止依赖它的操作。当前 EP02 禁止换镜、实配、重渲、封包、重建基线和发布。仅在明确授权范围内恢复。测试用隔离数据，真实回归只读。新窗口依据当前 brief 重新取 context_id。

```powershell
$python = '.\CourseControl\.venv\Scripts\python.exe'
& $python -B -X utf8 scripts/documentary_handoff.py economic-stories brief
if ($LASTEXITCODE) { throw '交接失败' }
& $python -B -X utf8 scripts/media_review.py baseline tulip-mania-v2 --baseline build/economic-stories/tulip-mania-v2/distribution-v6/review-only/baseline.json
if ($LASTEXITCODE) { throw '基线不符' }
& $python -B -X utf8 scripts/source_ranges.py segments tulip-mania-v2 --shots episode-v5/shots.json --fps 24 --query winter
& $python -B -X utf8 scripts/source_ranges.py triage tulip-mania-v2 --shots episode-v5/shots.json --strict
```

segments 复用只读 SQLite 和 inventory。TEMP 表仅存于本进程内存。去掉 --query 查全部，可按文件路径、URL 或 SHA256 片段过滤。first_frame、end_frame 是成片帧号，右端不含。in_s、out_s 是原片秒数。declared 仅表示输入明确且在时长内。estimate_1x 是原速估算。check_retime 或 missing_in 保留空值。不得把估算写回分镜。需 ffprobe。后续若引入缓存，必须按文件指纹、时间轴指纹和帧率失效。

triage 先复核 P1 台账。使用独立的研究编号，不以数字后缀猜测时间轴。可选 --mapping 指向 lesson 内已有的人工映射清单，格式如下，仅为测试示意，不写入 EP02。

```json
{"lesson":"fixture","timeline_sha256":"填写原始shots.json的SHA256","rows":[{"shot":"R-006","source_id":"src-demo","timeline_ids":[9],"basis":"人工对照脚本及分镜的依据"}]}
```

候选来自 research/screen-leads.json。in_seconds 与 out_seconds 是候选原片范围，尚未下载时不可据此断言实际时长。permission_record 可用 file 和 sha256 描述本集内凭证。校验文件存在与哈希，授权条款另审。缺映射、仅元数据、缺范围、权利未知、缺凭证均保留原因。两道命令只输出 JSON。--strict 遇空结果或未决项退出 2。其他输入或探测异常非零。任何返回值都不等于放行。

实测 V5 正文 61 份视频源文件共 64 个片段，49 个原速估算，15 个需复核变速或尾帧补齐。4 条影视候选全部保留，严格检查退出 2。未取得可供自动换镜的片段。下一步仅在隔离样例验证变速曲线、尾帧补齐和原片出点的转换。先通过分段边界与失效测试，再考虑跨集持久化。不得为消除阻断而修改旧片或补造凭证。

测试入口为 scripts/test_source_ranges.py、scripts/test_media_review.py、scripts/test_course_links.py。复盘必须分列已执行、未执行、输入变化和下一步，不能将管线完成度等同于单集进度。

source_ranges.py 两个子命令对 tulip-mania-v2 自动执行原 25 项基线核对，缺失、数量不符、内容变化均停止。其他集不套用 EP02 的基线。此保护仅覆盖这两个检查入口，未改变旧制作工具。

## P1 增量记录 · 变速与可选持久化

新制作任务在 shots.json 视频行记录 source_in，单位为秒。timeline 区间左闭右开。可选 timing 使用一种速度写法，rate 表示每秒成片消耗的原片秒数，curve 是相对镜头起点的帧边界和该点速度。相邻点间速度按时间线性变化，用梯形面积算原片进度。hold_frames 是实际占用的末尾定格帧数，不是滤镜参数允许的最长定格。只支持正向播放，不支持倒放或中间冻结。不得为旧片推填这些字段。

24 fps 的 48 帧样例，最后 12 帧定格。原片从第 1 秒开始，前 36 帧消耗 1.75 秒，计算出点为 2.75 秒。

```json
{"idx":6,"src":"film.mp4","start":0,"end":48,"source_in":1,"timing":{"curve":[[0,0.5],[12,1.5],[36,1]],"hold_frames":12}}
```

恒速可改为 {"rate":0.5,"hold_frames":12}。computed 只表示按参数计算成功，仍计入待核。若同时声明 source_out，须与计算值在一微秒内一致且不超过源片时长。速度非法、区间错位、出点越界立即停止。旧片的 setpts、framerate 和 tpad 不足以证明逐帧采样结果。

segments 默认临时索引。获准的新开发案例才可添加 --cache，EP01 和 EP02 被拒绝。缓存是 runtime/course-search/segment-cache.sqlite3 内可重建的派生索引，不修改 catalog.sqlite3。每组 lesson 和时间轴相对路径仅存最新成功结果。源片哈希、台账、时间轴、fps、探测工具版本和算法代码共同决定命中。查询词不影响构建。命中时仍核对源文件，省去 ffprobe。任一依赖变化重建该时间轴，不承诺单镜头级缓存。数据行缺失触发重建，失败保留旧快照。cache_hit 仅说明复用计算结果，不能证明许可或成片通过。

回归命令（仓库根 PowerShell）
```powershell
$env:PYTHONPATH='scripts'
& .\CourseControl\.venv\Scripts\python.exe -B -X utf8 -m unittest test_source_ranges test_media_review test_course_links
```

本轮复盘。21 项测试通过。持久化仅在隔离临时目录验证，未对正式项目写入缓存。EP02 原 25 项指纹一致，61 个视频源、49 个原速估计、15 个需复核和 4 条待查线索均未变化。下一工序 P2 优先复用既有 SQL 与本地 OSINT 台账验证候选排序、来源去重和证据边界，不自动触发下载或绑定。

## P2 离线检索 · 候选与缺口

先按上文运行 brief 和基线复核。scripts/osint_search.py 对 EP02 还会自动检查原 25 项指纹并读原观察表。SQL 以 mode=ro 打开，复用 inventory、registry 和 triage。读取共享库索引、本集清单、研究目录下的 archive-cut.json、v1.json（可用 --research 选择文件）与 screen-leads.json。新案例需有已入库的 assets.json、分镜及研究清单。此工序不联网、不改库、不下载、不绑定、不发布。

```powershell
$python = '.\CourseControl\.venv\Scripts\python.exe'
& $python -B -X utf8 scripts/osint_search.py tulip-mania-v2 winter --shots episode-v5/shots.json --limit 3
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
'[{"id":"A","terms":["winter"]},{"id":"B","terms":["EP02-006"]},{"id":"C","terms":["scene-01"]}]' | & $python -B -X utf8 scripts/osint_search.py tulip-mania-v2 --shots episode-v5/shots.json --batch --strict
```

批量 ID 仅关联请求，不能转为时间轴 ID。一次载入，逐条检索。按大小写无关的字面子串匹配，需主动提供多语词。多个词会召回部分匹配，完整命中必须由同一素材覆盖全部词。同义替代词建议拆成独立请求。按文件 SHA256 合并，只有唯一对应时才按网址合入线索。保留页码、视频 ID、各条来源、使用限制与证据边界。同网址多指纹保留冲突。优先非生成、无冲突、已校验本地文件，再按覆盖词数与字段权重排序。标题和文件名优先于 URL。未标生成不证明为实拍。凭证哈希仅表明内容一致，条款、范围及人物权利仍需人工审查。

missing_local_terms 给出未被合格本地记录覆盖的词。no_results 表示无结果，no_single_local_match 表示没有一项可覆盖整条需求，review_required 表示仍需复核。--limit 只裁剪候选显示。--strict 任一请求有缺口退出 2，输入或上游异常非零。始终 release=false，不能将退出 0 当放行。

回归记录。169 条输入为去重前记录。winter 返回 3 组，新闻片居首，保留 1949 年不能证明 1637 年拍卖机制的边界。EP02-006 返回 2 条元数据，scene-01 返回 1 条生成素材，不计入完整本地命中。预期严格退出 2。测试命令在上文 unittest 列表加入 test_osint_search，共 28 项通过。仍未做联网检索、语义检索、许可裁定或自动剪辑。后续仅将缺口词传给独立的检索规划工序，未获准不得自动外发稿件或素材。

## P2 缺口规划 · 离线草案

开工仍先读 brief 和本页的基线要求。先查本地，再按缺口规划。scripts/osint_search.py 和 scripts/osint_plan.py 默认共用 scripts/osint_terms.json。旧版纯字面匹配现在同时尝试受控词表的多语言别名。词表键为去空格、casefold 后的需求词，值按语言分组。历史拼写仅作检索线索。标签命中不能证明地点、年代或史实。新增词先核对语义和拼写，避免将私有信息写入词表。

```powershell
$python = '.\CourseControl\.venv\Scripts\python.exe'
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$requests = '[{"id":"A","terms":["winter"]},{"id":"B","terms":["EP02-006"]},{"id":"C","terms":["scene-01"]},{"id":"D","terms":["哈勒姆","拍卖钟"]},{"id":"E","terms":["haarlem","拍卖钟"]}]'
$report = $requests | & $python -B -X utf8 scripts/osint_search.py tulip-mania-v2 --shots episode-v5/shots.json --batch
if ($LASTEXITCODE) { throw '本地检索失败，停止规划' }
$plan = $report | & $python -B -X utf8 scripts/osint_plan.py --limit 3 --strict
$rc = $LASTEXITCODE
if ($rc -notin 0,2) { throw '规划失败' }
$plan | ConvertFrom-Json | Select-Object -ExpandProperty stats
```

同一条需求的多词用于组合同一素材，跨语言同义词通过词表展开。两道命令可用 --vocabulary 指定同一份本地 JSON，词表指纹不一致时必须重查本地。规划只消费本地报告，不重读当前时间轴，跨会话先重跑上游。输入及输出均视为内部工作资料，禁止将整份报告交给外部搜索引擎。

|动作|处理|
|---|---|
|local_review|已有匹配，人工审查，不补搜|
|review_rights|先核对已有文件及使用条件，不补搜|
|needs_public_description|有词未登记或没有共同语言，先人工提炼公开描述。禁止拿原旁白、镜头编号或文件名直接查询|
|review_drafts|只用受控词表生成 Commons 图片和 Internet Archive 搜索预览。--source commons 或 --source archive 可限定来源|

规划不联网。任务 ID 按来源和检索词计算，跨需求保留 requests 列表。--limit 限制本轮草案数，按需求轮流分配，余下标为 deferred。preview_url 仅为未联网验证的预览，不含派发授权。dispatch 和 release 均为 false。严格模式未决返回 2。统计 raw_queries 为展开组合数，deduplicated 为本轮已合并数，不能当作已节省费用。此处无跨批命中或费用估算。

复盘。示例五条需求包含两个合成的同义检索测试，不是新增分镜。25 项基线一致。1 条回到权利复核，2 条待补描述。另 2 条的 12 个组合去重为 6 个，3 个草案、3 个延后。37 项回归测试通过。新增测试覆盖别名本地优先、组合缺口、私有词阻断、词表漂移、去重、预算与来源限制。下一工序应以隔离样例验证候选响应缓存、许可文件版本和失效条件。不得因有草案就下载、改片或放行。

```powershell
$env:PYTHONPATH = 'scripts'
& .\CourseControl\.venv\Scripts\python.exe -B -X utf8 -m unittest test_osint_plan test_osint_search test_source_ranges test_media_review test_course_links
```

## P2 候选缓存与许可凭证版本

只读检查接上一节的 $plan。先核对 brief、原基线与当前检索报告。确认规划命令退出为 0 或预期的 2 后运行。保留原始 JSON，避免 PowerShell 反序列化再编码改变字段。check 从 stdin 读规划，stdout 输出 JSON，网络和自动派发始终关闭。无库时在内存检查。该入口不校验实时分镜，必须使用刚生成的规划。

```powershell
$plan | & $python -B -X utf8 scripts/osint_cache.py check --ttl-hours 168
```

独立派生库位于内容根 runtime/course-search/osint-cache.sqlite3。仅对获准开发案例使用 import-local --batch 文件路径，仍从 stdin 输入对应规划。冻结第一集及只读第二集禁止导入。文件由已取得的本地候选元数据和凭证组成，不接受远程下载。只给经审核的本地资料使用。凭证存为 SQLite 原始字节，避免带入个人或无关文件。每个凭证不超过 8 MiB。默认不建库、不导入。

批次样例为字段示意。plan_sha256 取 check 返回的 plan_sha256，task_id 取当次 draft 的 id。observed 及可选 expires 须含时区且精确到秒。proof 可省略，记录为 missing。实际文件相对批次目录，禁止越界。

```json
{"plan_sha256":"<规划指纹>","responses":[{"task_id":"<查询ID>","observed":"2026-01-01T00:00:00Z","candidates":[{"title":"测试资料","url":"https://example.org/item","boundary":"仅可说明场景","rights":"待核","proof":{"file":"proof.txt","sha256":"<凭证指纹>","scope":"仅本次研究","expires":"2027-01-01T00:00:00Z"}}]}]}
```

同一查询和时间戳仅允许相同内容幂等重放。新版本追加保留旧记录，凭证按内容去重。一条失败整批回滚。查询取最新快照，失效时不回退。miss、stale、version_changed 分别表示无缓存、时效异常、词表或适配版本改变。hit 及 empty_hit 分别为有结果与空结果的有效快照。默认 168 小时仅是检索结果新鲜度，与许可时限分开。凭证 missing、damaged、expired 或 hash_match 均不能自动认定权利，跨集复用需重新核查。cache_hit_ratio 包含有效空结果，分母为全部任务含 deferred。不可当作素材采用率或成本节省。

复盘。隔离库验证跨集、时效、版本、错误回滚、损坏、重复及保护。46 项测试通过。EP02 只读回归 25 项指纹一致，6 个任务均未命中，未建立正式缓存。未联网、未下载、未渲染。下一步先在隔离数据验证来源响应格式归一化与错误分类，避免把服务异常存成空结果。不得将待核任务自动派发。

```powershell
$env:PYTHONPATH = 'scripts'
& .\CourseControl\.venv\Scripts\python.exe -B -X utf8 -m unittest test_osint_cache test_osint_plan test_osint_search test_source_ranges test_media_review test_course_links
```

## P2 来源响应适配与错误隔离

scripts/osint_response.py 只接收已保存在本地的响应。沿用本页的 $plan（原始 JSON）。不访问预览网址。preview_url 属于人工浏览入口，HTML 不能作为 API 结果。当前只验证了合成的首页 JSON 契约，未连线验证服务。不得自动发出查询或把整份规划附给来源。

```powershell
$normalized = $plan | & $python -B -X utf8 scripts/osint_response.py --captures $captureFile
$rc = $LASTEXITCODE
if ($rc -eq 2) { $normalized | ConvertFrom-Json | Select-Object -ExpandProperty errors }
if ($rc -ne 0) { throw '停止本批次，不导入缓存' }
```

$captureFile 为 UTF-8 JSON 文件。plan_sha256 来自 osint_cache.py check，task_id、provider 和 query 按同一规划的 draft 逐项匹配。observed 为含时区的整秒。body 是原始 JSON 文本字符串。下例仅展示字段，不能直接导入。

```json
{"plan_sha256":"<规划指纹>","captures":[{"task_id":"<草案ID>","provider":"commons","query":"<草案词>","observed":"2026-01-01T00:00:00Z","http_status":200,"body":"{\"query\":{\"searchinfo\":{\"totalhits\":0},\"search\":[]}}"}]}
```

Commons 使用 query.searchinfo.totalhits、query.search 数组，仅接收 ns=6 的 File 标题。Archive 使用 responseHeader.status=0、response.start=0、numFound 与 docs，要求 identifier 和 title。只构造来源详情页，默认无许可结论。超时用 transport_error=timeout。状态 429、超时、服务不可用标记可重试，不实际重试。访问拒绝、服务警告、解析错误、首屏计数矛盾、任务错配均须复核。一条失败整批不输出可导入结果。退出 1 为输入或规划错误，2 为响应错误。0 也需人工复核，禁止自动接 import-local。

缓存契约 offline-v2 覆盖前文旧规则。空候选必须有 confirmed_empty、零总数、零返回数和响应摘要。无来源证据的空数组拒绝导入。返回部分条目为 partial_hit，不计入完整命中。旧版本快照保留但标为 version_changed。仅保留原文 UTF-8 摘要和计数，不代表原文或授权已获外部核实。手工正向候选仍可走原入口。

回归使用 scripts/test_osint_response.py 合成样例。55 项通过，包含批次失败保留旧缓存。EP02 的 25 项指纹一致，6 个任务均未命中，无正式缓存、无外发。后续真实服务验证需要独立安排。

```powershell
$env:PYTHONPATH='scripts'
& .\CourseControl\.venv\Scripts\python.exe -B -X utf8 -m unittest test_osint_response test_osint_cache test_osint_plan test_osint_search test_source_ranges test_media_review test_course_links
```

## P3 现有组件初查

[外部制作能力注册表与复现](../integrations/README.md)提供四仓库固定快照、静态检查和隔离接口测试。仅供候选评估，不改变单集授权。

P3 选型与 P5 跨批次回归见[多风格生产与项目组评审计划](economic-style-review.md)。待人工评审，未改变单集权限与基线。

先复用 RemotionStudio/src/components/AnnotatedFigure.tsx 的 inlineSize 和原图坐标标注，验证横竖原件、不同比例容器与字幕安全区，再评估是否需要 DocumentFocus。chapter/EvidenceScene.tsx 使用课程场景外框，short/PaperHighlightBox.tsx 是短片组件，不能直接推定适合长片。Chain.tsx 与 MechanismDiagram.tsx 为封装入口，需继续读 CardScene 和 MechanismScene 的实际实现。MotionImage.tsx 支持推拉，不能用机械运动绕过静图复审。上述仅为源码盘点，未验收视觉效果。下一步使用独立测试数据验证，不改第二集。

## P3 首项验证 · DocumentFocus

组件与接口见 [使用说明](../RemotionStudio/src/evidence/README.md)。独立预览在内容根 build/_experiments/p3-evidence/index.html。旧 AnnotatedFigure 的 inlineSize 分支只显示 spotlight 叠层，因此复用其原图部分，另加同排配对与蓝线。未改旧组件或正片。首次几何检查通过后人工发现竖屏横页数字过小，增加原件局部放大并重测。定向 TypeScript 检查、5 版式共 45 个浏览器采样、9 组非法输入均通过，EP02 的 25 项指纹一致。尚未验证真实文献字词边界，不得据此放行。后续先验完整词组锚点和多行材料，再开发金融机制组件。

## P3 预览复盘

几何测试清单只用于验证，不作为默认审片画面。build/_experiments/p3-evidence/index.html 现展示 20.5 秒实际素材的调查过程。layout.html 保留五组测试。静音预览以 1949 年影像建立场景，转入 1637 年花谱上的两行标价，结尾追问收款证据。原件仅 729 像素宽，不作高清承诺。未进行实配或发行。镜头为独立编排，手工锚点尚未自动化。后续审片优先检查连续播放的观看体验，再查几何指标。

## P3 独立预览第二剪

同一 index.html 更新为 27 秒无声预览。8.5 秒起对照 Viceroy 花形与整页，切到两行手写重量和标价。翻书为 Mixkit 4723 示意。馆藏目录 wur.pdf 第 4 页按原文定位售出与后添两处，不能据此确认收款或否认成交。构建时从 RemotionStudio 运行 node tests/evidence-film.cjs <content_root>，依赖工作区 runtime/ep02-tools 下的 PyMuPDF。浏览器检查连续播放并采样五帧。手稿坐标仍为人工标注，未实配，未做实体大屏审片。仅限独立实验。

## P3 完整词组与跨行标注

输入为已核验指纹的文字 PDF、页码、短来源、短语和本镜头帧区间。scripts/document_focus_pdf.py 输出原页、分行词框、时序和追溯信息。接口见 RemotionStudio/src/evidence/README.md。运行 RemotionStudio 下的 node tests/document-focus-pdf.cjs，合成 PDF 两行坐标与独立文本搜索一致，10 个拒绝用例及三种布局通过。EP02 只读基线 25 项一致。尚未接通上游自动派单，未验证真实多栏阅读顺序、扫描件 OCR、视觉审片或发行许可。下一步先用隔离任务验证上游素材记录到组件输入的传递及失败阻断，再扩展金融机制组件。

## P2 到 P4 复用优先与视频剪辑清单

先按叙事目标查已有素材和缓存。原片展示动作，原书页和原文承担举证，金额关系难以直接展示时再用组件。按镜头记录主体、动作、时代、用途和是否为示意，作为 required 必选标签。构图、景别、运动方向等放 preferred。相符时优先公共领域和 CC0，再查 CC BY 与其他明示许可。保留作者自己的调查、讲解和剪辑理由。

检索入口包括[国会图书馆公共领域影片](https://www.loc.gov/free-to-use/public-domain-films-from-the-national-film-registry/)、[馆藏专题](https://www.loc.gov/free-to-use/)及[古登堡计划文字使用说明](https://www.gutenberg.org/policy/permission.html)。逐项记录版本、地区、页码或时间码，另核配乐、译本与修复版本。免费播放不能代替授权。对照 [YouTube 许可说明](https://support.google.com/youtube/answer/2797468?hl=en)和 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 保留标题、作者、来源链接、许可链接及改动说明。剪辑表只供内审。

1. python -B scripts/reuse_priority.py notes.json 从标准输入消费 osint_cache.lookup_cache 的 JSON。notes 按候选 URL 索引，字段 kind（video、book、text、image）、basis（public_domain、cc0、cc_by、other）、rights_url、author、locator、conditions。输出每项任务内的待核顺序，缺许可链接按未知处理。仅处理 hit 与 partial_hit。不得从站点名称推定授权。
2. 人工核对本地文件、内容和使用范围。python -B scripts/clip_plan.py brief.json 素材根 从标准输入消费 source_ranges.py segments 的成功结果。brief 格式见 scripts/test_clip_plan.py 的 job。lesson 与 timeline_sha256 必须匹配。reviews 用 idx、sha、url 绑定片段，记录标签、署名、凭证路径及指纹，scope 仅 internal_preview。估算范围须另提供原片 reviewed_range_s。清单按原速、统一 fps 后的左闭右开帧区间计算，不能复原变速。按镜头顺序贪心选取，避免同源重复区间，缺口返回 2 且 edits 为空。人工审核输入不证明凭证有效期或许可覆盖，URL 候选到本地片段仍需人工关联。
3. 仓库根运行 python -B scripts/test_clip_plan.py。隔离测试用合成视频经真实索引、选段、FFmpeg 裁切与拼接，逐帧检查 24 帧颜色顺序。测试代码不接受正式片源。尚未验证真实内容匹配、声音接点、书页自动定位或长片节奏。

EP02 只读检查发现视频区间 64 段，49 段原速估计，15 段待核变速。该数字不含静态镜头。未下载、改片、封包或发布。下一步用隔离数据打通候选 URL、原件指纹与书页定位的关联。

## OSINT 复用检索升级 offline-v3

沿用 osint_search、osint_plan、osint_response、osint_cache。先复用已有命中。缺口任务的 reuse_routes 提供 Commons 视频、PDF、图像和 Internet Archive 影片、文字、图像检索入口。入口为人工查询链接，不增加外发次数或自动派发 deferred。保留原始检索任务与预算。新旧计划指纹不同，旧缓存保留，须按新版本核对。

响应适配器保留载体提示及 Internet Archive 返回的 creator、licenseurl、rights。reuse_priority.py 接收空对象 {} 也可按明确的 CC0、公共领域标记、CC BY 链接初排，人工注记优先。provider_hint 为来源自述，不能替代凭证、授权与地域核查。Commons 文件扩展名只推测载体。未验证在线命中率与真实馆藏许可。优先使用已有原片、原书、原文与既有剪辑工具，只对未覆盖的证据表达开发组件。

## 上游 ResearchVault 原件复用

从 工作区所在卷的 Project/OSINT 运行 uv run --no-sync osint reuse-catalog 项目ID。按该仓库 README 将成功返回的 JSON 保存到独立审查目录。给 scripts/osint_search.py 的现有查询追加 --reuse-catalog 快照路径，可重复传入多个项目。查询先合并原件指纹，再走已有词表、排序和缺口检查。匹配分相同优先公共领域。只在研究库出现时仍保留本地缺口，禁止自动下载、复制或使用。检查原件、来源版本、定位及传播许可后再安排剪辑。快照失效需从上游重新导出。

隔离测试完成上游真实 BundleStore 合成入库、验证、导出与下游检索。上游 15 项、下游 OSINT 36 项通过，EP02 基线 25 项一致。没有访问真实研究项目或执行在线抓取。

## P2 默认先查 OSINT（取代手工传快照的前置步骤）

旧路径只在传 --reuse-catalog 时读研究原件，未纳入候选来源。规划器只检查课程本地缺口，研究库单独命中仍会生成外搜草案。

沿用上文 scripts/osint_search.py 命令。交接及基线检查后，每次调用默认在 工作区所在卷的 Project/OSINT（可用 OSINT_REPO_ROOT 指定）运行 uv run --offline --no-sync osint reuse-inventory。批量请求共用一次清点。上游按自身配置读取 ResearchVault。项目目录缺失、账本缺失、校验失败、超时或命令不可用时停止。--reuse-catalog 仅作补充。旧搜索报告须重跑。osint_inventory.projects 记录资产、线索计数及警告，overlap 区分同指纹、仅网址相同与未匹配。清点摘要用于追溯，不代表签名或许可。

默认优先复核已存在的本地原件。仅研究库原件完整匹配时转 review_vault，保留本地缺口，核实实际内容和使用范围。vault_lead 是未获批线索，不充当原件。无完整匹配才生成公开检索草案。未授权不主动下载或换镜。独立的剪辑清单测试仍只消费隔离数据。

回归：上游 16 项、下游 OSINT 38 项、隔离剪辑 2 项通过。EP02 的 winter 查询触发 review_rights，零外搜、零下载。14 条线索中 5 条与本地文件网址重合，9 条未匹配。25 项基线一致。未核实实际使用许可或在线来源状态。

## 2026-12-21 本轮任务归档

作者要求停止本轮工作。保留两仓库代码、既有独立试片、审片版与原基线。此记录只归档本轮任务，不改变单集状态、作者验收或发布授权。不自动续做。

已完成 OSINT 研究库前置查询、只读候选匹配、隔离剪辑和文献标注测试。EP02 上次核对 25 项基线一致。研究库郁金香项目有 14 条待核来源、0 份已入库原件。5 条来源网址与课程文件重合，尚未确认同一原件。

未完成现代摘花、起球、买家操作素材的逐镜与许可核实。1949 年花市影像只抽查了部分画面。未完成新版整集、实配、作者验收或发布。最后一轮检索停止，未下载或换镜。
