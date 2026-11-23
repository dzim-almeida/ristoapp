import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { computed, ref } from 'vue'

import BaseField from '../BaseField/BaseField.vue'
import BaseCombobox, { type ComboboxOption } from './BaseCombobox.vue'

const ITEMS: ComboboxOption[] = [
  { value: '1', label: 'Filé mignon · PROD-0012', description: 'Carnes · Saldo 45,5 kg' },
  { value: '2', label: 'Filé de peito de frango', description: 'Carnes · Saldo 12 kg' },
  { value: '3', label: 'Farinha de trigo · SEC-0007', description: 'Secos · Saldo 25 kg' },
  { value: '4', label: 'Feijão preto', description: 'Secos · Saldo 8 kg' },
]

const meta = {
  title: 'Base/BaseCombobox',
  component: BaseCombobox,
  parameters: {
    // The list is teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
  args: {
    modelValue: null,
    options: [],
    search: '',
    placeholder: 'Buscar insumo por nome ou SKU',
    hint: 'Digite ao menos 2 letras.',
    emptyText: 'Nenhum insumo ativo encontrado.',
  },
} satisfies Meta<typeof BaseCombobox>

export default meta
type Story = StoryObj<typeof meta>

/** The screen filters (here, in memory, as the API would) and hands the options over. */
function combobox(props: string, initial: ComboboxOption | null = null): Story {
  return {
    render: (args) => ({
      components: { BaseCombobox, BaseField },
      setup: () => {
        const selected = ref<ComboboxOption | null>(initial)
        const term = ref('')
        const found = computed(() =>
          term.value.trim().length < 2
            ? []
            : ITEMS.filter((item) => item.label.toLowerCase().includes(term.value.trim().toLowerCase())),
        )
        return { args, selected, term, found }
      },
      template: `
        <div class="w-96">
          <BaseField label="Insumo" required>
            <BaseCombobox v-bind="args" v-model="selected" v-model:search="term" :options="found" ${props} />
          </BaseField>
        </div>`,
    }),
  }
}

export const Empty = combobox('')
export const Selected = combobox('', ITEMS[0])
export const Loading = combobox(':loading="true"')
export const Invalid = combobox(':invalid="true"')
export const Disabled = combobox(':disabled="true"', ITEMS[0])

const GROUPED: ComboboxOption[] = [
  { value: 'r1', label: 'Carne de Sol G', description: 'REC-038 · Carnes', group: 'Pratos' },
  { value: 'r2', label: 'Pizza de Calabresa G', description: 'REC-014 · Pizzas', group: 'Pratos', disabled: true },
  { value: 'i1', label: 'Cachaça Ypióca 1 L', description: 'Insumo · Bebidas', group: 'Itens de revenda' },
]

/** Search and act (Sales 13): groups, a disabled option, nothing stays chosen; click to open. */
export const SearchOnlyGrouped: Story = {
  render: (args) => ({
    components: { BaseCombobox, BaseField },
    setup: () => {
      const term = ref('')
      const found = computed(() => GROUPED.filter((item) => item.label.toLowerCase().includes(term.value.trim().toLowerCase())))
      return { args, term, found }
    },
    template: `
      <div class="w-96">
        <BaseField label="Pesquisar">
          <BaseCombobox v-bind="args" v-model:search="term" :model-value="null" :options="found" search-only />
        </BaseField>
      </div>`,
  }),
}
