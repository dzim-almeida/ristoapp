import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { NOW } from '../fixtures'
import SubmitDialog from './SubmitDialog.vue'

let wrapper: VueWrapper | undefined
let confirmed = 0
let days: (string | null)[] = []

afterEach(() => {
  wrapper?.unmount()
  document.body.innerHTML = ''
  confirmed = 0
  days = []
})

const CHOICES = { previous: '2026-11-23', same: '2026-11-24' }

async function open(cutAt: string | null, period: Record<string, unknown> = {}) {
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(SubmitDialog, {
            open: true,
            code: 'CT-0041',
            subtitle: 'Contagem da semana · 148 insumos',
            items: 148,
            labels: { labels: 62, pots: 5 },
            cutAt,
            now: NOW,
            choices: CHOICES,
            closingDay: null,
            periodStart: null,
            coversAllItems: true,
            ...period,
            onConfirm: (day: string | null) => {
              confirmed += 1
              days.push(day)
            },
          }),
        ),
    },
    { attachTo: document.body },
  )
  await flushPromises()
}
const text = () => document.querySelector('[role="dialog"]')!.textContent ?? ''
const period = () => document.querySelector('[data-part="closing-period"]')!.textContent?.replace(/\s+/g, ' ').trim() ?? ''
const options = () => [...document.querySelectorAll<HTMLElement>('[data-part="closing-period"] [role="radio"]')]
const submitButton = () =>
  [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Enviar contagem')!
async function pick(title: string) {
  options().find((option) => option.textContent?.includes(title))!.click()
  await flushPromises()
}

describe('SubmitDialog', () => {
  it('says the cut: now on the first submission, the one written on a new one', async () => {
    // Stock-Count 19 · case 11
    await open(null)
    expect(text()).toContain('Enviar a contagem CT-0041?')
    expect(document.querySelector('[data-part="submit-cards"]')!.textContent?.replace(/\s+/g, ' ').trim()).toBe('Insumos148Etiquetas lidas62Potes pesados5')
    expect(text()).toContain('O primeiro envio é o corte da semana')
    // F11 (2026-12-04): the cut is the moment of the submission, not the one the dialog opened
    expect(document.querySelector('[data-part="cut"]')!.textContent).toBe('Corte: ao enviar, hoje (24/11/2026)')
    await pick('Seg, 23/11')
    submitButton().click()
    expect(confirmed).toBe(1)
    wrapper!.unmount()

    await open('2026-11-23T17:10:00Z', { choices: null, closingDay: '2026-11-23' })
    expect(document.querySelector('[data-part="cut"]')!.textContent).toBe('Corte: 23/11/2026 às 14:10')
  })

  it('shows the period with the fixed start, the two days unmarked and the button off; the three texts', async () => {
    // Stock-Count 32 · case 1
    await open(null, { periodStart: '2026-11-17' })
    expect(period()).toContain('Período desta contagem')
    expect(document.querySelector('[data-part="period-start"]')!.textContent?.trim()).toBe('De 17/11')
    expect(document.querySelector('[data-part="closing-period"] input')).toBeNull()
    expect(period()).toContain('Até que dia esta contagem vale?')
    expect(options().map((option) => option.textContent?.replace(/\s+/g, ' ').trim())).toEqual(['Seg, 23/11Dia anterior', 'Ter, 24/11Hoje'])
    expect(options().every((option) => option.getAttribute('aria-checked') === 'false')).toBe(true)
    expect(period()).toContain('As vendas até o dia marcado entram nesta contagem. Contou antes de abrir? Marque o dia anterior.')
    expect(submitButton().disabled).toBe(true)
    wrapper!.unmount()

    await open(null)
    expect(period()).toContain('Primeira contagem completa: não há início para comparar.')
    expect(document.querySelector('[data-part="period-start"]')).toBeNull()
    wrapper!.unmount()

    await open(null, { coversAllItems: false, periodStart: null })
    expect(period()).toContain('Contagem de parte dos insumos: cada um é comparado desde a própria última contagem.')
  })

  it('enables the button on a marked day, sends it, hides a later start and comes back unmarked', async () => {
    // Stock-Count 32 · case 2
    await open(null, { periodStart: '2026-11-24' })
    // The start is not after "same": it shows before a day is marked
    expect(document.querySelector('[data-part="period-start"]')!.textContent?.trim()).toBe('De 24/11')

    await pick('Seg, 23/11')
    expect(submitButton().disabled).toBe(false)
    // A start after the marked day goes away
    expect(document.querySelector('[data-part="period-start"]')).toBeNull()
    submitButton().click()
    expect(days).toEqual(['2026-11-23'])

    await wrapper!.setProps({})
    wrapper!.unmount()
    await open(null, { periodStart: '2026-11-17' })
    expect(options().every((option) => option.getAttribute('aria-checked') === 'false')).toBe(true)
  })

  it('shows the period written on a new submission, without options, and sends no day', async () => {
    // Stock-Count 32 · case 3
    await open('2026-11-23T17:10:00Z', { choices: null, closingDay: '2026-11-23', periodStart: '2026-11-17' })
    expect(document.querySelector('[data-part="period-text"]')!.textContent?.trim()).toBe('De 17/11 até 23/11')
    expect(options()).toHaveLength(0)
    expect(submitButton().disabled).toBe(false)
    submitButton().click()
    expect(days).toEqual([null])
    wrapper!.unmount()

    await open('2026-11-23T17:10:00Z', { choices: null, closingDay: '2026-11-23', periodStart: null })
    expect(document.querySelector('[data-part="period-text"]')!.textContent?.trim()).toBe('Até 23/11')
  })

  it('shows the error of the day in the dialog', async () => {
    // Stock-Count 32 §4
    await open(null, { error: 'Escolha o dia que esta contagem fecha.' })
    expect(document.querySelector('[data-part="submit-error"]')!.textContent).toContain('Escolha o dia que esta contagem fecha.')
  })
})
