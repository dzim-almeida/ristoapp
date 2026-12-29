import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { CARLA, DAVI, MARCOS, RESPONSIBLES } from '../test-support/fixtures'
import AssignCardDialog from './AssignCardDialog.vue'

const SELF = '99999999-9999-4999-8999-999999999999'
let wrapper: VueWrapper | undefined
let confirmed: string[] = []
afterEach(() => {
  wrapper?.unmount()
  document.body.innerHTML = ''
  confirmed = []
})

async function open(responsible: { id: string; name: string } | null = CARLA) {
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(AssignCardDialog, { open: true, card: { name: 'Bebidas do Salão', responsible }, responsibles: RESPONSIBLES, selfId: SELF, onConfirm: (id: string) => confirmed.push(id) }),
        ),
    },
    { attachTo: document.body },
  )
  await flushPromises()
}
const button = (label: string) => [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === label)!

describe('AssignCardDialog', () => {
  it('assumes with the own id, or assigns to the one chosen; the same person is not a change', async () => {
    // Stock-Count 56 · case 42
    await open(CARLA)
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Atribuir o cartão Bebidas do Salão')
    expect(button('Atribuir').disabled).toBe(true)

    button('Assumir eu mesmo').click()
    expect(confirmed).toEqual([SELF])

    wrapper!.getComponent(BaseSelect).vm.$emit('update:modelValue', DAVI.id)
    await flushPromises()
    expect(button('Atribuir').disabled).toBe(false)
    button('Atribuir').click()
    expect(confirmed).toEqual([SELF, DAVI.id])
  })

  it('offers the cook too, and a card without responsible starts with nobody chosen', async () => {
    // Stock-Count 56 · §8.7
    await open(null)
    expect(button('Atribuir').disabled).toBe(true)
    const values = wrapper!.getComponent(BaseSelect).props('options').map((item: { value: string | null }) => item.value)
    expect(values).toContain(MARCOS.id)
    expect(values).toHaveLength(RESPONSIBLES.length)
  })
})
