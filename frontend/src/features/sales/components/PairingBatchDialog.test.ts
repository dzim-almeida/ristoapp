import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h, ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { pairingProducts } from '../fixtures'
import PairingBatchDialog from './PairingBatchDialog.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function ask(count: number, kind: 'ignore' | 'rest' | 'undo') {
  const dialog = ref<InstanceType<typeof PairingBatchDialog> | null>(null)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(PairingBatchDialog, { ref: dialog, revenuePercent: '84.0' })) },
    { attachTo: document.body },
  )
  dialog.value!.ask(pairingProducts().slice(0, count), kind)
  await flushPromises()
  return document.querySelector('[role="alertdialog"]')!.textContent
}

describe('PairingBatchDialog', () => {
  it('says what ignoring many leaves out, with the suggestions that stop counting', async () => {
    // Sales 17 · cases 13 and 14; Sales 34
    const text = await ask(5, 'rest')

    expect(text).toContain('Ignorar os 5 produtos restantes?')
    expect(text).toContain('Eles ficam fora do consumo esperado, neste e nos próximos lançamentos.')
    expect(text).toContain('3 têm sugestão de ligação, que deixa de valer.')
    expect(text).toContain('O faturamento com ficha ou revenda continua em 84%.')
    expect(text).toContain('Você pode desfazer cada um em “Ignorados”.')
    expect(text).not.toContain('comparação')
  })

  it('speaks of one product in the singular', async () => {
    // Code review of Sales 17
    const text = await ask(1, 'ignore')

    expect(text).toContain('Ignorar 1 produto?')
    expect(text).toContain('Ele fica fora do consumo esperado, neste e nos próximos lançamentos.')
    expect(text).toContain('1 tem sugestão de ligação, que deixa de valer.')
    expect(text).toContain('Você pode desfazer em “Ignorados”.')
  })

  it('says where the undone ones go', async () => {
    // Sales 19 · case 09
    const text = await ask(1, 'undo')

    expect(text).toContain('Desfazer 1 ligação?')
    expect(text).toContain('O produto volta a “A ligar”, com a sugestão do sistema.')
    expect(text).toContain('Até ser ligado de novo, fica fora do consumo esperado.')
  })
})
