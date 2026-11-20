import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import { h, ref } from 'vue'

import BaseCombobox, { type ComboboxOption } from './BaseCombobox.vue'

const FILET: ComboboxOption = { value: '1', label: 'Filé mignon · PROD-0012', description: 'Carnes · Saldo 45,5 kg' }
const BREAST: ComboboxOption = { value: '2', label: 'Filé de peito', description: 'Carnes · Saldo 10 kg' }

let wrapper: VueWrapper | undefined

beforeAll(() => {
  // jsdom has no scrollIntoView; reka-ui calls it on the highlighted item
  Element.prototype.scrollIntoView = () => {}
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

function mountCombobox(props: Record<string, unknown> = {}) {
  const selected = ref<ComboboxOption | null>((props.modelValue as ComboboxOption | null) ?? null)
  const search = ref((props.search as string) ?? '')
  const onModel = vi.fn((value: ComboboxOption | null) => (selected.value = value))
  const onSearch = vi.fn((term: string) => (search.value = term))
  wrapper = mount(
    {
      setup: () => () =>
        h(BaseCombobox, {
          options: [],
          emptyText: 'Nenhum insumo ativo encontrado.',
          hint: 'Digite ao menos 2 letras.',
          placeholder: 'Buscar insumo por nome ou SKU',
          ...props,
          modelValue: selected.value,
          search: search.value,
          'onUpdate:modelValue': onModel,
          'onUpdate:search': onSearch,
        }),
    },
    { attachTo: document.body },
  )
  return { onModel, onSearch, input: () => wrapper!.get('input') }
}

const listText = () => document.querySelector('[role="listbox"]')?.textContent ?? ''

describe('BaseCombobox', () => {
  it('emits the typed term', async () => {
    // UI-06 case 04
    const { onSearch, input } = mountCombobox()

    await input().setValue('fil')

    expect(onSearch).toHaveBeenLastCalledWith('fil')
  })

  it('selects the active option with the arrows and Enter', async () => {
    // UI-06 case 05
    const { onModel, input } = mountCombobox({ options: [FILET, BREAST] })
    await input().setValue('fil')
    await flushPromises()

    await input().trigger('keydown', { key: 'ArrowDown' })
    await flushPromises()
    const active = document.querySelector('[role="option"][data-highlighted]')
    expect(input().attributes('aria-activedescendant')).toBe(active?.id)
    await input().trigger('keydown', { key: 'Enter' })
    await flushPromises()

    const expected = active?.textContent?.includes('Filé de peito') ? BREAST : FILET
    expect(onModel).toHaveBeenLastCalledWith(expected)
  })

  it('says it is searching while loading', async () => {
    // UI-06 case 06
    const { input } = mountCombobox({ loading: true })
    await input().setValue('fil')
    await flushPromises()

    expect(listText()).toContain('Buscando...')
  })

  it('shows the empty text when a term finds nothing, and the hint without a term', async () => {
    // UI-06 case 07
    const { input } = mountCombobox()
    await input().setValue('xyz')
    await flushPromises()
    expect(listText()).toContain('Nenhum insumo ativo encontrado.')

    await input().setValue('')
    await flushPromises()
    expect(listText()).toContain('Digite ao menos 2 letras.')
  })

  it('clears the selection with the X and keeps the focus in the field', async () => {
    // UI-06 case 08
    const { onModel, input } = mountCombobox({ modelValue: FILET, options: [FILET] })
    await flushPromises()
    expect((input().element as HTMLInputElement).value).toBe(FILET.label)

    await wrapper!.get('button[aria-label="Limpar seleção"]').trigger('click')
    await flushPromises()

    expect(onModel).toHaveBeenLastCalledWith(null)
    await vi.waitFor(() => expect(document.activeElement).toBe(input().element))
  })

  it('marks the invalid state and disables the field', async () => {
    // UI-06 case 09
    mountCombobox({ invalid: true })
    expect(wrapper!.get('input').attributes('aria-invalid')).toBe('true')
    wrapper!.unmount()

    mountCombobox({ disabled: true })
    expect(wrapper!.get('input').attributes()).toHaveProperty('disabled')
  })

  it('renders the description as a second line', async () => {
    // UI-06 case 10
    const { input } = mountCombobox({ options: [FILET] })
    await input().setValue('fil')
    await flushPromises()

    const option = document.querySelector('[role="option"]')!
    expect(option.textContent).toContain('Filé mignon · PROD-0012')
    expect(option.querySelector('[data-part="description"]')?.textContent).toBe('Carnes · Saldo 45,5 kg')
  })

  describe('groups, slots and search only (Sales 13)', () => {
    const DISH: ComboboxOption = { value: 'r1', label: 'Carne de Sol G', group: 'Pratos' }
    const ADDED: ComboboxOption = { value: 'r2', label: 'Pizza de Calabresa G', group: 'Pratos', disabled: true }
    const RESALE: ComboboxOption = { value: 'i1', label: 'Cachaça Ypióca 1 L', group: 'Itens de revenda' }

    it('renders a header per group and disables an option', async () => {
      const { input } = mountCombobox({ options: [DISH, ADDED, RESALE] })
      await input().setValue('ca')
      await flushPromises()

      const groups = [...document.querySelectorAll('[role="group"]')]
      expect(groups.map((group) => group.querySelector('[id]')?.textContent?.trim())).toEqual(['Pratos', 'Itens de revenda'])
      const options = [...document.querySelectorAll('[role="option"]')]
      expect(options.map((option) => option.getAttribute('aria-disabled'))).toEqual([null, 'true', null])
    })

    it('fills an option through the slot and shows the status slot instead of the list', async () => {
      wrapper = mount(
        {
          setup: () => () =>
            h(
              BaseCombobox,
              { options: [DISH], modelValue: null, search: 'ca' },
              { option: ({ option }: { option: ComboboxOption }) => h('span', { 'data-part': 'custom' }, `>${option.label}`) },
            ),
        },
        { attachTo: document.body },
      )
      await wrapper.get('input').trigger('click')
      await wrapper.get('input').setValue('car')
      await flushPromises()
      expect(document.querySelector('[data-part="custom"]')?.textContent).toBe('>Carne de Sol G')
      wrapper.unmount()

      wrapper = mount(
        { setup: () => () => h(BaseCombobox, { options: [DISH], modelValue: null, search: 'ca' }, { status: () => 'Falhou' }) },
        { attachTo: document.body },
      )
      await wrapper.get('input').setValue('car')
      await flushPromises()
      expect(document.querySelector('[data-part="status"]')?.textContent).toContain('Falhou')
      expect(document.querySelector('[role="option"]')).toBeNull()
    })

    it('lists the options without a term and clears only the term with the X', async () => {
      const { onModel, onSearch, input } = mountCombobox({ options: [DISH, RESALE], searchOnly: true })
      await input().trigger('click')
      await flushPromises()
      expect(document.querySelectorAll('[role="option"]')).toHaveLength(2)
      expect(wrapper!.find('button[aria-label="Limpar busca"]').exists()).toBe(false)

      await input().setValue('ca')
      await flushPromises()
      await wrapper!.get('button[aria-label="Limpar busca"]').trigger('click')

      expect(onSearch).toHaveBeenLastCalledWith('')
      expect(onModel).not.toHaveBeenCalled()
    })

    it('highlights the first new option when the list changes while open, so Enter works', async () => {
      // Found in the e2e check of Sales 13: the first list was highlighted, the term replaced it
      const options = ref<ComboboxOption[]>([DISH, RESALE])
      const onModel = vi.fn()
      wrapper = mount(
        { setup: () => () => h(BaseCombobox, { options: options.value, modelValue: null, search: '', searchOnly: true, 'onUpdate:modelValue': onModel }) },
        { attachTo: document.body },
      )
      const input = wrapper.get('input')
      await input.trigger('click')
      await flushPromises()
      options.value = [RESALE]
      await flushPromises()
      await new Promise((resolve) => setTimeout(resolve, 0))
      await flushPromises()

      await input.trigger('keydown', { key: 'Enter' })
      await flushPromises()

      expect(onModel).toHaveBeenLastCalledWith(RESALE)
    })
  })
})
