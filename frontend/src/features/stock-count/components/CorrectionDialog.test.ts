import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { h, ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { RESPONSIBLES, RESULT_ITEMS } from '../test-support/fixtures'
import { testRouter } from '../test-support/test-utils'
import CorrectionDialog from './CorrectionDialog.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function mountWith(component: object, props: Record<string, unknown>) {
  const router = testRouter()
  await router.push('/contagem')
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(component, props)) }, { attachTo: document.body, global: { plugins: [router] } })
  await flushPromises()
  return router
}

/** Types in the "Nome da contagem" field of the teleported dialog. */
async function typeName(text: string): Promise<void> {
  const input = document.querySelector<HTMLInputElement>('[role="dialog"] input[placeholder^="Ex.: Câmara"]')!
  input.value = text
  input.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

describe('CorrectionDialog', () => {
  it('marks every item, keeps only the divergent ones, and needs one', async () => {
    // Stock-Count 12 · case 16
    const confirmed: unknown[] = []
    await mountWith(CorrectionDialog, {
      open: true,
      code: 'CT-0031',
      items: RESULT_ITEMS,
      responsibles: RESPONSIBLES,
      selfId: RESPONSIBLES[2]!.id,
      onConfirm: (values: unknown) => confirmed.push(values),
    })
    const dialog = document.querySelector<HTMLElement>('[role="dialog"]')!
    const button = (text: string) => [...dialog.querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.trim() === text)!
    expect(dialog.textContent).toContain('Uma nova contagem avulsa, ligada a CT-0031, com os itens abaixo. O resultado original não muda.')
    expect(dialog.querySelector('[data-part="chosen-count"]')!.textContent).toBe('5 de 5 itens')

    button('Marcar com divergência').click()
    await flushPromises()
    expect(dialog.querySelector('[data-part="chosen-count"]')!.textContent).toBe('4 de 5 itens')
    // Stock-Count 55 · cases 30 and 31: the name opens empty and the button waits for it
    expect(dialog.querySelector<HTMLInputElement>('input[placeholder^="Ex.: Câmara"]')!.value).toBe('')
    expect(button('Criar contagem corretiva').disabled).toBe(true)
    await typeName('  Correção — bebidas ')
    expect(button('Criar contagem corretiva').disabled).toBe(false)
    button('Criar contagem corretiva').click()
    expect(confirmed).toEqual([
      { name: 'Correção — bebidas', itemIds: [RESULT_ITEMS[0]!.id, RESULT_ITEMS[1]!.id, RESULT_ITEMS[2]!.id, RESULT_ITEMS[4]!.id], responsibleId: RESPONSIBLES[2]!.id, modality: 'blind', instructions: '' },
    ])

    for (const box of dialog.querySelectorAll<HTMLInputElement>('[data-part="correction-item"] input')) {
      if (box.checked) box.click()
    }
    await flushPromises()
    expect(button('Criar contagem corretiva').disabled).toBe(true)
  })
})

describe('CorrectionDialog loading', () => {
  it('marks the items that arrive after the dialog opens', async () => {
    const items = ref<typeof RESULT_ITEMS>([])
    const router = testRouter()
    await router.push('/contagem')
    wrapper = mount(
      { render: () => h(BaseTooltipProvider, () => h(CorrectionDialog, { open: true, code: 'CT-0031', items: items.value, responsibles: RESPONSIBLES, selfId: RESPONSIBLES[2]!.id })) },
      { attachTo: document.body, global: { plugins: [router] } },
    )
    await flushPromises()
    items.value = RESULT_ITEMS
    await flushPromises()
    expect(document.querySelector('[data-part="chosen-count"]')!.textContent).toBe('5 de 5 itens')
  })
})
