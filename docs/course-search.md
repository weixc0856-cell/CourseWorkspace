# 课程检索与回溯

在工作区根目录使用 PowerShell。新窗口需要回溯时先搜关键词和单集标识，再按路径读取原件。当前项目交接、课程卡和证据优先于历史大纲，命中不代表审核通过。

```powershell
.\course-search.cmd find 郁金香
.\course-search.cmd find 付款 --scope lessons/tulip-mania-v2 --limit 5
.\course-search.cmd find EP02 --scope economic-stories
.\course-search.cmd history tulip-mania-v2/shots.json
.\course-search.cmd sync --verify
```

history 返回版本号、首次收录该版本的 UTC 时间、路径、摘要和状态。show 版本号 输出旧稿，diff 旧版本号 新版本号 输出差异。每次运行自动按文件大小和修改时间增量同步。重要改稿前后分别运行 sync，保留两次快照。sync --verify 重新核对全部哈希。未观察到的中间版本无法恢复。

数据库位于内容根 runtime/course-search/catalog.sqlite3，使用 SQLite FTS5 trigram。三个字符起走全文索引，短词扫描。每文件返回首个匹配片段和行号。范围为 projects、runtime/course-content、lessons、imports/research、knowledge 下的教材页及相关文本。跳过原始资料目录、隐藏项、构建缓存和二进制文件。OSINT 上游需另查。删除源文件仍保留历史文本，请按原稿权限保护数据库。历史仅存此库，备份使用 SQLite backup API。库外部只读查询示例

```sql
SELECT path, id, observed, sha256 FROM current_files WHERE path LIKE '%shots.json';
```

## 研究、引用和素材

```powershell
.\course-search.cmd vault tulip-mania
.\course-search.cmd trace src-mint01738 --past
.\course-search.cmd trace 4200 --scope tulip-mania-v2
.\course-search.cmd assets 显卡
.\course-search.cmd assets cos.jpg --verify
```

vault 从 OSINT_RESEARCH_ROOT（默认 工作区所在卷的 ResearchVault）只读查专题来源表与交接统计，另列本地导出清单是否存在。这个命令不审批、不导入、不验证整个包。trace 检索已收录的 claims 和单集 research/v数字.json 中可关联来源的条目。上游链接按专题及来源 ID 实时补充，旧版本只保存当时的课程记录。空来源请回上游核查。

assets 覆盖共享 catalog.json 和单集 assets.json，显示授权说明和存在状态。--verify 核对有登记 SHA256 的本地素材。相同登记哈希提示复用，文字引用只反查已索引课程文本中的 ID 或本集相对路径，不代表已上屏。历史版仅保存清单，不备份二进制素材。

两种查询支持 --past 查看旧快照。用 show 加结果中的版本号看完整原文。on-disk 和 SQL active=1 只说明该文件当前存在，v1、v2 等并存时按项目交接确认采用版本。相同导出和课程副本、同一独立来源组不可重复计证。查询按行限制，必要时调大 --limit。

```sql
SELECT path, rev, observed, item, active
FROM provenance
WHERE topic='newtons-second-bet' AND source='src-mint01738'
ORDER BY rev DESC;
```


## 交付物检索

在仓库根运行 `./course-search.cmd outputs EP02 --scope final` 查看正片和字幕。跨项目集号重复时用 `./course-search.cmd outputs tulip-mania-v2` 限定课程。加 `--verify` 校验清单内带 SHA256 的文件。清单本身、校验表和外层 ZIP 没有清单内摘要。

SQLite 的 delivery_files 按相对路径维护当前交付，读取 deliver/<series>/<slug>/manifest.json。outputs 无需重建全文索引。移动历史文件后运行 `./course-search.cmd sync` 刷新全文检索，历史修订保留。

## Blender 资产复用

从程序仓库根运行以下只读命令。内容根解析沿用 CourseControl。

```powershell
uv run --locked --project CourseControl python -X utf8 scripts/asset_review.py EP06
uv run --locked --project CourseControl python -X utf8 scripts/asset_review.py --pending
uv run --locked --project CourseControl python -X utf8 scripts/asset_review.py --check-blender
```

前两项按入口检索，文件可能有多个复用入口。最后一项检查 Blender-Hardware 的总表、分卷清单、文件存在性和复用登记。它不启动 Blender。模型内部的资产标记、材质、预览和装配需另行回读验证。索引检查不代表课程验收。
