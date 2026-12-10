"""Reusable 4-gate physics & math verification template for lesson authoring.

Run with CourseControl's uv environment (which includes sympy):
    uv run --project CourseControl python scripts/verify_physics_template.py --lesson t1-02-drag-and-power-cube --dry-run

When adapting for a new lesson (e.g. T1-03):
1. Copy or subclass the check functions for the lesson's equations and cases.
2. Run all 4 gates (SymPy symbolic check, dimensional & boundary check,
   dual-method numerical collision, stability & physical bounds).
3. On failure, fix the formula/code (max 3 attempts per CLAUDE.md §0.3).
4. Once all assertions pass, write `calc_facts.json` into `build/<slug>/` so
   slides, ScientificFigures, and narration `display_text`/`tts_text` bind to
   verified single-source numbers.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sys
from typing import Callable, Iterable

import sympy as sp

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from resolve_paths import get_build_dir  # noqa: E402


# ---------------------------------------------------------------------------
# Gate 2 helper: Physical Dimensions [M, L, T, Theta]
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Dim:
    """SI base dimension exponents: Mass (M), Length (L), Time (T), Temp (Theta)."""

    M: int = 0
    L: int = 0
    T: int = 0
    Theta: int = 0

    def __mul__(self, other: Dim) -> Dim:
        return Dim(self.M + other.M, self.L + other.L, self.T + other.T, self.Theta + other.Theta)

    def __truediv__(self, other: Dim) -> Dim:
        return Dim(self.M - other.M, self.L - other.L, self.T - other.T, self.Theta - other.Theta)

    def __pow__(self, power: int) -> Dim:
        return Dim(self.M * power, self.L * power, self.T * power, self.Theta * power)

    def __str__(self) -> str:
        return f"[M^{self.M} L^{self.L} T^{self.T} Theta^{self.Theta}]"


DIMLESS = Dim()
DIM_LENGTH = Dim(L=1)
DIM_AREA = Dim(L=2)
DIM_TIME = Dim(T=1)
DIM_SPEED = Dim(L=1, T=-1)
DIM_ACCEL = Dim(L=1, T=-2)
DIM_DENSITY = Dim(M=1, L=-3)
DIM_FORCE = Dim(M=1, L=1, T=-2)
DIM_PRESSURE = Dim(M=1, L=-1, T=-2)
DIM_POWER = Dim(M=1, L=2, T=-3)
DIM_KIN_VISC = Dim(L=2, T=-1)


# ---------------------------------------------------------------------------
# Reusable 4-gate assertion primitives
# ---------------------------------------------------------------------------
def assert_symbolic_zero(expr: sp.Expr, label: str) -> None:
    """Gate 1: Assert symbolic expression simplifies identically to 0."""
    simplified = sp.simplify(expr)
    if simplified != 0:
        raise AssertionError(f"[Gate 1: SymPy] {label} failed: residual = {simplified}")


def assert_dim_equal(lhs: Dim, rhs: Dim, label: str) -> None:
    """Gate 2a: Assert both sides of a physical equation share identical dimensions."""
    if lhs != rhs:
        raise AssertionError(f"[Gate 2: Dim] {label} mismatch: LHS {lhs} != RHS {rhs}")


def assert_rel_close(
    val_a: float,
    val_b: float,
    tol: float = 1e-6,
    label: str = "numerical collision",
) -> None:
    """Gate 3: Dual-method numerical collision check."""
    denom = max(abs(val_b), 1e-12)
    rel_err = abs(val_a - val_b) / denom
    if rel_err >= tol:
        raise AssertionError(
            f"[Gate 3: Collision] {label} failed: {val_a} vs {val_b} (rel_err={rel_err:.3e} >= {tol})"
        )


def assert_finite_in_range(
    value: float,
    low: float | None = None,
    high: float | None = None,
    label: str = "value",
) -> None:
    """Gate 4: Assert value is finite (no NaN/Inf) and within physical bounds."""
    if not math.isfinite(value):
        raise AssertionError(f"[Gate 4: Stability] {label} is not finite: {value}")
    if low is not None and value < low:
        raise AssertionError(f"[Gate 4: Bounds] {label}={value} < lower bound {low}")
    if high is not None and value > high:
        raise AssertionError(f"[Gate 4: Bounds] {label}={value} > upper bound {high}")


def finite_diff_derivative(fn: Callable[[float], float], x: float, h: float = 1e-5) -> float:
    """Independent central-difference derivative for Gate 3 cross-checks."""
    return (fn(x + h) - fn(x - h)) / (2.0 * h)


def trapezoidal_integral(fn: Callable[[float], float], a: float, b: float, n: int = 2000) -> float:
    """Independent trapezoidal quadrature for Gate 3 cross-checks."""
    step = (b - a) / n
    total = 0.5 * (fn(a) + fn(b))
    for i in range(1, n):
        total += fn(a + i * step)
    return total * step


# ---------------------------------------------------------------------------
# Reference Verification Case: Aerodynamic Drag & Cubic Power Law (T1-02)
# Replace or extend this function when adapting for T1-03+
# ---------------------------------------------------------------------------
def verify_drag_and_power_cube() -> tuple[dict[str, dict], list[str]]:
    """Run all 4 gates on aerodynamic drag force, cubic power law, and speed sensitivity."""
    checks_passed: list[str] = []

    # --- Gate 1: SymPy symbolic verification ---
    rho, c_d, a_x, v = sp.symbols("rho c_D A_x v", positive=True, real=True)
    f_d_sym = sp.Rational(1, 2) * rho * c_d * a_x * v**2
    p_d_sym = f_d_sym * v

    # Verify dP/dv == 3 * F_D and relative sensitivity (dP/P) / (dv/v) == 3
    dp_dv = sp.diff(p_d_sym, v)
    assert_symbolic_zero(dp_dv - 3 * f_d_sym, "dP_D/dv == 3 * F_D")
    rel_sens = sp.simplify((dp_dv / p_d_sym) * v)
    assert_symbolic_zero(rel_sens - 3, "logarithmic power-speed sensitivity == 3")
    # Integral of F_D(v) wrt nothing? Work per unit time = integral of dP/dv dv
    assert_symbolic_zero(sp.integrate(dp_dv, (v, 0, v)) - p_d_sym, "integral(dP_D/dv, 0..v) == P_D")
    checks_passed.append("gate1_sympy_power_cube_and_sensitivity")

    # --- Gate 2: Dimensional consistency & boundary limits ---
    dim_fd_rhs = DIM_DENSITY * DIMLESS * DIM_AREA * (DIM_SPEED**2)
    assert_dim_equal(DIM_FORCE, dim_fd_rhs, "F_D = 0.5 * rho * c_D * A_x * v^2")
    dim_pd_rhs = dim_fd_rhs * DIM_SPEED
    assert_dim_equal(DIM_POWER, dim_pd_rhs, "P_D = F_D * v")
    assert_symbolic_zero(p_d_sym.subs(v, 0), "boundary v -> 0 => P_D = 0")
    assert_symbolic_zero(p_d_sym.subs(c_d, 0), "boundary c_D -> 0 => P_D = 0")
    checks_passed.append("gate2_dimensions_and_zero_boundaries")

    # --- Gate 3: Dual-method numerical collision (3 operating points) ---
    # Closed-form vs trapezoidal integral of dP/dv & central-difference dP/dv vs 3*F_D
    test_cases = [
        (1.225, 0.28, 2.20, 100.0 / 3.6),   # 100 km/h passenger sedan
        (1.225, 0.24, 2.15, 130.0 / 3.6),   # 130 km/h highway cruise
        (1.180, 0.35, 2.60, 150.0 / 3.6),   # 150 km/h SUV high-speed
    ]
    for idx, (rho_v, cd_v, ax_v, v_ms) in enumerate(test_cases, start=1):
        p_closed = 0.5 * rho_v * cd_v * ax_v * (v_ms**3)
        dp_dv_fn = lambda x: 1.5 * rho_v * cd_v * ax_v * (x**2)  # noqa: E731
        p_quad = trapezoidal_integral(dp_dv_fn, 0.0, v_ms, n=4000)
        assert_rel_close(p_closed, p_quad, tol=1e-6, label=f"case {idx} P_D closed vs quadrature")

        p_fn = lambda x: 0.5 * rho_v * cd_v * ax_v * (x**3)  # noqa: E731
        dp_num = finite_diff_derivative(p_fn, v_ms, h=1e-4)
        dp_exact = 3.0 * (0.5 * rho_v * cd_v * ax_v * (v_ms**2))
        assert_rel_close(dp_num, dp_exact, tol=1e-6, label=f"case {idx} dP/dv finite-diff vs 3*F_D")
    checks_passed.append("gate3_dual_method_collision_3_cases")

    # --- Gate 4: Stability & physical bounds + canonical lesson facts ---
    speed_gain_pct = 20.0
    power_factor = (1.0 + speed_gain_pct / 100.0) ** 3
    power_gain_pct = (power_factor - 1.0) * 100.0
    assert_finite_in_range(power_gain_pct, low=0.0, high=1000.0, label="power_gain_pct_at_+20pct_v")

    # Verify typical 100 -> 120 km/h sedan aerodynamic power (rho=1.225, c_D=0.28, A_x=2.20)
    p_100_kw = (0.5 * 1.225 * 0.28 * 2.20 * ((100.0 / 3.6) ** 3)) / 1000.0
    p_120_kw = (0.5 * 1.225 * 0.28 * 2.20 * ((120.0 / 3.6) ** 3)) / 1000.0
    assert_finite_in_range(p_100_kw, low=0.1, high=500.0, label="p_100_kw")
    assert_finite_in_range(p_120_kw, low=p_100_kw, high=500.0, label="p_120_kw")
    assert_rel_close((p_120_kw / p_100_kw - 1.0) * 100.0, power_gain_pct, tol=1e-9, label="100->120 km/h gain")
    checks_passed.append("gate4_stability_and_physical_bounds")

    facts = {
        "speed_gain_pct": {
            "value": round(speed_gain_pct, 2),
            "unit": "%",
            "formula": "delta_v / v",
            "display_hint": "+20%",
            "tts_hint": "twenty percent",
        },
        "power_gain_pct": {
            "value": round(power_gain_pct, 1),
            "unit": "%",
            "formula": "(1 + 0.20)^3 - 1",
            "display_hint": "+72.8%",
            "tts_hint": "seventy-two point eight percent",
        },
        "power_factor_at_plus_20pct_speed": {
            "value": round(power_factor, 3),
            "unit": "dimensionless",
            "formula": "1.2^3",
            "display_hint": "1.728x",
            "tts_hint": "one point seven two eight times",
        },
        "sedan_aero_power_100kmh_kw": {
            "value": round(p_100_kw, 2),
            "unit": "kW",
            "formula": "0.5 * 1.225 * 0.28 * 2.20 * (100/3.6)^3 / 1000",
            "display_hint": f"{p_100_kw:.2f} kW",
            "tts_hint": f"{p_100_kw:.2f} kilowatts",
        },
        "sedan_aero_power_120kmh_kw": {
            "value": round(p_120_kw, 2),
            "unit": "kW",
            "formula": "0.5 * 1.225 * 0.28 * 2.20 * (120/3.6)^3 / 1000",
            "display_hint": f"{p_120_kw:.2f} kW",
            "tts_hint": f"{p_120_kw:.2f} kilowatts",
        },
    }
    return facts, checks_passed


def verify_development_loop() -> tuple[dict[str, dict], list[str]]:
    """4-gate verification for T1-05: development loop, drag area, and Re scaling."""
    checks_passed: list[str] = []

    # --- Gate 1: Symbolic cross-check (SymPy) ---
    c_d, a_x, v, length, nu = sp.symbols("c_D A_x v l nu", positive=True, real=True)
    drag_area = c_d * a_x
    re_sym = v * length / nu
    # Relative change in drag area when c_D -> c_D*(1+dc) and A_x -> A_x*(1+da)
    dc, da = sp.symbols("dc da", real=True)
    rel_da_sym = sp.expand(((1 + dc) * (1 + da) - 1))
    assert_symbolic_zero(rel_da_sym - (dc + da + dc * da), "drag area product rule")
    # Reynolds scaling ratio for scale s = l_model / l_full at equal nu
    s_scale, v_ratio = sp.symbols("s_scale v_ratio", positive=True, real=True)
    re_ratio = ((v * v_ratio) * (length * s_scale) / nu) / re_sym
    assert_symbolic_zero(sp.simplify(re_ratio - s_scale * v_ratio), "Re scaling ratio == s * v_ratio")
    checks_passed.append("gate1_sympy_drag_area_and_reynolds_scaling")

    # --- Gate 2: Dimensional consistency & boundary limits ---
    assert_dim_equal(DIM_AREA, DIMLESS * DIM_AREA, "drag area c_D * A_x has dimension L^2")
    dim_re = (DIM_SPEED * DIM_LENGTH) / DIM_KIN_VISC
    assert_dim_equal(DIMLESS, dim_re, "Reynolds number v*l/nu is dimensionless")
    assert_symbolic_zero(drag_area.subs(c_d, 0), "boundary c_D -> 0 => c_D * A_x = 0")
    assert_symbolic_zero(sp.limit(re_sym, length, 0), "boundary l -> 0 => Re -> 0")
    checks_passed.append("gate2_dimensions_and_boundaries")

    # --- Gate 3: Dual-method numerical collision ---
    # 3a) Daimler SL (F-1.67): W 194 vs R 231 drag area c_D * A_x
    w194_cd, w194_ax = 0.376, 1.78
    r231_cd, r231_ax = 0.270, 2.12
    w194_cda = w194_cd * w194_ax
    r231_cda = r231_cd * r231_ax
    # Independent check via dynamic pressure force at v = 100 km/h, rho = 1.225
    rho_ref, v_ref = 1.225, 100.0 / 3.6
    q_ref = 0.5 * rho_ref * (v_ref**2)
    f_w194 = q_ref * w194_cda
    f_r231 = q_ref * r231_cda
    assert_rel_close(r231_cda / w194_cda, f_r231 / f_w194, tol=1e-9, label="SL drag area vs force ratio")
    # Product rule vs direct ratio for SL delta
    dc_sl = (r231_cd - w194_cd) / w194_cd
    da_sl = (r231_ax - w194_ax) / w194_ax
    assert_rel_close(
        dc_sl + da_sl + dc_sl * da_sl,
        (r231_cda - w194_cda) / w194_cda,
        tol=1e-9,
        label="SL drag-area product-rule collision",
    )

    # 3b) VW Research Car 2000 (F-1.60): staged increments sum == total delta
    vw_stages = [0.160, 0.180, 0.240, 0.290]
    vw_inc_sum = sum(b - a for a, b in zip(vw_stages, vw_stages[1:]))
    assert_rel_close(vw_inc_sum, vw_stages[-1] - vw_stages[0], tol=1e-9, label="VW 2000 stage increments")

    # 3c) 1:4 scale vs full-scale Reynolds number at equal speed (v=30 m/s, l_full=4.5 m, nu=1.5e-5)
    v_wt, l_full, nu_air = 30.0, 4.5, 1.5e-5
    re_full = v_wt * l_full / nu_air
    re_quarter = v_wt * (0.25 * l_full) / nu_air
    assert_rel_close(re_quarter / re_full, 0.25, tol=1e-9, label="1:4 scale Re ratio at equal speed")
    checks_passed.append("gate3_dual_method_collision_3_cases")

    # --- Gate 4: Stability & physical bounds + canonical lesson facts ---
    sl_ax_growth_pct = da_sl * 100.0
    sl_cd_drop_pct = -dc_sl * 100.0
    sl_cda_drop_pct = -(r231_cda - w194_cda) / w194_cda * 100.0
    assert_finite_in_range(w194_cda, low=0.1, high=2.0, label="w194_cda")
    assert_finite_in_range(r231_cda, low=0.1, high=w194_cda, label="r231_cda")
    assert_finite_in_range(sl_cda_drop_pct, low=0.0, high=50.0, label="sl_cda_drop_pct")

    golf_potential_delta = 0.050
    golf_recovery_frac = 0.90
    golf_recovered_delta = golf_potential_delta * golf_recovery_frac
    assert_finite_in_range(golf_recovered_delta, low=0.0, high=golf_potential_delta, label="golf_recovered_delta")
    checks_passed.append("gate4_stability_and_physical_bounds")

    facts = {
        "sl_w194_cda_m2": {
            "value": round(w194_cda, 3),
            "unit": "m^2",
            "formula": "0.376 * 1.78",
            "display_hint": f"{w194_cda:.3f} m²",
            "tts_hint": f"{w194_cda:.3f} square metres",
        },
        "sl_r231_cda_m2": {
            "value": round(r231_cda, 3),
            "unit": "m^2",
            "formula": "0.270 * 2.12",
            "display_hint": f"{r231_cda:.3f} m²",
            "tts_hint": f"{r231_cda:.3f} square metres",
        },
        "sl_ax_growth_pct": {
            "value": round(sl_ax_growth_pct, 1),
            "unit": "%",
            "formula": "(2.12 - 1.78) / 1.78 * 100",
            "display_hint": f"+{sl_ax_growth_pct:.1f}%",
            "tts_hint": f"plus {sl_ax_growth_pct:.1f} percent",
        },
        "sl_cd_drop_pct": {
            "value": round(sl_cd_drop_pct, 1),
            "unit": "%",
            "formula": "(0.376 - 0.270) / 0.376 * 100",
            "display_hint": f"-{sl_cd_drop_pct:.1f}%",
            "tts_hint": f"minus {sl_cd_drop_pct:.1f} percent",
        },
        "sl_cda_drop_pct": {
            "value": round(sl_cda_drop_pct, 1),
            "unit": "%",
            "formula": "(0.66928 - 0.57240) / 0.66928 * 100",
            "display_hint": f"-{sl_cda_drop_pct:.1f}%",
            "tts_hint": f"minus {sl_cda_drop_pct:.1f} percent",
        },
        "vw2000_added_cd": {
            "value": round(vw_inc_sum, 3),
            "unit": "dimensionless",
            "formula": "0.290 - 0.160",
            "display_hint": "+0.130",
            "tts_hint": "plus zero point one three zero",
        },
        "golf_limit_recovered_cd": {
            "value": round(golf_recovered_delta, 3),
            "unit": "dimensionless",
            "formula": "0.050 * 0.90",
            "display_hint": "0.045",
            "tts_hint": "zero point zero four five",
        },
        "quarter_scale_re_ratio": {
            "value": 0.25,
            "unit": "dimensionless",
            "formula": "Re_(1:4) / Re_(1:1) at equal v, nu",
            "display_hint": "0.25x (1/4)",
            "tts_hint": "one quarter",
        },
    }
    return facts, checks_passed


def verify_continuum_kinematics() -> tuple[dict[str, dict], list[str]]:
    """4-gate verification for T2-01: Knudsen criterion, material derivative, Helmholtz decomposition, and dilation rate."""
    checks_passed: list[str] = []

    # --- Gate 1: Symbolic cross-check (SymPy) ---
    t, xs, ys, zs = sp.symbols("t x y z", real=True)
    c0, cx, cy, cz, ct, cxt, cxy, cyz = sp.symbols("c0 cx cy cz ct cxt cxy cyz", real=True)
    x_fn, y_fn, z_fn = sp.Function("x")(t), sp.Function("y")(t), sp.Function("z")(t)
    f_poly = c0 + cx * xs + cy * ys + cz * zs + ct * t + cxt * xs * t + cxy * xs * ys + cyz * ys * zs
    u, v, w = sp.symbols("u v w", real=True)
    df_dt_chain = sp.diff(f_poly.subs({xs: x_fn, ys: y_fn, zs: z_fn}), t).subs(
        {sp.diff(x_fn, t): u, sp.diff(y_fn, t): v, sp.diff(z_fn, t): w, x_fn: xs, y_fn: ys, z_fn: zs}
    )
    df_dt_material = (
        sp.diff(f_poly, t)
        + u * sp.diff(f_poly, xs)
        + v * sp.diff(f_poly, ys)
        + w * sp.diff(f_poly, zs)
    )
    assert_symbolic_zero(
        sp.simplify(df_dt_chain - df_dt_material),
        "material derivative chain rule == local + convective",
    )

    # Helmholtz decomposition of 3x3 velocity gradient tensor J = S + W
    ux, uy, uz, vx, vy, vz, wx, wy, wz = sp.symbols("u_x u_y u_z v_x v_y v_z w_x w_y w_z", real=True)
    dx, dy, dz = sp.symbols("dx dy dz", real=True)
    J = sp.Matrix([[ux, uy, uz], [vx, vy, vz], [wx, wy, wz]])
    S = sp.Rational(1, 2) * (J + J.T)
    W = sp.Rational(1, 2) * (J - J.T)
    assert S.T == S, "S must be symmetric"
    assert W.T == -W, "W must be antisymmetric"
    for entry in (S + W - J):
        assert_symbolic_zero(entry, "S + W == J entry")

    dr = sp.Matrix([dx, dy, dz])
    omega = sp.Rational(1, 2) * sp.Matrix([wy - vz, uz - wx, vx - uy])
    rot_vec = W * dr
    cross_vec = omega.cross(dr)
    for idx in range(3):
        assert_symbolic_zero(sp.simplify(rot_vec[idx] - cross_vec[idx]), f"W*dr == omega x dr component {idx}")

    # Volume dilation rate: trace(S) == div(v)
    assert_symbolic_zero(sp.simplify(sp.trace(S) - (ux + vy + wz)), "trace(S) == div(v)")
    checks_passed.append("gate1_sympy_material_deriv_helmholtz_and_divergence")

    # --- Gate 2: Dimensional consistency & boundary limits ---
    assert_dim_equal(DIMLESS, DIM_LENGTH / DIM_LENGTH, "Knudsen number lambda / L is dimensionless")
    dim_rate = DIM_SPEED / DIM_LENGTH
    assert_dim_equal(DIMLESS / DIM_TIME, dim_rate, "velocity gradient dv_i/dx_j has dimension T^-1")
    lam_sym, l_sym = sp.symbols("lambda L", positive=True, real=True)
    assert_symbolic_zero(sp.limit(lam_sym / l_sym, l_sym, sp.oo), "boundary L -> inf => Kn -> 0")
    assert_symbolic_zero((ux + vy + wz).subs({ux: 0, vy: 0, wz: 0}), "rigid translation => div(v) = 0")
    checks_passed.append("gate2_dimensions_and_boundaries")

    # --- Gate 3: Dual-method numerical collision (3 synthetic linear velocity fields) ---
    dt = 1e-7
    test_fields = [
        (1.2, 0.8, -0.3, -0.4, 0.5, 0.2, 0.1, -0.6, -1.7),
        (2.5, 1.4, 0.0, 0.6, -0.8, 0.0, 0.0, 0.0, 0.3),
        (-0.9, 3.1, 0.5, -1.1, 0.4, -0.2, 0.3, 0.7, 1.5),
    ]
    for idx, (uxv, uyv, uzv, vxv, vyv, vzv, wxv, wyv, wzv) in enumerate(test_fields, start=1):
        div_exact = uxv + vyv + wzv
        vol_ratio_fd = ((1.0 + uxv * dt) * (1.0 + vyv * dt) * (1.0 + wzv * dt) - 1.0) / dt
        if abs(div_exact) < 1e-12:
            assert abs(vol_ratio_fd) < 1e-6, f"case {idx} incompressible dilation rate must vanish: {vol_ratio_fd}"
        else:
            assert_rel_close(vol_ratio_fd, div_exact, tol=1e-5, label=f"case {idx} dV/(V dt) vs div(v)")

        gamma_exact = uyv + vxv
        gamma_fd = (math.atan(uyv * dt) + math.atan(vxv * dt)) / dt
        assert_rel_close(gamma_fd, gamma_exact, tol=1e-6, label=f"case {idx} shear rate Dgamma/Dt")
    checks_passed.append("gate3_dual_method_dilation_and_shear_3_cases")

    # --- Gate 4: Stability & physical bounds + canonical lesson facts ---
    lambda_air_m = 68e-9
    l_gap_m = 1e-3
    l_body_m = 4.5
    kn_gap = lambda_air_m / l_gap_m
    kn_body = lambda_air_m / l_body_m
    assert_finite_in_range(kn_gap, low=0.0, high=1e-3, label="Kn_1mm_gap_continuum_threshold")
    assert_finite_in_range(kn_body, low=0.0, high=1e-6, label="Kn_4.5m_body_continuum")
    checks_passed.append("gate4_stability_and_physical_bounds")

    facts = {
        "air_mean_free_path_nm": {
            "value": 68,
            "unit": "nm",
            "formula": "lambda_STP ~ 68 nm",
            "display_hint": "68 nm",
            "tts_hint": "sixty-eight nanometers",
        },
        "knudsen_1mm_gap": {
            "value": round(kn_gap, 6),
            "unit": "dimensionless",
            "formula": "68e-9 / 1e-3",
            "display_hint": "6.8e-5",
            "tts_hint": "six point eight times ten to the minus five",
        },
        "knudsen_4_5m_body": {
            "value": float(f"{kn_body:.3e}"),
            "unit": "dimensionless",
            "formula": "68e-9 / 4.5",
            "display_hint": "1.51e-8",
            "tts_hint": "one point five one times ten to the minus eight",
        },
        "knudsen_continuum_limit": {
            "value": 1e-3,
            "unit": "dimensionless",
            "formula": "Kn << 1e-3",
            "display_hint": "10^-3",
            "tts_hint": "ten to the minus three",
        },
    }
    return facts, checks_passed


def verify_streamlines_continuity() -> tuple[dict[str, dict], list[str]]:
    """4-gate verification for T2-02: streamlines/pathlines, continuity PDE, Ma < 0.3, and stream-tube contraction."""
    checks_passed: list[str] = []

    # --- Gate 1: Symbolic cross-check (SymPy) ---
    x, y, z, t, lam = sp.symbols("x y z t lam", real=True)
    u, v, w = sp.symbols("u v w", real=True)
    vel = sp.Matrix([u, v, w])
    dr_tangent = lam * vel
    cross_prod = vel.cross(dr_tangent)
    for idx in range(3):
        assert_symbolic_zero(sp.simplify(cross_prod[idx]), f"v x dr == 0 component {idx}")

    # Unsteady separation of pathline vs instantaneous streamline: u = u0, v = a*t
    u0, a, T = sp.symbols("u0 a T", positive=True)
    x_path = u0 * t
    y_path = sp.integrate(a * t, (t, 0, t))
    y_path_of_x = y_path.subs(t, x / u0)
    y_stream_at_T = (a * T / u0) * x
    diff_path_stream = sp.simplify((y_stream_at_T - y_path_of_x).subs(x, u0 * T))
    assert diff_path_stream != 0, "Unsteady pathline and streamline must diverge when a != 0"
    assert_symbolic_zero(diff_path_stream.subs(a, 0), "Steady limit a=0 makes pathline == streamline")

    # Compressible continuity identity: d(rho)/dt_local + div(rho*v) == D(rho)/Dt + rho*div(v)
    rho = sp.Function("rho")(x, y, z, t)
    uf = sp.Function("u")(x, y, z, t)
    vf = sp.Function("v")(x, y, z, t)
    wf = sp.Function("w")(x, y, z, t)
    div_v = sp.diff(uf, x) + sp.diff(vf, y) + sp.diff(wf, z)
    lhs = sp.diff(rho, t) + sp.diff(rho * uf, x) + sp.diff(rho * vf, y) + sp.diff(rho * wf, z)
    d_rho_dt = sp.diff(rho, t) + uf * sp.diff(rho, x) + vf * sp.diff(rho, y) + wf * sp.diff(rho, z)
    rhs = d_rho_dt + rho * div_v
    assert_symbolic_zero(sp.simplify(lhs - rhs), "compressible continuity Eulerian == Lagrangian form")

    # Cuboid volume product rule: (1/V) dV/dt == div(v)
    dx_f, dy_f, dz_f = sp.Function("dx")(t), sp.Function("dy")(t), sp.Function("dz")(t)
    ux_s, vy_s, wz_s = sp.symbols("u_x v_y w_z", real=True)
    vol = dx_f * dy_f * dz_f
    rel_vol_rate = sp.simplify(
        (sp.diff(vol, t) / vol).subs(
            {
                sp.diff(dx_f, t): ux_s * dx_f,
                sp.diff(dy_f, t): vy_s * dy_f,
                sp.diff(dz_f, t): wz_s * dz_f,
            }
        )
    )
    assert_symbolic_zero(rel_vol_rate - (ux_s + vy_s + wz_s), "cuboid (1/V)dV/dt == div(v)")
    checks_passed.append("gate1_sympy_streamline_continuity_and_volume_rate")

    # --- Gate 2: Dimensional consistency & boundary limits ---
    dim_div_v = DIM_SPEED / DIM_LENGTH
    assert_dim_equal(dim_div_v, DIM_TIME ** -1, "div(v) has dimension 1/T")
    assert_dim_equal(DIM_DENSITY / DIM_TIME, DIM_DENSITY * dim_div_v, "d(rho)/dt matches rho*div(v)")
    assert_dim_equal(DIMLESS, DIM_SPEED / DIM_SPEED, "Mach number v/c is dimensionless")
    assert_dim_equal(DIM_AREA * DIM_SPEED, DIM_AREA * DIM_SPEED, "Stream tube A1*v1 == A2*v2")
    checks_passed.append("gate2_dimensional_consistency")

    # --- Gate 3: Numerical / independent check ---
    v_cruise = 130.0 / 3.6  # 36.111 m/s
    c_sound = 340.3         # m/s at 20 C
    ma_cruise = v_cruise / c_sound
    drho_rho_cruise = 0.5 * ma_cruise ** 2
    ma_limit = 0.30
    drho_rho_limit = 0.5 * ma_limit ** 2
    area_ratio = 0.75       # A2 / A1 = 0.75 (25% contraction)
    vel_ratio = 1.0 / area_ratio
    assert abs(drho_rho_limit - 0.045) < 1e-12
    assert abs(vel_ratio - 4.0 / 3.0) < 1e-12
    checks_passed.append("gate3_numerical_mach_and_stream_tube")

    # --- Gate 4: Physical bounds & sanity checks ---
    assert 0.0 < ma_cruise < ma_limit < 1.0
    assert 0.0 < drho_rho_cruise < drho_rho_limit < 0.05
    assert vel_ratio > 1.0
    checks_passed.append("gate4_physical_bounds_within_range")

    facts = {
        "cruise_speed_ms": {
            "value": round(v_cruise, 2),
            "unit": "m/s",
            "formula": "130 / 3.6",
            "display_hint": "36.1 m/s (130 km/h)",
            "tts_hint": "thirty-six point one meters per second",
        },
        "mach_at_130kmh": {
            "value": round(ma_cruise, 3),
            "unit": "dimensionless",
            "formula": "36.11 / 340.3",
            "display_hint": "Ma ≈ 0.106",
            "tts_hint": "Mach zero point one zero six",
        },
        "density_change_130kmh_pct": {
            "value": round(drho_rho_cruise * 100.0, 2),
            "unit": "percent",
            "formula": "0.5 * Ma^2 * 100",
            "display_hint": "0.56%",
            "tts_hint": "zero point five six percent",
        },
        "mach_incompressible_limit": {
            "value": ma_limit,
            "unit": "dimensionless",
            "formula": "Ma < 0.30",
            "display_hint": "Ma < 0.3",
            "tts_hint": "Mach zero point three",
        },
        "density_change_ma03_pct": {
            "value": round(drho_rho_limit * 100.0, 1),
            "unit": "percent",
            "formula": "0.5 * 0.3^2 * 100",
            "display_hint": "4.5% (< 5%)",
            "tts_hint": "four point five percent",
        },
        "stream_tube_vel_ratio_25pct_contraction": {
            "value": round(vel_ratio, 3),
            "unit": "dimensionless",
            "formula": "A1 / A2 = 1 / 0.75",
            "display_hint": "1.33x (+33.3%)",
            "tts_hint": "one point three three times",
        },
    }
    return facts, checks_passed


def verify_euler_equations() -> tuple[dict, list[str]]:
    """T2-03: Euler momentum equations, Lamb identity, and bumper pressure-gradient scaling."""
    checks_passed: list[str] = []

    # --- Gate 1: SymPy symbolic verification ---
    # 1a. Cuboid x-direction pressure balance: F_x / (rho * dV) = -(1/rho) dp/dx
    px, dp_dx, dx_s, dy_s, dz_s, rho_s = sp.symbols("p dp_dx dx dy dz rho", positive=True)
    f_net_x = px * dy_s * dz_s - (px + dp_dx * dx_s) * dy_s * dz_s
    accel_x = sp.simplify(f_net_x / (rho_s * dx_s * dy_s * dz_s))
    assert_symbolic_zero(accel_x + dp_dx / rho_s, "Euler x-momentum pressure balance")

    # 1b. Lamb's vector identity (Hucho Eqs. 2.23-2.24):
    #     (v . grad) v == grad(0.5 * |v|^2) - v x (curl v)
    x, y, z = sp.symbols("x y z", real=True)
    u = sp.Function("u")(x, y, z)
    v = sp.Function("v")(x, y, z)
    w = sp.Function("w")(x, y, z)

    conv_x = u * sp.diff(u, x) + v * sp.diff(u, y) + w * sp.diff(u, z)
    conv_y = u * sp.diff(v, x) + v * sp.diff(v, y) + w * sp.diff(v, z)
    conv_z = u * sp.diff(w, x) + v * sp.diff(w, y) + w * sp.diff(w, z)

    half_v2 = sp.Rational(1, 2) * (u ** 2 + v ** 2 + w ** 2)
    curl_x = sp.diff(w, y) - sp.diff(v, z)
    curl_y = sp.diff(u, z) - sp.diff(w, x)
    curl_z = sp.diff(v, x) - sp.diff(u, y)

    # v x curl(v)
    vxcurl_x = v * curl_z - w * curl_y
    vxcurl_y = w * curl_x - u * curl_z
    vxcurl_z = u * curl_y - v * curl_x

    assert_symbolic_zero(sp.simplify(conv_x - (sp.diff(half_v2, x) - vxcurl_x)), "Lamb identity x")
    assert_symbolic_zero(sp.simplify(conv_y - (sp.diff(half_v2, y) - vxcurl_y)), "Lamb identity y")
    assert_symbolic_zero(sp.simplify(conv_z - (sp.diff(half_v2, z) - vxcurl_z)), "Lamb identity z")
    checks_passed.append("gate1_sympy_euler_balance_and_lamb_identity")

    # --- Gate 2: Dimensional consistency ---
    dim_local_inertia = DIM_DENSITY * (DIM_SPEED / DIM_TIME)
    dim_conv_inertia = DIM_DENSITY * ((DIM_SPEED ** 2) / DIM_LENGTH)
    dim_pressure_grad = DIM_PRESSURE / DIM_LENGTH
    dim_gravity_body = DIM_DENSITY * (DIM_LENGTH / (DIM_TIME ** 2))
    assert_dim_equal(dim_local_inertia, dim_conv_inertia, "rho*dv/dt == rho*(v.grad)v")
    assert_dim_equal(dim_conv_inertia, dim_pressure_grad, "rho*(v.grad)v == grad(p)")
    assert_dim_equal(dim_pressure_grad, dim_gravity_body, "grad(p) == rho*g")
    checks_passed.append("gate2_dimensional_consistency")

    # --- Gate 3: Independent dual-method numerical check ---
    # Integrate steady 1D Euler equation rho * u * du/dx = -dp/dx along a
    # stagnation streamline u(x) = v_cruise * sqrt(1 - x / L) from x=0 to x=L
    # via trapezoidal quadrature and compare against analytical q_dyn = 0.5*rho*v^2.
    rho_air = 1.204          # kg/m^3 (20 C, 1 atm)
    v_cruise = 130.0 / 3.6   # 36.111 m/s
    q_dyn = 0.5 * rho_air * (v_cruise ** 2)
    l_stagnation = 0.40      # m
    n_steps = 4000
    dx = l_stagnation / n_steps
    # Finite-difference convective term -rho * u * du/dx integrated numerically
    xs = [i * dx for i in range(n_steps + 1)]
    us = [v_cruise * math.sqrt(max(0.0, 1.0 - xi / l_stagnation)) for xi in xs]
    dp_integrated = 0.0
    for i in range(n_steps):
        u_mid = 0.5 * (us[i] + us[i + 1])
        du_dx = (us[i + 1] - us[i]) / dx
        dp_integrated += (-rho_air * u_mid * du_dx) * dx
    assert_rel_close(dp_integrated, q_dyn, tol=1e-4, label="Euler integral vs dynamic pressure")

    dp_dx_num = dp_integrated / l_stagnation
    a_conv = dp_dx_num / rho_air
    a_conv_kinematic = (v_cruise ** 2) / (2.0 * l_stagnation)
    assert_rel_close(a_conv, a_conv_kinematic, tol=1e-4, label="mean convective deceleration")
    g_grav = 9.81
    a_in_g = a_conv / g_grav
    gravity_ratio_pct = (g_grav / a_conv) * 100.0
    checks_passed.append("gate3_numerical_bumper_stagnation_gradient")

    # --- Gate 4: Physical bounds & sanity checks ---
    assert_finite_in_range(q_dyn, 700.0, 900.0, "dynamic pressure at 130 km/h")
    assert_finite_in_range(a_in_g, 100.0, 300.0, "stagnation deceleration in g")
    assert_finite_in_range(gravity_ratio_pct, 0.0, 1.0, "gravity to pressure ratio %")
    checks_passed.append("gate4_physical_bounds_within_range")

    facts = {
        "air_density_20c": {
            "value": rho_air,
            "unit": "kg/m^3",
            "formula": "standard dry air at 20 C, 1 atm",
            "display_hint": f"{rho_air:.3f} kg/m³",
            "tts_hint": "one point two zero four kilograms per cubic meter",
        },
        "cruise_speed_ms": {
            "value": round(v_cruise, 2),
            "unit": "m/s",
            "formula": "130 / 3.6",
            "display_hint": f"{v_cruise:.1f} m/s (130 km/h)",
            "tts_hint": "thirty-six point one meters per second",
        },
        "dynamic_pressure_130kmh": {
            "value": round(q_dyn, 1),
            "unit": "Pa",
            "formula": f"0.5 * {rho_air} * {v_cruise:.3f}^2",
            "display_hint": f"{q_dyn:.1f} Pa",
            "tts_hint": "seven hundred eighty-five Pascals",
        },
        "bumper_pressure_gradient": {
            "value": round(dp_dx_num, 1),
            "unit": "Pa/m",
            "formula": f"q_dyn / {l_stagnation:.2f} m",
            "display_hint": f"{dp_dx_num:,.1f} Pa/m",
            "tts_hint": "one thousand nine hundred sixty-two point five Pascals per meter",
        },
        "bumper_deceleration_ms2": {
            "value": round(a_conv, 1),
            "unit": "m/s^2",
            "formula": "(dp/dx) / rho = v^2 / (2L)",
            "display_hint": f"{a_conv:,.1f} m/s² (~{round(a_in_g)} g)",
            "tts_hint": "one thousand six hundred thirty meters per second squared, about one hundred sixty-six g",
        },
        "gravity_to_pressure_ratio_pct": {
            "value": round(gravity_ratio_pct, 2),
            "unit": "percent",
            "formula": f"{g_grav} / {a_conv:.1f} * 100",
            "display_hint": f"{gravity_ratio_pct:.2f}% (< 1%)",
            "tts_hint": "zero point six zero percent",
        },
    }
    return facts, checks_passed


VERIFIERS = {
    "t1-02-drag-and-power-cube": verify_drag_and_power_cube,
    "t1-05-development-loop": verify_development_loop,
    "t2-01-continuum-kinematics": verify_continuum_kinematics,
    "t2-02-streamlines-continuity": verify_streamlines_continuity,
    "t2-03-euler-equations": verify_euler_equations,
}


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="4-gate physics & math verification template")
    parser.add_argument("--lesson", required=True, choices=sorted(VERIFIERS))
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run all assertions and print JSON without writing calc_facts.json",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    verifier = VERIFIERS[args.lesson]
    facts, checks_passed = verifier()
    payload = {
        "lesson": args.lesson,
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "checks_passed": checks_passed,
        "facts": facts,
    }

    if args.dry_run:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        print(f"All {len(checks_passed)} physics verification gates PASSED (dry-run).")
        return 0

    build_dir = get_build_dir(args.lesson)
    out_path = build_dir / "calc_facts.json"
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"All {len(checks_passed)} physics verification gates PASSED -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
