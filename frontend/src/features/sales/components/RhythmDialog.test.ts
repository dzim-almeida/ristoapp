import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import RhythmDialog from './RhythmDialog.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function openDialog(props: Record<string, unknown> = {}) {
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(RhythmDialog, { open: true, rhythm: 'weekly', ...props })) }, {
    attachTo: document.body,
  })
  await flushPromises()
  return document.querySelector<HTMLElement>('[role="dialog"]')!
}

const button = (dialog: HTMLElement, text: string) =>
  [...dialog.querySelectorAll('button')].find((node) => node.textContent?.trim() === text)!

describe('RhythmDialog', () => {
  it('offers the three rhythms with their warning and saves the chosen one', async () => {
    // Sales 10 · case 10
    const dialog = await openDialog()

    expect(dialog.querySelector('h2')!.textContent).toContain('Ritmo de lançamento')
    expect(dialog.textContent).toContain('Com que frequência você lança as vendas? O sistema só avisa quando passar do ritmo. Você pode lançar quando quiser.')
    const radios = [...dialog.querySelectorAll('[role="radio"]')]
    expect(radios.map((radio) => radio.textContent?.replace(/\s+/g, ' ').trim())).toEqual([
      'DiárioLanço as vendas todo dia Avisa depois de 2 dias',
      'SemanalLanço as vendas toda semana Avisa depois de 9 dias',
      'MensalLanço as vendas todo mês Avisa depois de 35 dias',
    ])
    expect(radios[1]!.getAttribute('aria-checked')).toBe('true')
    expect(button(dialog, 'Salvar ritmo').disabled).toBe(true)

    ;(radios[2] as HTMLElement).click()
    await flushPromises()
    expect(button(dialog, 'Salvar ritmo').disabled).toBe(false)
    button(dialog, 'Salvar ritmo').click()
    await flushPromises()

    expect(wrapper!.findComponent(RhythmDialog).emitted('save')).toEqual([['monthly']])
  })

  it('paints each rhythm with its risk color: green, amber and red', async () => {
    // Sales 10 · revision (risk colors)
    const dialog = await openDialog({ rhythm: 'daily' })

    const radios = [...dialog.querySelectorAll<HTMLElement>('[role="radio"]')]
    const badges = radios.map((radio) => radio.querySelector('[data-part="badge"] span')!.className)
    expect(badges[0]).toContain('text-success-text')
    expect(badges[1]).toContain('text-amber')
    expect(badges[2]).toContain('text-danger-text')
    expect(radios[0]!.className).toContain('bg-success-soft')

    radios[1]!.click()
    await flushPromises()
    expect(radios[1]!.className).toContain('bg-amber-soft')

    radios[2]!.click()
    await flushPromises()
    expect(radios[2]!.className).toContain('bg-primary-soft')
  })

  it('shows the error and stays open', async () => {
    // Sales 10 · case 10
    const dialog = await openDialog({ error: 'Não foi possível salvar o ritmo.' })

    expect(dialog.querySelector('[role="alert"]')!.textContent).toContain('Não foi possível salvar o ritmo.')
  })
})
