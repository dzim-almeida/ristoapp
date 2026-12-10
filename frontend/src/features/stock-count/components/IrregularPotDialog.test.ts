import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { PENDINGS } from '../test-support/fixtures'
import type { Pending } from '../types'
import IrregularPotDialog from './IrregularPotDialog.vue'

const USED = PENDINGS.required[2] as Pending
/** A pot weighed 1,25 kg over a balance of 1 kg: 0,25 kg above, over the 5% (0,05 kg). */
const POT: Pending = {
  kind: 'pot_irregular',
  item: { id: USED.item.id, name: 'Molho de Tomate Rústico' },
  label: { portion_id: 'd3e4f5a6-b7c8-4d9e-8f0a-1b2c3d4e5f60', lot_code: 'L-0240', label: 'Lote inteiro', label_code: 'L-0240' },
  quantity: '0.250',
  tolerance: '0.050',
  reason: null,
  exit: null,
  use_id: null,
}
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

describe('IrregularPotDialog (pot weighed above its balance)', () => {
  it('says the weight and the balance, and accepts the weight with a reason and a new label, checked by default (case 05)', async () => {
    // Stock-Count 32 §1 item 2, §10.2 and decision 153; no frame (decision of the user, revision 5)
    await open(IrregularPotDialog, { pending: POT, unit: 'kg', weight: '1.250', onAccept: (reason: string, reissue: boolean) => events.push(['accept', reason, reissue]) })
    expect(dialog().textContent).toContain('Pote com peso irregular')
    expect(dialog().textContent).toContain('O pote pesou 1,25 kg, acima do saldo de 1 kg em mais de 5%.')
    const reissue = dialog().querySelector<HTMLInputElement>('input[type="checkbox"]')!
    expect(reissue.closest('label')!.textContent).toContain('Emitir nova etiqueta')
    expect(reissue.checked).toBe(true)
    await type('textarea', 'curto')
    button('Aceitar o peso').click()
    await flushPromises()
    expect(events).toEqual([])
    expect(dialog().textContent).toContain('Explique o motivo com ao menos 10 caracteres.')
    await type('textarea', 'Pote completado com molho do mesmo lote.')
    button('Aceitar o peso').click()
    await flushPromises()
    expect(events).toEqual([['accept', 'Pote completado com molho do mesmo lote.', true]])
  })

  it('accepts the weight without a new label when unchecked, and asks a recount instead', async () => {
    // Stock-Count 32 §10.2: "Aceitar o peso" (reason and "Emitir nova etiqueta") or "Pedir recontagem"
    await open(IrregularPotDialog, {
      pending: POT,
      unit: 'kg',
      weight: '1.250',
      onAccept: (reason: string, reissue: boolean) => events.push(['accept', reason, reissue]),
      onRecount: () => events.push(['recount']),
    })
    dialog().querySelector<HTMLInputElement>('input[type="checkbox"]')!.click()
    await flushPromises()
    await type('textarea', 'Pote completado com molho do mesmo lote.')
    button('Aceitar o peso').click()
    await flushPromises()
    button('Pedir recontagem').click()
    await flushPromises()
    expect(events).toEqual([['accept', 'Pote completado com molho do mesmo lote.', false], ['recount']])
  })
})
