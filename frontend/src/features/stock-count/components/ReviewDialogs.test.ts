import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { PENDINGS } from '../fixtures'
import type { Pending } from '../types'
import FoundLabelDialog from './FoundLabelDialog.vue'
import UsedLabelJustifyDialog from './UsedLabelJustifyDialog.vue'

const USED = PENDINGS.required[2] as Pending
let wrapper: VueWrapper | undefined
let events: unknown[][] = []

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  events = []
  document.body.innerHTML = ''
})

async function open(component: object, props: Record<string, unknown>) {
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(component, { open: true, ...props })) }, { attachTo: document.body })
  await flushPromises()
}
const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const button = (text: string) => [...dialog().querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.trim() === text)!
async function type(selector: string, text: string) {
  const field = dialog().querySelector<HTMLInputElement | HTMLTextAreaElement>(selector)!
  field.value = text
  field.dispatchEvent(new Event('input'))
  await flushPromises()
}

describe('FoundLabelDialog (D06c-3b)', () => {
  it('registers the reversal with a justification and the password, and writes nothing (case 06)', async () => {
    // Stock-Count 32 §16 · case 06 and D5 (decision 172)
    await open(FoundLabelDialog, { pending: USED, unit: 'kg', onConfirm: (reason: string, password: string) => events.push(['confirm', reason, password]) })
    expect(dialog().textContent).toContain('Estorno da leitura pelo admin')
    expect(dialog().textContent).toContain('A decisão é registrada.')
    expect(dialog().textContent).toContain('O lançamento sai na validação.')
    expect(dialog().querySelector('input[type="password"]')).not.toBeNull()
    button('Registrar estorno').click()
    await flushPromises()
    expect(events).toEqual([])
    await type('textarea', 'Porção achada na geladeira: a leitura foi feita por engano.')
    button('Registrar estorno').click()
    await flushPromises()
    expect(events).toEqual([])
    await type('input[type="password"]', 'senha-do-admin')
    button('Registrar estorno').click()
    await flushPromises()
    expect(events).toEqual([['confirm', 'Porção achada na geladeira: a leitura foi feita por engano.', 'senha-do-admin']])
  })
})

describe('UsedLabelJustifyDialog (F04n)', () => {
  it('justifies with at least 10 characters and offers no "Devolver" (F04n)', async () => {
    // Stock-Count 32 §10.3 · frame F04n
    await open(UsedLabelJustifyDialog, { title: 'Porção 3 já foi usada', subtitle: 'Molho de Tomate Rústico', onConfirm: (reason: string) => events.push(['confirm', reason]) })
    expect(dialog().textContent).toContain('A porção continua usada. Nada é gravado no estoque.')
    expect(dialog().textContent).not.toContain('Devolver')
    await type('textarea', 'curta')
    button('Justificar').click()
    await flushPromises()
    expect(events).toEqual([])
    expect(dialog().textContent).toContain('Mínimo de 10 caracteres')
    await type('textarea', 'A porção foi achada na geladeira, fechada.')
    button('Justificar').click()
    await flushPromises()
    expect(events).toEqual([['confirm', 'A porção foi achada na geladeira, fechada.']])
  })
})
