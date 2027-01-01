import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h, nextTick, ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { NOVEMBER_PERIODS } from '../../test-support/fixtures'
import { mockScreenWidth } from '../../test-support/test-screen'
import type { Periods } from '../../types'
import PeriodField from './PeriodField.vue'

let root: VueWrapper
let wrapper: VueWrapper
const shown = ref<Periods>()
const panel = () => document.body.querySelector<HTMLElement>('[role="dialog"]')
const button = (text: string) => [...panel()!.querySelectorAll('button')].find((each) => each.textContent!.includes(text))!

async function open(): Promise<void> {
  await wrapper.get('button').trigger('click')
  await flushPromises()
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-12-10T12:00:00Z'))
})
afterEach(() => {
  root.unmount()
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

describe('PeriodField', () => {
  const render = (periods: Periods = NOVEMBER_PERIODS) => {
    // The close button of the phone's panel has a tooltip, whose provider is in App.vue
    shown.value = periods
    root = mount({ render: () => h(BaseTooltipProvider, () => h(PeriodField, { periods: shown.value })) }, { attachTo: document.body })
    wrapper = root.findComponent(PeriodField)
  }

  it('says the period in use and opens the list in a floating panel, on the chosen option', async () => {
    // Dashboard 08 · case 03
    render()
    const field = wrapper.get('button')
    expect(field.text()).toContain('Novembro · 2 ciclos')
    expect(field.text()).toContain('26/10 a 03/12')
    expect(field.attributes('aria-label')).toBe('Período: Novembro · 2 ciclos, 26/10 a 03/12')

    await open()

    expect(panel()!.getAttribute('aria-label')).toBe('Período')
    expect(panel()!.querySelector('[data-part="drawer-handle"]')).toBeNull()
    expect(document.activeElement!.textContent).toContain('Novembro')
  })

  it('opens the bottom panel on a phone, with the note out of the scroll', async () => {
    // case 03
    mockScreenWidth(390)
    render()
    await open()

    expect(panel()!.querySelector('[data-part="drawer-handle"]')).not.toBeNull()
    expect(panel()!.querySelector('[data-part="drawer-footer"]')!.textContent).toContain('Novembro · 2 ciclos completos')
    await vi.waitFor(() => expect(document.activeElement!.textContent).toContain('Novembro'))
  })

  it.each([1280, 390])('at %i px, choosing closes the list, tells the period and gives the focus back', async (width) => {
    // case 04
    mockScreenWidth(width)
    render()
    await open()

    button('Outubro').click()
    await flushPromises()

    expect(wrapper.emitted('select')).toEqual([[{ period: 'month', month: '2026-10' }]])
    await vi.waitFor(() => expect(panel()).toBeNull())
    await vi.waitFor(() => expect(document.activeElement).toBe(wrapper.get('button').element))
  })

  it('keeps the note in sight on a computer: only the options scroll', async () => {
    render()
    await open()

    const options = panel()!.querySelector('[data-part="options"]')!
    expect(options.className).toContain('overflow-y-auto')
    expect(options.querySelector('[data-part="period-note"]')).toBeNull()
    expect(panel()!.querySelector('[data-part="period-note"]')!.textContent).toContain('Novembro · 2 ciclos completos')
  })

  it('goes to the custom step and back, with the focus, and applies the range', async () => {
    render()
    await open()

    button('Personalizado').click()
    await flushPromises()
    expect(document.activeElement!.textContent).toBe('Personalizado')
    expect(panel()!.textContent).toContain('Contagens completas')

    button('Cancelar').click()
    await flushPromises()
    expect(document.activeElement!.textContent).toContain('Escolha a primeira e a última contagem')
    expect(wrapper.emitted('select')).toBeUndefined()

    button('Personalizado').click()
    await flushPromises()
    button('CT-0001').click()
    button('CT-0004').click()
    await flushPromises()
    button('Aplicar').click()
    await flushPromises()

    const [last, , , first] = NOVEMBER_PERIODS.counts
    expect(wrapper.emitted('select')).toEqual([[{ period: 'custom', firstCountId: first!.id, lastCountId: last!.id }]])
    await vi.waitFor(() => expect(panel()).toBeNull())
  })

  it('keeps the button, and its focus, while another period loads', async () => {
    render()
    const element = wrapper.get('button').element
    element.focus()

    shown.value = undefined
    await nextTick()

    expect(document.activeElement).toBe(element)
    expect(wrapper.get('button').attributes()).toMatchObject({ 'aria-label': 'Período: carregando', 'aria-busy': 'true' })
    await open()
    expect(panel()).toBeNull()
  })
})
