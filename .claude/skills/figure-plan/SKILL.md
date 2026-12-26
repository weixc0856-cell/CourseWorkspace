---
name: figure-plan
description: 画面与证据规划。为每个讲述动作指定证据、原型与可观察状态，保证原图零篡改、对比同尺度、来源行真实，产出可审阅的静态分镜。
---

# 画面与证据规划

## 何时用

写 outline、storyboard 或静态分镜页之前；每新增/修改一张主画面时。

## 步骤

1. 每个画面/动作先回答：它替哪句话干活？观众看到什么变化？答案不写 `淡入`、`展示图片`。
2. 选定知识原型之一（hero / editorial / annotated / comparison / process / data），一页一个主张；别用同一模板套全场。
3. 证据：优先原书图（`base_image`，暖白纸面 `#EDE7DA` 面板 + 细边框 + 投影，原像素不动，只叠高亮/标签）；无原书图时写明 `formula_animation | summary_card | no_book_figure` 理由。`Schematic · no external source` 只用于原创示意。
4. 对比页固定视角、比例和坐标；图高、箭头长度由数据表生成，不在 SVG 写死像素。
5. 每页左下出 Source 行（作者、书名、版次、节、图/表号、页码）；无来源不出数据。
6. 写到 `pages.md` / storyboard，生成 `review.html` 并跑布局检查（`node check.cjs <build>`），再交负责人逐页审。

## 红线

- 原图禁止反相、去白底、改线色。
- 手画物理机制必须给理由；示意图过“三问”：车头与气流方向、场量相对车身位置、图注数值与图形一致。
- 红色之外的语义色一页 ≤2；底部 160 px 留给合成层。
