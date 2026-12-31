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
  it('asks the posting frequency, offers three and saves the chosen one', async () => {
    // Sales 41 · case 10
    const dialog = await openDialog()

    expect(dialog.querySelector('h2')!.textContent).toContain('Frequência de lançamento')
    expect(dialog.textContent).toContain(
      'De quanto em quanto tempo você lança as vendas? O sistema avisa quando passar disso. Você pode lançar quando quiser.',
    )
    expect(dialog.textContent).not.toMatch(/ritmo/i)
    const radios = [...dialog.querySelectorAll('[role="radio"]')]
    expect(radios.map((radio) => radio.textContent?.replace(/\s+/g, ' ').trim())).toEqual([
      'DiáriaLanço as vendas todo dia Avisa depois de 2 dias',
      'SemanalLanço as vendas toda semana Avisa depois de 9 dias',
      'MensalLanço as vendas todo mês Avisa depois de 35 dias',
    ])
    expect(radios[1]!.getAttribute('aria-checked')).toBe('true')
    expect(button(dialog, 'Salvar').disabled).toBe(true)

    ;(radios[2] as HTMLElement).click()
    await flushPromises()
    button(dialog, 'Salvar').click()
    await flushPromises()

    expect(wrapper!.findComponent(RhythmDialog).emitted('save')).toEqual([['monthly']])
  })

  it('keeps every option and badge in neutral tones', async () => {
    // Sales 41 · case 10 (decision 257)
    const dialog = await openDialog({ rhythm: 'daily' })
    const radios = [...dialog.querySelectorAll<HTMLElement>('[role="radio"]')]

    for (const radio of radios) {
      expect(radio.querySelector('[data-part="badge"] span')!.className).not.toMatch(/success|amber|danger/)
      expect(radio.className).not.toMatch(/success|amber|primary-soft/)
    }
    radios[2]!.click()
    await flushPromises()
    expect(radios[2]!.className).toContain('bg-surface-muted')
  })

  it('shows the error and stays open', async () => {
    const dialog = await openDialog({ error: 'Não foi possível salvar a frequência.' })

    expect(dialog.querySelector('[role="alert"]')!.textContent).toContain('Não foi possível salvar a frequência.')
  })
})
