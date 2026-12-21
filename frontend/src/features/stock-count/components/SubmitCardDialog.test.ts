import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { CARLA } from '../test-support/fixtures'
import SubmitCardDialog from './SubmitCardDialog.vue'

let wrapper: VueWrapper | undefined
let confirmed = 0
afterEach(() => {
  wrapper?.unmount()
  document.body.innerHTML = ''
  confirmed = 0
})

async function open(props: { foreign?: boolean; self?: boolean } = {}) {
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(SubmitCardDialog, { open: true, card: { name: 'Bebidas do Salão', counted: 5, excluded: 1, responsible: CARLA }, onConfirm: () => (confirmed += 1), ...props }),
        ),
    },
    { attachTo: document.body },
  )
  await flushPromises()
}
const dialog = () => document.querySelector('[role="dialog"]')!.textContent ?? ''
const button = (label: string) => [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === label)!

describe('SubmitCardDialog', () => {
  it('says the card turns read only and confirms', async () => {
    // Stock-Count 56 · §8.6
    await open()
    expect(dialog()).toContain('Enviar o cartão Bebidas do Salão?')
    expect(dialog()).toContain('5 insumos · 1 excluído')
    expect(dialog()).toContain('o cartão fica só para leitura')
    expect(dialog()).not.toContain('no lugar dele')
    button('Enviar cartão').click()
    expect(confirmed).toBe(1)
  })

  it('warns the admin who sends a card of another person', async () => {
    // Stock-Count 56 · §8.6
    await open({ foreign: true })
    expect(dialog()).toContain('Este cartão é de Carla Lima. Você vai enviá-lo no lugar dele.')
  })

  it('tells the cook to warn the admin to correct (Stock-Count 57 · case 27)', async () => {
    await open({ self: true })
    expect(dialog()).toContain('Se precisar corrigir, avise o administrador: ele pede a recontagem.')
    expect(dialog()).not.toContain('Para corrigir, o administrador pede a recontagem dos itens.')
  })
})
