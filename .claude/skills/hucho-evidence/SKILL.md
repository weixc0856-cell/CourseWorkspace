---
name: hucho-evidence
description: Hucho 第五版教材证据检索与事实表核对。为汽车空气动力学正课提取带纸页/PDF 页/图号的原始依据，产出一集可复算的 fact_sheet 与证据清单，不编造引用。
---

# Hucho 教材证据

## 何时用

开写某集 brief、fact sheet、outline 或 storyboard 前；或任何上屏数值、结论、原图需要出处时。

## 输入

- `<content_root>/projects/automotive-aerodynamics/project.yaml`（`production.course` 计划、卡片、claim 索引）
- `<content_root>/runtime/course-content/automotive-aerodynamics/episodes/<ID>/card.yaml` 与 `T3-逐集细排.md`
- `<content_root>/knowledge/hucho-en-5e/pages/`（页级检索）
- 本集 `fact_sheet.json`、`evidence.manifest.json`、`assets/originals/`

## 步骤

1. 读课程卡与逐集细排：锁核心问题、claims、figures、时长与边界。
2. 按页定位原文（纸页与 PDF 页都记）；跨节借图/借数在 `borrow_from` 写明理由。
3. 每条事实写入 `fact_sheet.json`：来源页、图/表号、数值与适用条件、来源类别 `[B] 书 / [C] 跨章 / [E] 工程延伸 / [M] 现代更新`。
4. 原图放在 `assets/originals/`，把 sha256 写入 `evidence.manifest.json`；原图像素不得改动。
5. 查不到就写入待核/阻塞，收窄结论，不猜。

## 红线

- 页码、图号、数值、引文不得编造。
- 教材案例与教学假设分开标注；不以一本书的概数冒充普适常数。
- 输出只写本集目录与 build，不改其他课程。
