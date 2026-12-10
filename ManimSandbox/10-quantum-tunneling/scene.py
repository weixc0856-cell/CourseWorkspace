from __future__ import annotations

import numpy as np
from manim import (
    Scene, config, VGroup, Text, MathTex, Line, Rectangle, Arrow,
    UP, DOWN, LEFT, RIGHT, FadeIn, FadeOut, Write, Create, Transform,
    always_redraw, ValueTracker, FunctionGraph, interpolate_color
)

# Dark engineering theme
BG_COLOR = "#07090e"
CYAN = "#38bdf8"
ORANGE = "#ff7a1a"
RED = "#ff3b30"
WHITE = "#f6f2ea"
MUTED = "#8a90a3"

config.background_color = BG_COLOR
config.pixel_width = 1920
config.pixel_height = 1080
config.frame_rate = 60

class QuantumTunneling(Scene):
    def construct(self):
        # 1. Header & Context
        tag = Text("QUANTUM MECHANICS · 1.2nm BARRIER", font="Geist", font_size=20, weight="BOLD", color=RED)
        tag.to_corner(UP + LEFT, buff=0.8)

        title = Text("Gate Oxide Quantum Tunneling & Voltage Wall", font="Geist", font_size=38, weight="BOLD", color=WHITE)
        title.next_to(tag, DOWN, aligned_edge=LEFT, buff=0.2)

        sub = Text("栅极氧化层原子尺度极限 · 电子概率波穿透势垒 · 静态漏电指数级核爆", font="Noto Sans SC", font_size=20, color=MUTED)
        sub.next_to(title, DOWN, aligned_edge=LEFT, buff=0.15)

        self.play(FadeIn(tag, shift=UP*0.2), FadeIn(title, shift=UP*0.2), FadeIn(sub, shift=UP*0.2), run_time=1.0)

        # 2. Coordinates & Potential Barrier
        base_y = -1.2
        baseline = Line(LEFT * 6.5 + UP * base_y, RIGHT * 6.5 + UP * base_y, stroke_color=MUTED, stroke_width=2)
        self.play(Create(baseline), run_time=0.6)

        # Barrier width tracker: shrinks from 3.0nm to 1.2nm
        barrier_width_tracker = ValueTracker(2.6)

        # Potential barrier V0
        barrier_rect = always_redraw(
            lambda: Rectangle(
                width=barrier_width_tracker.get_value(),
                height=3.6,
                fill_color=ORANGE,
                fill_opacity=0.22,
                stroke_color=ORANGE,
                stroke_width=3
            ).move_to(np.array([0.0, base_y + 1.8, 0.0]))
        )

        v0_label = Text("SiO₂ 栅氧层势垒 V₀ = 3.1 eV", font="Noto Sans SC", font_size=18, color=ORANGE, weight="BOLD")
        v0_label.move_to(np.array([0.0, base_y + 3.8, 0.0]))

        d_label = always_redraw(
            lambda: Text(
                f"d = {barrier_width_tracker.get_value() * 0.7:.1f} nm (~5 原子)" if barrier_width_tracker.get_value() < 2.0 else f"d = {barrier_width_tracker.get_value() * 0.7:.1f} nm (安全区)",
                font="Geist",
                font_size=18,
                weight="BOLD",
                color=RED if barrier_width_tracker.get_value() < 2.0 else ORANGE
            ).next_to(barrier_rect, DOWN, buff=0.25)
        )

        left_region = Text("多晶硅栅极 (Metal Gate)", font="Noto Sans SC", font_size=20, color=MUTED).move_to(np.array([-4.2, base_y - 0.5, 0.0]))
        right_region = Text("硅衬底沟道 (Substrate)", font="Noto Sans SC", font_size=20, color=MUTED).move_to(np.array([4.2, base_y - 0.5, 0.0]))

        self.play(
            FadeIn(barrier_rect),
            FadeIn(v0_label),
            FadeIn(d_label),
            FadeIn(left_region),
            FadeIn(right_region),
            run_time=1.0
        )

        # 3. Wavefunction Simulation Tracker (Phase)
        t_tracker = ValueTracker(0.0)

        # Dynamic Wavefunction Graph
        def wave_func(x):
            bw = barrier_width_tracker.get_value()
            x0 = -bw / 2
            x1 = bw / 2
            k = 7.0       # Incident wavevector
            kappa = 2.2   # Decay constant inside barrier
            phase = t_tracker.get_value() * 12.0

            # Attenuation factor at exit
            decay_factor = np.exp(-kappa * bw)

            if x < x0:
                # Incident + partial reflected wave
                inc = np.cos(k * (x - x0) - phase)
                ref = 0.65 * np.cos(-k * (x - x0) - phase)
                return base_y + 1.2 + 0.6 * (inc + ref)
            elif x <= x1:
                # Exponentially decaying wavefunction inside barrier
                decay = np.exp(-kappa * (x - x0))
                return base_y + 1.2 + 0.6 * 1.65 * decay * np.cos(-phase)
            else:
                # Transmitted tunneling leakage wave
                trans = decay_factor * 1.65 * np.cos(k * (x - x1) - phase)
                return base_y + 1.2 + 0.6 * trans

        wave_graph = always_redraw(
            lambda: FunctionGraph(
                wave_func,
                x_range=[-6.2, 6.2, 0.02],
                color=CYAN if barrier_width_tracker.get_value() >= 2.0 else RED,
                stroke_width=4
            )
        )

        wave_label = Text("电子波函数 ψ(x) · 几率波撞击势垒", font="Noto Sans SC", font_size=18, color=CYAN, weight="BOLD")
        wave_label.move_to(np.array([-3.8, base_y + 2.4, 0.0]))

        self.play(Create(wave_graph), FadeIn(wave_label), run_time=1.2)

        # Phase 1: Barrier is thick, transmitted wave is negligible
        self.play(t_tracker.animate.set_value(1.0), run_time=1.5)

        # 4. Squeeze barrier down to 1.2 nm (~5 Atoms)
        leakage_alert = Text("⚠️ 势垒仅剩几颗原子厚度 · 发生直接量子隧穿！", font="Noto Sans SC", font_size=24, color=RED, weight="BOLD")
        leakage_alert.move_to(np.array([0.0, 2.5, 0.0]))

        formula = MathTex(r"T \approx \exp\left( -2 \kappa d \right) \quad \implies \quad I_{\text{leak}} \propto \exp\left( -2 \kappa d \right)", font_size=34, color=WHITE)
        formula.next_to(leakage_alert, DOWN, buff=0.3)

        self.play(
            barrier_width_tracker.animate.set_value(1.2),
            t_tracker.animate.set_value(2.2),
            FadeIn(leakage_alert, shift=UP*0.2),
            Write(formula),
            run_time=2.8
        )

        # 5. Massive Leakage & Voltage Lock
        volt_box = Rectangle(width=10.5, height=1.0, fill_color="#18141c", fill_opacity=0.9, stroke_color=RED, stroke_width=2)
        volt_box.move_to(np.array([0.0, -3.1, 0.0]))

        volt_text = Text(
            "物理死线：静态漏电导致功耗暴涨 · 供电电压彻底锁死在 1.0 V 附近，再也降不下去了！",
            font="Noto Sans SC",
            font_size=20,
            weight="BOLD",
            color=WHITE
        )
        volt_text.move_to(volt_box.get_center())

        self.play(
            t_tracker.animate.set_value(3.8),
            FadeIn(volt_box),
            FadeIn(volt_text),
            run_time=2.5
        )

        self.wait(1.0)
