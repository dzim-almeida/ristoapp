import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { executionInProgress, PENDINGS, RESULT_SUMMARY } from '../test-support/fixtures'
import ValidateDialog from './ValidateDialog.vue'

let wrapper: VueWrapper | undefined
let events: unknown[][] = []

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  events = []
  document.body.innerHTML = ''
})

async function open(props: Record<string, unknown> = {}) {
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(ValidateDialog, {
            open: true,
            execution: executionInProgress({ status: 'awaiting_validation' }),
            summary: RESULT_SUMMARY,
            cutAt: PENDINGS.cut_at,
            unresolved: 0,
            classified: null,
            onConfirm: (...args: unknown[]) => events.push(['confirm', ...args]),
            onPendings: () => events.push(['pendings']),
            ...props,
          }),
        ),
    },
    { attachTo: document.body },
  )
  await flushPromises()
}

const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const button = (text: string) => [...dialog().querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.trim() === text)!
const box = () => dialog().querySelector<HTMLInputElement>('input[type="checkbox"]')!
async function type(selector: string, text: string) {
  const field = dialog().querySelector<HTMLInputElement>(selector)!
  field.value = text
  field.dispatchEvent(new Event('input'))
  await flushPromises()
}

describe('ValidateDialog', () => {
  it('lists what will be written: the counted, the shortages, the surpluses and the net difference (F05n)', async () => {
    // Stock-Count 32 §10.2 · frame F05n-a
    await open()
    const summary = dialog().querySelector('[data-part="validate-summary"]')!.textContent?.replace(/\s+/g, ' ')
    expect(summary).toContain('O que vai ser gravado')
    expect(summary).toContain('Insumos contados')
    expect(summary).toContain('Faltas')
    expect(summary).toContain('Sobras')
    expect(summary).toContain('Diferença total')
    expect(summary).not.toContain('Não encontradas, classificadas')
  })

  it('shows the labels not found already classified, and only then', async () => {
    // Stock-Count 32 §10.2 · frame F05n-c
    await open({ classified: '1 descartada · 2 saída sem leitura' })
    expect(dialog().querySelector('[data-part="validate-summary"]')!.textContent).toContain('Não encontradas, classificadas')
    expect(dialog().querySelector('[data-part="validate-summary"]')!.textContent).toContain('1 descartada · 2 saída sem leitura')
  })

  it('with pendings unresolved, shows the card, keeps the box and "Validar e baixar" off, and "Ver pendências" asks the drawer (F05n-a)', async () => {
    // Stock-Count 32 §10.2 · case 03 and F05n-a
    await open({ unresolved: 6 })
    expect(dialog().querySelector('[data-part="unresolved"]')!.textContent).toContain('6 pendências sem resolver')
    expect(box().disabled).toBe(true)
    expect(button('Validar e baixar').disabled).toBe(true)
    button('Ver pendências').click()
    expect(events).toEqual([['pendings']])
  })

  it('without pendings, says they are resolved and enables "Validar e baixar" once the box is checked (F05n-b and F05n-c)', async () => {
    // Stock-Count 32 §15 (acceptance: "Validar" waits for the purchases box)
    await open()
    expect(dialog().querySelector('[data-part="unresolved"]')).toBeNull()
    expect(dialog().textContent).toContain('Todas as pendências estão resolvidas.')
    expect(button('Validar e baixar').disabled).toBe(true)
    box().click()
    await flushPromises()
    expect(button('Validar e baixar').disabled).toBe(false)
    button('Validar e baixar').click()
    expect(events).toEqual([['confirm', true, '']])
  })

  it('asks the admin password only when a reading is reversed, and sends it with the confirmation (case 06)', async () => {
    // Stock-Count 32 §16 · case 06 and revision 4: the password is asked here, not in the reversal dialog
    await open({ reversals: 1 })
    const password = () => dialog().querySelector<HTMLInputElement>('input[type="password"]')
    expect(password()).not.toBeNull()
    expect(dialog().textContent).toContain('A senha é pedida porque há estorno de leitura nesta conferência.')
    box().click()
    await flushPromises()
    expect(button('Validar e baixar').disabled).toBe(true)
    await type('input[type="password"]', 'senha-do-admin')
    expect(button('Validar e baixar').disabled).toBe(false)
    button('Validar e baixar').click()
    expect(events).toEqual([['confirm', true, 'senha-do-admin']])
  })

  it('asks no password when no reading is reversed', async () => {
    // Stock-Count 32 §16 · case 06: only a reversal needs the password (the server checks it only then)
    await open()
    expect(dialog().querySelector('input[type="password"]')).toBeNull()
  })

  it('shows "Senha incorreta." under the password field', async () => {
    // Stock-Count 32 §16 · case 06: INVALID_PASSWORD refuses the validation, nothing is written
    await open({ reversals: 1, passwordError: 'Senha incorreta.' })
    expect(dialog().textContent).toContain('Senha incorreta.')
    expect(dialog().querySelector('[data-part="validate-error"]')).toBeNull()
  })

  it('says the validation is definitive and writes the window of the purchases', async () => {
    // Stock-Count 32 F05n-a: "A validação é definitiva."
    await open()
    expect(dialog().textContent).toContain('A validação é definitiva.')
    expect(dialog().querySelector('[data-part="window"]')!.textContent?.trim()).toContain('Fica no histórico com seu nome e a hora.')
  })

  it('shows the error of the purchases and the names the API refused', async () => {
    // Stock-Count 19 · case 16 and §7
    await open({ purchasesError: 'Confirme que as compras da janela estão lançadas.', error: 'Há sobra em insumo sem custo médio. Lance a Entrada antes de validar.', refusedNames: ['Molho de Pimenta Artesanal'] })
    expect(dialog().textContent).toContain('Confirme que as compras da janela estão lançadas.')
    expect(dialog().querySelector('[data-part="validate-error"]')!.textContent).toContain('Há sobra em insumo sem custo médio. Lance a Entrada antes de validar.')
    expect(dialog().querySelector('[data-part="refused-names"]')!.textContent).toBe('Molho de Pimenta Artesanal')
  })

  it('turns into F06 with the new pendings, and "Ver pendências" asks the drawer', async () => {
    // Stock-Count 19 · case 16
    await open({ newPendings: [{ kind: 'recount', name: 'Cerveja Long Neck 355 ml' }] })
    expect(dialog().textContent).toContain('Apareceu uma pendência')
    expect(dialog().querySelector('[data-part="new-pending"]')!.textContent).toContain('Cerveja Long Neck 355 ml: meça de novo')
    expect(button('Validar e baixar')).toBeUndefined()
    button('Ver pendências').click()
    expect(events).toEqual([['pendings']])
  })
})
