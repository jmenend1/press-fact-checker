import axe from 'axe-core'

// jsdom no calcula colores: el contraste se comprueba en tokens.test.ts
export async function accessibilityViolations(element: Element): Promise<string[]> {
  const { violations } = await axe.run(element, {
    rules: { 'color-contrast': { enabled: false } },
  })
  return violations.map(({ id, help }) => `${id}: ${help}`)
}
