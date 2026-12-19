import { flushPromises, mount } from '@vue/test-utils'
import { createPinia } from 'pinia'
import { expect, test, vi } from 'vitest'
import type { Report } from '../src/api/factChecks'
import HomeView from '../src/views/HomeView.vue'
import { accessibilityViolations } from './axe'

const REPORT: Report = {
  claim: { literal_text: 'El paro juvenil bajó un 10 % en 2024' },
  proposal: { verdict: 'MOSTLY_TRUE', confidence: 'LOW', justification: 'Solo cuadra una lectura.' },
  evidence: [
    {
      evidence_id: 'epa',
      source: 'INE, EPA',
      url: 'https://www.ine.es/',
      retrieved_at: '2026-12-19T12:00:00Z',
    },
  ],
}

function respondWith(reports: Report[]) {
  const fetchMock = vi
    .fn()
    .mockResolvedValueOnce(Response.json({ id: 'abc' }, { status: 201 }))
    .mockResolvedValueOnce(Response.json({ id: 'abc', reports }))
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

async function mountAndVerify() {
  const view = mount(HomeView, { global: { plugins: [createPinia()] }, attachTo: document.body })
  await view.get('button').trigger('click')
  return view
}

test('shows its title', async () => {
  const view = mount(HomeView, { global: { plugins: [createPinia()] }, attachTo: document.body })
  expect(view.get('h1').text()).toBe('Verificación de datos')
  expect(await accessibilityViolations(view.element)).toEqual([])
})

test('reads back the fact check it started and shows evidence before the proposal', async () => {
  const fetchMock = respondWith([REPORT])
  const view = await mountAndVerify()
  await flushPromises()

  expect(fetchMock).toHaveBeenLastCalledWith('/api/fact-checks/abc', undefined)
  expect(view.text()).toContain('Mayormente cierto')
  expect(view.text().indexOf('INE, EPA')).toBeLessThan(view.text().indexOf('Propuesta de la IA'))
  expect(await accessibilityViolations(view.element)).toEqual([])
})

test('announces that it is loading and does not send the request twice', async () => {
  const fetchMock = vi.fn(() => new Promise<Response>(() => {}))
  vi.stubGlobal('fetch', fetchMock)
  const view = await mountAndVerify()
  await view.get('button').trigger('click')

  expect(view.get('[role="status"]').text()).toContain('Verificando')
  expect(fetchMock).toHaveBeenCalledTimes(1)
  expect(await accessibilityViolations(view.element)).toEqual([])
})

test.each([
  ['the server fails', () => Promise.resolve(new Response('', { status: 500 }))],
  ['there is no connection', () => Promise.reject(new TypeError('network'))],
])('explains what to do when %s', async (_, response) => {
  vi.stubGlobal('fetch', vi.fn(response))
  const view = await mountAndVerify()
  await flushPromises()

  expect(view.get('[role="alert"]').text()).toContain('Vuelve a intentarlo')
  expect(view.get('button').attributes('disabled')).toBeUndefined()
  expect(await accessibilityViolations(view.element)).toEqual([])
})

test('says so when the text has no claims', async () => {
  respondWith([])
  const view = await mountAndVerify()
  await flushPromises()

  expect(view.get('[role="status"]').text()).toContain('No hay afirmaciones')
  expect(await accessibilityViolations(view.element)).toEqual([])
})
