# -*- coding: utf-8 -*-
"""Generate skeleton episode cards for AI Physics & System Engineering shorts series."""

import os
import sys
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

from scripts.resolve_paths import get_content_root

episodes_data = [
    ('EP01', 'S1', '单卡物理墙（芯片与访存瓶颈）', 'CPU 为什么卡死在 5 GHz？', '功耗立方律与硅基散热的热阻天花板', '待重做'),
    ('EP02', 'S1', '单卡物理墙（芯片与访存瓶颈）', 'CPU vs GPU：为什么大模型必须用“人海战术”？', '复杂控制逻辑（低延迟）vs 密集计算阵列（高吞吐）的架构取舍', '规范冻结·黄金样板'),
    ('EP03', 'S1', '单卡物理墙（芯片与访存瓶颈）', '显存带宽墙：为什么显卡算力没满，生成却卡死了？', '算力过剩（FLOPS）与数据搬运（Bytes/s）严重失衡的“内存墙”', '待重做'),
    ('EP04', 'S1', '单卡物理墙（芯片与访存瓶颈）', 'KV Cache 的代价：大模型聊得越长越慢的物理真相', '空间换时间策略下，上下文长度如何线性吃光显存容量与带宽', '蓝图就绪'),
    ('EP05', 'S1', '单卡物理墙（芯片与访存瓶颈）', 'HBM 高带宽内存：为什么它比 GPU 核心还金贵？', '传统 PCB 平面走线的物理极限与 3D 硅通孔（TSV）垂直堆叠', '蓝图就绪'),
    ('EP06', 'S1', '单卡物理墙（芯片与访存瓶颈）', 'AI 芯片的散热极限：当风冷失效，流体力学如何救场？', '高热流密度下的对流换热边界层与微通道液冷工质相变', '蓝图就绪'),
    ('EP07', 'S2', '算力基建与集群（万卡互联与能源）', 'NVLink 与高速互联：几万张显卡怎么才能像一张卡一样工作？', 'PCIe 带宽瓶颈与 GPU 之间点对点高带宽互联的拓扑结构', '蓝图就绪'),
    ('EP08', 'S2', '算力基建与集群（万卡互联与能源）', '分布式训练的三座大山：数据并行、张量并行与流水线并行', '单卡装不下千亿参数时，如何切分模型并控制跨卡通信延迟', '蓝图就绪'),
    ('EP09', 'S2', '算力基建与集群（万卡互联与能源）', '算力的尽头是电力：一座万卡智算中心到底有多耗电？', '芯片功耗、PUE 能源效率比与电网供电容量的物理约束', '蓝图就绪'),
    ('EP10', 'S2', '算力基建与集群（万卡互联与能源）', '推理与训练的算力账：为什么部署大模型比训练更烧钱？', '一次性训练成本 vs 亿级并发推理（Prefill 与 Decode 阶段分离）', '蓝图就绪'),
    ('EP11', 'S2', '算力基建与集群（万卡互联与能源）', '通信掩盖与计算重叠：分布式系统里的“时间管理大师”', '如何让显卡在传输数据的同时不停算，榨干每一毫秒硬件利用率', '蓝图就绪'),
    ('EP12', 'S2', '算力基建与集群（万卡互联与能源）', '容错与断点续训：万卡集群每天必坏几张卡，训练怎么不白跑？', '大规模硬件故障率统计规律与高频 Checkpoint 状态快照机制', '蓝图就绪'),
    ('EP13', 'S3', '智能的几何与架构（神经网络核心原理）', '词嵌入（Embedding）：文字在万维空间里长什么样？', '离散符号向连续高维向量空间的映射，以及余弦相似度的几何意义', '蓝图就绪'),
    ('EP14', 'S3', '智能的几何与架构（神经网络核心原理）', 'Transformer 注意力机制：一句话里的“引力场”', 'Query/Key/Value 矩阵点积如何动态计算词元间的语义关联权重', '待重做'),
    ('EP15', 'S3', '智能的几何与架构（神经网络核心原理）', 'FlashAttention 加速秘籍：不减算力，为何能快 3 倍？', '利用 GPU 片上高速 SRAM 分块计算（Tiling），绕开慢速 HBM 读写', '蓝图就绪'),
    ('EP16', 'S3', '智能的几何与架构（神经网络核心原理）', 'MoE 混合专家模型：为什么 30B 模型能跑出大模型的智商？', '稀疏激活机制与门控路由器（Router）如何在计算量与参数量间解耦', '蓝图就绪'),
    ('EP17', 'S3', '智能的几何与架构（神经网络核心原理）', '位置编码（RoPE）：大模型是怎么分清“我爱你”和“你爱我”的？', '自注意力机制的排列不变性缺陷，以及旋转位置编码的复数几何优雅', '蓝图就绪'),
    ('EP18', 'S3', '智能的几何与架构（神经网络核心原理）', '长上下文的秘密：大模型是如何一口气读完百万字小说的？', '注意力二次方复杂度 O(N^2) 爆炸，以及滑动窗口、线性注意力与外推技术', '蓝图就绪'),
    ('EP19', 'S4', '训练、对齐与压缩（从预训练到端侧落地）', '缩放定律（Scaling Law）：为什么“大力出奇迹”成了科学？', '算力、数据量与参数量的幂律关系，以及预测模型性能的工程确定性', '蓝图就绪'),
    ('EP20', 'S4', '训练、对齐与压缩（从预训练到端侧落地）', '预训练与微调：通才模型是如何变成行业专家的？', '自监督下一词预测（Next-Token Prediction）与监督微调（SFT）的边界', '蓝图就绪'),
    ('EP21', 'S4', '训练、对齐与压缩（从预训练到端侧落地）', 'RLHF 与强化学习推理：大模型是如何学会“慢思考”的？', '人类偏好对齐、奖励模型，以及测试时计算（Test-Time Compute）的推理链演化', '蓝图就绪'),
    ('EP22', 'S4', '训练、对齐与压缩（从预训练到端侧落地）', '量化（INT4/FP8）的魔法：把大模型压小一半，为什么没变傻？', '浮点数精度压缩、权重异常值（Outliers）保护与低比特矩阵乘法加速', '蓝图就绪'),
    ('EP23', 'S4', '训练、对齐与压缩（从预训练到端侧落地）', '知识蒸馏：如何把 600B 巨无霸的“内功”传给 8B 小模型？', '教师模型的软标签概率分布（Logits）与学生模型的特征对齐', '蓝图就绪'),
    ('EP24', 'S4', '训练、对齐与压缩（从预训练到端侧落地）', '端侧本地部署实战：16GB 内存笔记本跑大模型的极限调优', 'GGUF 量化格式、内存映射（mmap）与 CPU/GPU 混合推理的带宽博弈', '蓝图就绪'),
    ('EP25', 'S5', '视觉、视频与多模态（生成式 AI 底层机制）', '文生图（Diffusion）本质：一场可控的“逆向热力学扩散”', '前向加噪（熵增）与神经网络预测噪声逆向还原（熵减）的物理直觉', '蓝图就绪'),
    ('EP26', 'S5', '视觉、视频与多模态（生成式 AI 底层机制）', '潜空间（Latent Space）：为什么 Stable Diffusion 不直接画像素？', '变分自编码器（VAE）将高维像素压缩至低维流形，算力直降几十倍', '蓝图就绪'),
    ('EP27', 'S5', '视觉、视频与多模态（生成式 AI 底层机制）', 'ControlNet 与 LoRA：如何给脱缰的 AI 画师套上缰绳？', '低秩矩阵分解旁路微调（LoRA）与零卷积空间条件控制（ControlNet）', '蓝图就绪'),
    ('EP28', 'S5', '视觉、视频与多模态（生成式 AI 底层机制）', '视频生成（DiT）的时空挑战：为什么 AI 经常画错物理碰撞？', '空间注意力加上时间轴后的计算量级跃迁，以及缺乏因果物理约束的局限', '蓝图就绪'),
    ('EP29', 'S5', '视觉、视频与多模态（生成式 AI 底层机制）', '音频与语音克隆：你的声音是如何变成一串离散 Token 的？', '声学特征编码、流匹配（Flow Matching）与零样本音色克隆的韵律建模', '蓝图就绪'),
    ('EP30', 'S5', '视觉、视频与多模态（生成式 AI 底层机制）', '多模态融合：大模型是如何同时“看懂”图片和“听懂”声音的？', '视觉编码器（ViT）与文本对齐投影层如何把不同感官映射进同一语义空间', '蓝图就绪'),
    ('EP31', 'S6', '世界模型与科学计算（跨界桥梁：通向物理与 CFD）', '世界模型（World Models）：AI 怎样才能真正学会牛顿定律？', '从“统计像素相关性”跨越到“理解三维空间、遮挡与动力学因果”', '蓝图就绪'),
    ('EP32', 'S6', '世界模型与科学计算（跨界桥梁：通向物理与 CFD）', '神经辐射场与 3D 高斯泼溅：AI 如何从几张照片重建三维世界？', '可微渲染、隐式神经场（NeRF）与显式 3D 椭球光栅化的工程效率革命', '蓝图就绪'),
    ('EP33', 'S6', '世界模型与科学计算（跨界桥梁：通向物理与 CFD）', '具身智能的物理鸿沟：为什么机器人叠衣服比写代码难一万倍？', '莫拉维克悖论、Sim-to-Real（仿真到现实）摩擦系数与柔性体力学难题', '蓝图就绪'),
    ('EP34', 'S6', '世界模型与科学计算（跨界桥梁：通向物理与 CFD）', 'PINNs 物理信息神经网络：把偏微分方程写进 Loss 函数', '传统纯数据驱动 AI 的外推失效，与将质量/动量守恒嵌入损失函数的混合求解', '蓝图就绪'),
    ('EP35', 'S6', '世界模型与科学计算（跨界桥梁：通向物理与 CFD）', '神经算子（FNO）：用 AI 在毫秒级预测流体速度场与压力场', '从学习“点对点映射”升级到学习“函数空间算子”，加速气动外形寻优', '蓝图就绪'),
    ('EP36', 'S6', '世界模型与科学计算（跨界桥梁：通向物理与 CFD）', 'AI + CFD 终极边界：AI 能取代传统流体仿真求解器吗？', '高雷诺数湍流、激波捕捉与工程适航认证下传统求解器的不可替代性（收官引流主课）', '蓝图就绪')
]

out_dir = str(
    get_content_root(WORKSPACE_ROOT)
    / "runtime"
    / "course-content"
    / "ai-physics-system-engineering"
    / "episodes"
)
os.makedirs(out_dir, exist_ok=True)

created = 0
for ep_id, s_id, s_name, title, thesis, status in episodes_data:
    if ep_id == "EP02":
        continue  # 黄金样板已存在，不覆盖
    file_path = os.path.join(out_dir, f"{ep_id}.yaml")
    content = f"""schema_version: 1
episode_id: {ep_id}
season_id: {s_id}
season_name: "{s_name}"
title: "{title}"
core_thesis: "{thesis}"
status: "{status}"

metrics_budget:
  target_seconds: 165
  duration_range: [140, 175]
  char_count_range: [500, 580]
  speaking_rate_cpm: 215
  failure_boundary_min_s: 20

visual_spec:
  master_ratio: "16:9"
  vertical_adapter: "9:16"
  palette:
    background: "#FFFFFF"
    text_primary: "#0F172A"
    bottleneck_alert: "#EA580C"
    solution_blue: "#2563EB"
    compute_green: "#16A34A"

engineering_gates:
  hardware_grounding_within_15s: true
  complexity_hygiene: true
  mandatory_failure_boundary: true
  zero_hallucination: true

development_state:
  is_template_ready: false
  script_draft: null
  storyboard: []
"""
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    created += 1

print(f"Successfully generated {created} skeleton cards in {out_dir}")
