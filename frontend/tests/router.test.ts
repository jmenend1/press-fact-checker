import { mount } from '@vue/test-utils'
import { createPinia } from 'pinia'
import { createMemoryHistory } from 'vue-router'
import { expect, test } from 'vitest'
import App from '../src/App.vue'
import { buildRouter } from '../src/router'
import { accessibilityViolations } from './axe'

async function visit(path: string) {
  const router = buildRouter(createMemoryHistory())
  await router.push(path)
  return mount(App, { global: { plugins: [createPinia(), router] }, attachTo: document.body })
}

test('the main page is at the root', async () => {
  expect((await visit('/')).get('h1').text()).toBe('Verificación de datos')
})

test('an unknown address offers a way back', async () => {
  const page = await visit('/no-existe')
  expect(page.get('h1').text()).toBe('Esta página no existe')
  expect(page.get('main a').attributes('href')).toBe('/')
  expect(await accessibilityViolations(page.element)).toEqual([])
})
