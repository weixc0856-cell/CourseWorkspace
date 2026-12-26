---
name: course-review
description: 正课阶段门禁与交付前审查。按 T3+ 流水线状态、T3-01 质量基准和 PASS/WARN/FAIL/NOT_RUN 口径逐项给结论，未签核不放行。
---

# 正课门禁审查

## 何时用

每集过阶段门禁前、交课程负责人审阅前、或任何“看起来做完了”的时候。

## 步骤

1. 跑状态：`.\CourseControl\.venv\Scripts\python.exe -B -X utf8 scripts/course_run.py <本集配置> --status`。逐阶段报告：fresh / stale / not run / blocked / no adapter。
2. 口径：`PASS` 必须真跑过；`WARN` 逐条记原因与处置；`FAIL` 退回定位动作；未执行的阶段一律 `NOT_RUN`，不得写成通过。
3. 对照《后续正课制作基准》七类画面任务（读图、机制、力与方向、工程边界、推导计算、对照实验、应用）检查故事板；缺证据、缺原图页码、数据不同源、数字口播不一致，都是 FAIL。
4. 检查门禁：静态分镜审阅页 `review.html` 未由具名的人签署 `storyboard.approval.json` 时，禁止进入 preflight / 配音 / 动效 / 渲染。
5. 列出四项独立结论：数据与证据 / 画面与分镜 / 声音与字幕 / 封装与交付。附实际文件路径与验证命令。
6. 不替负责人签字：`--approve-gate` 只由课程负责人本人执行；AI 只能呈现审阅入口与风险清单。

## 红线

- 不得改测试预期、跳检查、用旧产物顶替、复制 T3-01 的签核。
- 交付/发布签核必须由具名的人完成；本流程的 runner 永不写 approval。
- 有冲突回到原始证据，记录并修正上游，不绕过检查。
