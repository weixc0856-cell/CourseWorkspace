/**
 * Light-Mode 3Blue1Brown Geometric Intuition Theme (Motion Canvas V2)
 *
 * Mirrors ManimSandbox/common/theme_light_3b1b.py (V2):
 * - #F7F6F2 warm paper + #CBD5E1 subtle architectural grid
 * - Restraint 3-accent palette (#1D4ED8 Cobalt, #C2410C Terracotta, #0F766E Teal)
 * - Bottom 22% strictly open for platform UI & bilingual subtitles
 */

export const LIGHT_3B1B = {
  colors: {
    bgWarm: '#F7F6F2',
    surface: '#EFECE6',
    gridLine: '#CBD5E1',
    divider: '#E2E8F0',
    ink: '#18181B',
    muted: '#71717A',
    cobalt: '#1D4ED8',
    cobaltFill: '#DBEAFE',
    terracotta: '#C2410C',
    terracottaFill: '#FFEDD5',
    teal: '#0F766E',
    tealFill: '#CCFBF1',
    crimson: '#B91C1C',
  },
  stroke: {
    widthPx: 2.6,
    fillTintOpacity: 0.14,
    dimOpacity: 0.18,
  },
  canvas916: {
    width: 1080,
    height: 1920,
    safeMarginX: 81,
    topZoneHeight: 268,    // Top 14%: badge + title + progress
    stageZoneHeight: 1228, // Middle 64%: clean stage + borderless MathTex
    bottomZoneHeight: 424, // Bottom 22%: open for subtitles & UI
  },
  motion: {
    fastDuration: 0.55,
    stdDuration: 0.80,
    slowDuration: 1.05,
    digestionPause: 1.0,
    lagRatio: 0.08,
    easingCubicBezier: [0.22, 1, 0.36, 1] as const,
  },
  fonts: {
    serif: '"CMU Serif", "Times New Roman", serif',
    sans: '"Microsoft YaHei", "Noto Sans SC", sans-serif',
    mono: '"Cascadia Mono", "JetBrains Mono", monospace',
  },
} as const;

export function tintStyle(hexColor: string, fillOpacity = LIGHT_3B1B.stroke.fillTintOpacity) {
  const alphaHex = Math.round(Math.max(0, Math.min(1, fillOpacity)) * 255)
    .toString(16)
    .padStart(2, '0');
  return {
    fill: `${hexColor}${alphaHex}`,
    stroke: hexColor,
    lineWidth: LIGHT_3B1B.stroke.widthPx,
  };
}
