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
const onAction = vi.fn()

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
  onAction.mockClear()
})

function mountSelect(template: string, model = ref<string | null>(null), options = OPTIONS) {
  mounted = mount(
    { components: { BaseSelect, BaseField }, setup: () => ({ model, options, onAction }), template },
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

  describe('action at the end of the list', () => {
    const WITH_ACTION = `<BaseSelect v-model="model" :options="options" label="Cargo"
      :action="{ label: 'Novo cargo' }" @action="onAction" />`

    it('comes after every option, apart and in the brand color', async () => {
      mountSelect(WITH_ACTION)
      await open()

      const shown = optionsShown()
      const action = shown.at(-1)!
      expect(shown).toHaveLength(OPTIONS.length + 1)
      expect(action.textContent).toContain('Novo cargo')
      expect(action.className).toContain('text-brand')
      expect(action.getAttribute('aria-selected')).toBe('false')
      expect(document.querySelector('[data-part="action-separator"]')).not.toBeNull()
    })

    it('emits the action without changing the value, closes and gives the focus back', async () => {
      const model = mountSelect(WITH_ACTION, ref<string | null>('cook'))
      await open()

      const action = optionsShown().at(-1)!
      action.focus()
      await press(action, 'Enter')

      await vi.waitFor(() => expect(optionsShown()).toHaveLength(0))
      await vi.waitFor(() => expect(onAction).toHaveBeenCalledTimes(1))
      expect(model.value).toBe('cook')
      expect(document.activeElement).toBe(trigger())
    })

    it('does not exist without the prop', async () => {
      mountSelect(SIMPLE)
      await open()

      expect(optionsShown()).toHaveLength(OPTIONS.length)
      expect(document.querySelector('[data-part="action-separator"]')).toBeNull()
    })
  })

  it('stands out in red while it is a filter in use', async () => {
    // UI-04 revision 6: border and value text in the same red, white background. text-text
    // must go: in the generated CSS it wins over the red
    mountSelect('<BaseSelect v-model="model" :options="options" label="Cargo" highlighted />', ref<string | null>('cook'))
    await flushPromises()

    const classes = trigger().className.split(/\s+/)
    expect(classes).toEqual(expect.arrayContaining(['border-primary', 'text-primary']))
    expect(classes).not.toContain('text-text')
    expect(trigger().getAttribute('data-highlighted')).toBe('true')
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

  it('keeps the chosen label up to date when the options change', async () => {
    // "A ligar (169)" of the sales products stayed after linking them
    const options = ref<SelectOption[]>([{ value: 'pending', label: 'A ligar (169)' }])
    mounted = mount(
      { components: { BaseSelect }, setup: () => ({ options }), template: '<BaseSelect model-value="pending" :options="options" label="Situação" />' },
      { attachTo: document.body },
    )
    await flushPromises()
    expect(trigger().textContent).toContain('A ligar (169)')

    options.value = [{ value: 'pending', label: 'A ligar (64)' }]
    await flushPromises()
    expect(trigger().textContent?.trim()).toBe('A ligar (64)')
  })
})
