# P3 · DocumentFocus

适用范围为已有原件的单处标注和同一行从左到右的配对。只在独立预览中验证。复用 AnnotatedFigure 的 inlineSize 展示原件，外层 SVG 负责定位，不改变旧课程。未接入任何正片或默认组件注册表。

## 参数与时序

image 传 Remotion public 下的相对路径或 data URI。imageWidth、imageHeight 必须等于原始像素尺寸。source 为短来源，1–48 个字符，实际宽度另查截图。完整出处与许可留在台账。cues 按开始帧排序，左闭右开，不重叠，每条至少 2 帧。anchor 与可选 pair 均用原图左上角为原点的像素坐标 x、y、w、h。配对要求左至右、基线接近、留够箭头间隙。高亮淡入时线段保持完整宽度。不会识别文字，标注框必须覆盖完整词组，须人工核对锚点。

实参示例在 ../../tests/evidence-preview.tsx。合成清单只用于布局回归，不能作为史料。原图区域等比容纳且固定，底部 18% 留给外部字幕。竖屏遇到高度不足画面 46% 的原件时，空间允许则显示原图局部放大。若框过宽导致无放大收益则不显示。不会将竖向配对自动改成横向。

## 独立检查

从 RemotionStudio 目录运行。需要已有 Node 依赖和本机 Chrome。输出目录参数使用实际内容根。无参数仅在本地 runtime 预览。

```powershell
node node_modules/typescript/bin/tsc --noEmit --skipLibCheck --strict --esModuleInterop --jsx react-jsx --target ES2020 --moduleResolution bundler --module esnext tests/evidence-preview.tsx
if ($LASTEXITCODE) { throw 'type check' }
if (-not $env:COURSEWORKSPACE_CONTENT_ROOT) { throw 'Set COURSEWORKSPACE_CONTENT_ROOT first' }
node tests/evidence-check.cjs "$env:COURSEWORKSPACE_CONTENT_ROOT/build/_experiments/p3-evidence"
```

打开 layout.html，保持 viewer.js 同目录。顶部选择版式，可播放或拖动。预览含播放器控件，控件并非成片内容。5 版式分别查第 0、11、12、47、48、70、95、96、107 帧。断言图像比例、标注矩形、连线位置、几何稳定、放大中心、底部预留，另有 9 个无效输入。测试不涵盖 OCR、原件清晰度、实际字幕断行、音画同步与长片审美。

## 预览入口调整

默认 index.html 使用 tests/evidence-film.tsx 和 tests/evidence-film.cjs 构建的独立无声镜头。原五组几何测试入口改为 layout.html。先在 RemotionStudio 执行上方 evidence-check 命令，再运行 uv run --with pymupdf node tests/evidence-film.cjs "$env:COURSEWORKSPACE_CONTENT_ROOT"。仅用于本地预览，依赖已有原片和图录哈希、ffmpeg、ffprobe、Chrome。构建过程不会替换单集内容。保留 film.js、layout.html 和 viewer.js。电影预览中的花谱连线按本页特定原图手工定位，不能替代 DocumentFocus 的参数验收或自动词组识别。素材只供内部复核。

## P3 原文词框交接

在仓库根安装 PyMuPDF，或使用下方 uv 命令临时加载。通过标准输入将以下格式的 JSON 交给 uv run --with pymupdf python -B scripts/document_focus_pdf.py 原件.pdf，使用已核验的 PDF 指纹替换示意值。

```json
{"sha256":"<sha256>","page":1,"source":"Synthetic","duration":60,"phrases":[{"text":"total due next month","start":3,"end":50}]}
```

页码从 1 开始，时间为本镜头帧区间，右端不含。只接受未旋转文字页，按提取顺序匹配完整词，区分大小写和标点。多行按行数平分帧，余帧按整数边界分配。重复、跨块、缺词或每行不足两帧时停止，交人工复核。标准输出的 props 直接传给 DocumentFocus，duration 传给合成时长，lines 与 cues 逐条对应。保留页码和指纹。非零退出禁止下游消费。不可将含整页图像的输出直接写入日志。文字层顺序、清晰度、来源与许可须另审。

在 RemotionStudio 执行 uv run --with pymupdf node tests/document-focus-pdf.cjs 做内存回归，无需单集素材。
