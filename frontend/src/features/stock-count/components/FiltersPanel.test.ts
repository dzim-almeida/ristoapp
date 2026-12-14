import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { mockScreenWidth } from '../test-support/test-screen'
import FiltersPanel from './FiltersPanel.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  document.body.innerHTML = ''
  vi.unstubAllGlobals()
})

function mountPanel(activeCount: number) {
  const onClear = vi.fn()
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(FiltersPanel, { activeCount, onClear }, {
            search: () => h('input', { 'data-part': 'search', 'aria-label': 'Buscar' }),
            default: () => h('select', { 'data-part': 'filter', 'aria-label': 'Filtrar' }),
          }),
        ),
    },
    { attachTo: document.body },
  )
  return { onClear }
}

describe('FiltersPanel', () => {
  it('keeps the filters in the bar off the phone', () => {
    // Stock-Count 13 · case 7
    mockScreenWidth(768)
    mountPanel(2)

    expect(document.querySelector('[data-part="search"]')).not.toBeNull()
    expect(document.querySelector('[data-part="filter"]')).not.toBeNull()
    expect(document.querySelector('[data-part="filters-button"]')).toBeNull()
  })

  it('also opens the panel on a phone held sideways (640 to 767 px), where the bar would stack the filters', () => {
    // Responsive review 2026-12-14 · landscape phone
    mockScreenWidth(700)
    mountPanel(0)

    expect(document.querySelector('[data-part="filters-button"]')).not.toBeNull()
    expect(document.querySelector('[data-part="filter"]')).toBeNull()
  })

  it('opens the filters in a panel on the phone', async () => {
    // Stock-Count 13 · case 8
    mockScreenWidth(390)
    const { onClear } = mountPanel(2)

    expect(document.querySelector('[data-part="search"]')).not.toBeNull()
    expect(document.querySelector('[data-part="filter"]')).toBeNull()
    const button = document.querySelector<HTMLButtonElement>('[data-part="filters-button"]')!
    expect(button.getAttribute('aria-label')).toBe('Filtros, 2 ativos')

    button.click()
    await flushPromises()
    const panel = document.querySelector('[role="dialog"]')!
    expect(panel.textContent).toContain('Filtros')
    expect(panel.querySelector('[data-part="filter"]')).not.toBeNull()

    const buttons = [...panel.querySelectorAll('button')]
    buttons.find((entry) => entry.textContent?.trim() === 'Limpar filtros')!.click()
    expect(onClear).toHaveBeenCalledOnce()
    buttons.find((entry) => entry.textContent?.trim() === 'Ver resultados')!.click()
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')?.getAttribute('data-state') ?? 'closed').toBe('closed')
  })
})
