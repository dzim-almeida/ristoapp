import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import ReopenCardDialog from './ReopenCardDialog.vue'

let wrapper: VueWrapper | undefined
afterEach(() => {
  wrapper?.unmount()
  document.body.innerHTML = ''
})

const button = (label: string) => [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === label)!

describe('ReopenCardDialog', () => {
  it('says the measurements stay and the group is sent again, and confirms (Stock-Count 71 · case 17)', async () => {
    let confirmed = 0
    wrapper = mount(
      { render: () => h(BaseTooltipProvider, () => h(ReopenCardDialog, { open: true, name: 'Bebidas do Salão', onConfirm: () => (confirmed += 1) })) },
      { attachTo: document.body },
    )
    await flushPromises()

    const text = document.querySelector('[role="dialog"]')!.textContent
    expect(text).toContain('Reabrir o grupo Bebidas do Salão?')
    expect(text).toContain('As medições continuam salvas. Depois de corrigir, envie o grupo de novo.')
    button('Reabrir grupo').click()
    expect(confirmed).toBe(1)
  })
})
