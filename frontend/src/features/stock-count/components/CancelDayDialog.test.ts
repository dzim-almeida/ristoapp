import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import CancelDayDialog from './CancelDayDialog.vue'

let wrapper: VueWrapper | undefined
let confirmed: string[] = []

afterEach(() => {
  wrapper?.unmount()
  document.body.innerHTML = ''
  confirmed = []
})

async function open() {
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(CancelDayDialog, { open: true, routineName: 'Estoque Semanal', date: '2026-11-17', overdue: true, onConfirm: (reason: string) => confirmed.push(reason) }),
        ),
    },
    { attachTo: document.body },
  )
  await flushPromises()
}

const textarea = () => document.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
const confirmButton = () => [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Cancelar o dia')!
async function type(text: string) {
  textarea().value = text
  textarea().dispatchEvent(new Event('input'))
  await flushPromises()
}

describe('CancelDayDialog', () => {
  it('names the day and enables the action from 10 characters', async () => {
    // Stock-Count 09 · case 29
    await open()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Estoque Semanal · Ter 17/11/2026 · Ocorrência atrasada')
    expect(document.body.textContent).toContain('0/500')

    await type('Feriado')
    expect(confirmButton().disabled).toBe(true)

    await type('Feriado municipal')
    expect(confirmButton().disabled).toBe(false)
    confirmButton().click()
    expect(confirmed).toEqual(['Feriado municipal'])
  })

  it('refuses a reason over 500 characters', async () => {
    await open()
    await type('a'.repeat(501))
    textarea().dispatchEvent(new Event('blur'))
    await flushPromises()

    expect(confirmButton().disabled).toBe(true)
    expect(document.body.textContent).toContain('O motivo pode ter até 500 caracteres.')
  })
})
