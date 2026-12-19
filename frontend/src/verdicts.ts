export const VERDICTS = {
  TRUE: { label: 'Cierto', icon: '✓' },
  MOSTLY_TRUE: { label: 'Mayormente cierto', icon: '◐' },
  MISLEADING: { label: 'Engañoso', icon: '!' },
  FALSE: { label: 'Falso', icon: '✕' },
  UNVERIFIABLE: { label: 'No verificable', icon: '?' },
} as const

export type Verdict = keyof typeof VERDICTS

export const CONFIDENCE_LABELS = { HIGH: 'alta', MEDIUM: 'media', LOW: 'baja' } as const

export type Confidence = keyof typeof CONFIDENCE_LABELS
