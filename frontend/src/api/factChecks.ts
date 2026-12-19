import type { Confidence, Verdict } from '../verdicts'

// Solo los campos que se pintan. El hito 7 genera estos tipos desde OpenAPI
export interface Evidence {
  evidence_id: string
  source: string
  url: string
  retrieved_at: string
}

export interface Report {
  claim: { literal_text: string }
  proposal: { verdict: Verdict; confidence: Confidence | null; justification: string }
  evidence: Evidence[]
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init)
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return response.json()
}

export async function verify(text: string): Promise<Report[]> {
  const { id } = await request<{ id: string }>('/api/fact-checks', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  })
  return (await request<{ reports: Report[] }>(`/api/fact-checks/${id}`)).reports
}
