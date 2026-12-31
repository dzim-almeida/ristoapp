import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseCheckbox, BaseTooltipProvider } from '@/shared/components'

import { RESPONSIBLES } from '../test-support/fixtures'
import LateCountDialog from './LateCountDialog.vue'

const SELF = RESPONSIBLES[2]!.id
const CODE = 'CT-0036'

let mounted: VueWrapper | undefined

// The modality cards read the tooltip provider of the screen, as in the result
async function mountDialog(props: { missing?: number; error?: string | null } = {}) {
  const dialogProps = { open: true, code: CODE, missing: 2, responsibles: RESPONSIBLES, selfId: SELF, ...props }
  mounted = mount({ render: () => h(BaseTooltipProvider, () => h(LateCountDialog, dialogProps)) }, { attachTo: document.body })
  await flushPromises()
  return mounted.findComponent(LateCountDialog)
}

// The dialog teleports to the body: each test starts with none left from the one before
afterEach(() => {
  mounted?.unmount()
  mounted = undefined
  document.body.innerHTML = ''
})
const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
async function typeName(text: string): Promise<void> {
  const input = document.querySelector<HTMLInputElement>('[role="dialog"] input[placeholder^="Ex.: Câmara"]')!
  input.value = text
  input.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}
const dialogButton = (text: string) => [...dialog().querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.trim() === text)!

describe('LateCountDialog', () => {
  it('shows the items left unmeasured and no list to pick from (Stock-Count 32 §10.4)', async () => {
    await mountDialog()
    expect(dialog().textContent).toContain(`Conta os insumos que ficaram sem medição em ${CODE}.`)
    expect(dialog().textContent).toContain('Faltam 2 insumos sem medição.')
    // only "Iniciar agora": no checkbox per item
    expect(dialog().querySelectorAll('input[type="checkbox"]')).toHaveLength(1)
  })

  it('needs a name, then creates with the admin as responsible, blind and not started by default (case 08)', async () => {
    // Stock-Count 55 · case 32
    const wrapper = await mountDialog()
    expect(dialogButton('Criar contagem tardia').disabled).toBe(true)
    await typeName(' Tardia — sexta ')
    expect(dialogButton('Criar contagem tardia').disabled).toBe(false)
    dialogButton('Criar contagem tardia').click()
    expect(wrapper.emitted('confirm')![0]![0]).toEqual({ name: 'Tardia — sexta', responsibleId: SELF, modality: 'blind', start: false })
  })

  it('starts the late count at once when "Iniciar agora" is marked', async () => {
    const wrapper = await mountDialog()
    await typeName('Tardia')
    wrapper.findComponent(BaseCheckbox).vm.$emit('update:modelValue', true)
    dialogButton('Criar contagem tardia').click()
    expect(wrapper.emitted('confirm')![0]![0]).toMatchObject({ start: true })
  })

  it('shows the refusal of the server in the dialog (§11)', async () => {
    await mountDialog({ error: 'Estes insumos já foram contados depois do fechamento. A contagem tardia não vale para eles. Sal grosso' })
    expect(dialog().textContent).toContain('Sal grosso')
  })
})
