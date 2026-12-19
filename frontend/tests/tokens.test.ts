import { readFileSync } from 'node:fs'
import { expect, test } from 'vitest'

const tokens = Object.fromEntries(
  [...readFileSync('src/styles/tokens.css', 'utf8').matchAll(/--([\w-]+):\s*(#[0-9a-f]{6});/g)].map(
    (match) => [match[1], match[2]],
  ),
) as Record<string, string>

// Fórmula de WCAG 2.2
function luminance(hex: string): number {
  const channel = (start: number) => {
    const value = parseInt(hex.slice(start, start + 2), 16) / 255
    return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4
  }
  return 0.2126 * channel(1) + 0.7152 * channel(3) + 0.0722 * channel(5)
}

function contrast(foreground: string, background: string): number {
  const [light, dark] = [luminance(tokens[foreground]!), luminance(tokens[background]!)].sort(
    (a, b) => b - a,
  ) as [number, number]
  return (light + 0.05) / (dark + 0.05)
}

const VERDICT_NAMES = ['true', 'mostly-true', 'misleading', 'false', 'unverifiable']

test.each<[string, string]>([
  ['color-text', 'color-background'],
  ['color-text-muted', 'color-background'],
  ['color-action', 'color-background'],
  ['color-on-action', 'color-action'],
  ['color-error', 'color-background'],
  ...VERDICT_NAMES.map((name) => [`verdict-${name}`, `verdict-${name}-background`] as [string, string]),
])('%s on %s reaches the 4.5:1 contrast of WCAG AA', (foreground, background) => {
  expect(contrast(foreground, background)).toBeGreaterThanOrEqual(4.5)
})
