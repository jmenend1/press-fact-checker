import { mount } from '@vue/test-utils'
import { expect, test } from 'vitest'
import VerdictBadge from '../src/components/VerdictBadge.vue'
import { type Verdict, VERDICTS } from '../src/verdicts'

test.each(Object.keys(VERDICTS) as Verdict[])('%s shows text and icon, not only color', (verdict) => {
  const badge = mount(VerdictBadge, { props: { verdict } })
  expect(badge.text()).toContain(VERDICTS[verdict].label)
  expect(badge.get('[aria-hidden="true"]').text()).toBe(VERDICTS[verdict].icon)
})

test('every verdict has a different icon', () => {
  const icons = Object.values(VERDICTS).map(({ icon }) => icon)
  expect(new Set(icons).size).toBe(5)
})
