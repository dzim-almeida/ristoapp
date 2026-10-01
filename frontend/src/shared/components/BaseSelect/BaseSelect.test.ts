import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import { nextTick, ref } from 'vue'

import BaseField from '../BaseField/BaseField.vue'
import BaseSelect, { type SelectOption } from './BaseSelect.vue'

const OPTIONS: SelectOption[] = [
  { value: null, label: 'Todos os Cargos' },
  { value: 'admin', label: 'Administrador' },
  { value: 'stockist', label: 'Estoquista' },
  { value: 'cook', label: 'Cozinheiro' },
]

let mounted: VueWrapper | undefined

beforeAll(() => {
  // jsdom lacks the APIs the select content calls while positioning and scrolling
  Element.prototype.scrollIntoView ??= vi.fn()
  Element.prototype.hasPointerCapture ??= vi.fn(() => false)
  Element.prototype.releasePointerCapture ??= vi.fn()
})

afterEach(() => {
  mounted?.unmount()
  mounted = undefined
  document.body.innerHTML = ''
})

function mountSelect(template: string, model = ref<string | null>(null), options = OPTIONS) {
  mounted = mount(
    { components: { BaseSelect, BaseField }, setup: () => ({ model, options }), template },
    { attachTo: document.body },
  )
  return model
}

const trigger = () => document.querySelector<HTMLElement>('[role="combobox"]')!
const optionsShown = () => [...document.querySelectorAll<HTMLElement>('[role="option"]')]

async function press(element: Element, key: string): Promise<void> {
  element.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }))
  await flushPromises()
  await nextTick()
}

async function open(): Promise<void> {
  trigger().focus()
  await press(trigger(), 'Enter')
  await vi.waitFor(() => expect(optionsShown().length).toBeGreaterThan(0))
}

const SIMPLE = '<BaseSelect v-model="model" :options="options" label="Filtrar por cargo" />'

describe('BaseSelect', () => {
  it('picks an option with the keyboard, closes and gives the focus back', async () => {
    // case 09
    const model = mountSelect(SIMPLE)
    await open()

    const estoquista = optionsShown().find((o) => o.textContent?.includes('Estoquista'))!
    estoquista.focus()
    await press(estoquista, 'Enter')

    expect(model.value).toBe('stockist')
    await vi.waitFor(() => expect(optionsShown()).toHaveLength(0))
    await vi.waitFor(() => expect(document.activeElement).toBe(trigger()))
  })

  it('takes null as an option value and shows its label', async () => {
    // case 10
    const model = mountSelect(SIMPLE, ref<string | null>('cook'))
    await open()

    const all = optionsShown().find((o) => o.textContent?.includes('Todos os Cargos'))!
    all.focus()
    await press(all, 'Enter')

    expect(model.value).toBeNull()
    await vi.waitFor(() => expect(trigger().textContent).toContain('Todos os Cargos'))
  })

  it('keeps a disabled option focusable but not selectable', async () => {
    // case 11
    const options = [...OPTIONS.slice(0, 2), { value: 'stockist', label: 'Estoquista', disabled: true }]
    const model = mountSelect(SIMPLE, ref<string | null>(null), options)
    await open()

    const disabled = optionsShown().find((o) => o.textContent?.includes('Estoquista'))!
    expect(disabled.getAttribute('aria-disabled')).toBe('true')
    expect(disabled.hasAttribute('data-disabled')).toBe(false)
    disabled.focus()
    await press(disabled, 'Enter')

    expect(model.value).toBeNull()
  })

  it('takes aria-invalid and aria-describedby from the BaseField', async () => {
    // case 12
    mountSelect(`
      <BaseField label="Cargo" error="Escolha o cargo.">
        <BaseSelect v-model="model" :options="options" placeholder="Selecione" />
      </BaseField>`)
    await flushPromises()

    expect(trigger().getAttribute('aria-invalid')).toBe('true')
    const describedBy = trigger().getAttribute('aria-describedby')!
    expect(document.getElementById(describedBy)?.textContent).toContain('Escolha o cargo.')
    expect(trigger().id).toBe(document.querySelector('label')!.getAttribute('for'))
  })

  it('uses the label as the accessible name', async () => {
    // case 13
    mountSelect(SIMPLE)
    await flushPromises()

    expect(trigger().getAttribute('aria-label')).toBe('Filtrar por cargo')
  })

  it('shows the placeholder without a value and without a null option', async () => {
    mountSelect(
      '<BaseSelect v-model="model" :options="options" placeholder="Selecione" label="Cargo" />',
      ref(null),
      OPTIONS.slice(1),
    )
    await flushPromises()

    expect(trigger().textContent).toContain('Selecione')
  })
})
