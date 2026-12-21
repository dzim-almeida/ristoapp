import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { executionInProgress } from '../test-support/fixtures'
import CancelExecutionDialog from './CancelExecutionDialog.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  document.body.innerHTML = ''
})

const textarea = () => document.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
const confirmButton = () => [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Cancelar contagem')!
async function type(text: string) {
  textarea().value = text
  textarea().dispatchEvent(new Event('input'))
  await flushPromises()
}

describe('CancelExecutionDialog', () => {
  it('needs a reason of 10 to 500 characters', async () => {
    // Stock-Count 10 · case 27
    wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(CancelExecutionDialog, { open: true, execution: executionInProgress() })) }, { attachTo: document.body })
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Cancelar a contagem CT-0031?')
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Câmara fria — sexta · Em andamento')

    await type('Engano')
    expect(confirmButton().disabled).toBe(true)
    await type('Aberta por engano')
    expect(confirmButton().disabled).toBe(false)
    await type('a'.repeat(501))
    textarea().dispatchEvent(new Event('blur'))
    await flushPromises()
    expect(confirmButton().disabled).toBe(true)
    expect(document.body.textContent).toContain('O motivo pode ter até 500 caracteres.')
  })
})
