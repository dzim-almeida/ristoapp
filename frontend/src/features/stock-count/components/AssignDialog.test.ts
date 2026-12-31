import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { DAVI, executionInProgress, MARCOS, RESPONSIBLES } from '../test-support/fixtures'
import AssignDialog from './AssignDialog.vue'

const SELF = '99999999-9999-4999-8999-999999999999'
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
          h(AssignDialog, { open: true, execution: executionInProgress(), responsibles: RESPONSIBLES, selfId: SELF, onConfirm: (id: string) => confirmed.push(id) }),
        ),
    },
    { attachTo: document.body },
  )
  await flushPromises()
}
const confirmButton = () => [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Confirmar')!
const option = (title: string) => [...document.querySelectorAll<HTMLElement>('[role="radio"]')].find((node) => node.textContent?.includes(title))!

describe('AssignDialog', () => {
  it('assumes with the own id, or assigns to the one chosen', async () => {
    // Stock-Count 10 · case 26
    await open()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Atribuir a contagem CT-0031')
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Os responsáveis dos grupos não mudam')
    expect(confirmButton().disabled).toBe(true)

    option('Assumir a contagem').click()
    await flushPromises()
    confirmButton().click()
    expect(confirmed).toEqual([SELF])

    option('Atribuir a outra pessoa').click()
    await flushPromises()
    expect(confirmButton().disabled).toBe(true)
    const select = wrapper!.getComponent(BaseSelect)
    // The current responsible is not offered
    expect(select.props('options').map((item: { value: string | null }) => item.value)).not.toContain(MARCOS.id)
    select.vm.$emit('update:modelValue', DAVI.id)
    await flushPromises()
    confirmButton().click()
    expect(confirmed).toEqual([SELF, DAVI.id])
  })
})
