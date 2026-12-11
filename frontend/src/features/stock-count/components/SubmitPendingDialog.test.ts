import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import SubmitPendingDialog from './SubmitPendingDialog.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  document.body.innerHTML = ''
})

describe('SubmitPendingDialog', () => {
  it('shows the count, five names and how many more', async () => {
    // Stock-Count 10 · case 28
    const names = ['Água com Gás', 'Gin London Dry', 'Vodka', 'Rum', 'Tônica', 'Limão']
    wrapper = mount(
      { render: () => h(BaseTooltipProvider, () => h(SubmitPendingDialog, { open: true, pendingCount: 8, items: names.map((name, index) => ({ name, semi: index === 1 })) })) },
      { attachTo: document.body },
    )
    await flushPromises()

    expect(document.querySelector('[data-part="pending-count"]')!.textContent).toBe('8 pendências')
    expect([...document.querySelectorAll('[data-part="pending-names"] li')].map((row) => row.textContent?.replace(/\s+/g, ' ').trim())).toEqual(
      names.slice(0, 5).map((name, index) => `${name}${index === 1 ? 'Falta concluir' : 'Sem medição'}`),
    )
    expect(document.querySelector('[data-part="pending-more"]')!.textContent).toBe('e mais 3 itens')
    // Stock-Count 19: the semi-prepared one is concluded; an unread label does not stop the submission
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Ainda falta medir')
    // Stock-Count 32 §10.2 · frame E04n: the label not found does not stop the submission
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Etiqueta não encontrada não impede o envio')
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('"Saída sem leitura"')
  })
})
