import { Filter } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { expect, userEvent, within } from 'storybook/test'
import { ref } from 'vue'

import BaseField from '../BaseField/BaseField.vue'
import BaseSelect, { type SelectOption } from './BaseSelect.vue'

const OPTIONS: SelectOption[] = [
  { value: null, label: 'Todas as opções' },
  { value: 'a', label: 'Opção A' },
  { value: 'b', label: 'Opção B' },
  { value: 'c', label: 'Opção C' },
]

const meta = {
  title: 'Base/BaseSelect',
  component: BaseSelect,
  parameters: {
    // The list is teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
  args: { options: OPTIONS, label: 'Filtrar por opção' },
} satisfies Meta<typeof BaseSelect>

export default meta
type Story = StoryObj<typeof meta>

function select(props: string, initial: string | null = null, field = false): Story {
  return {
    render: (args) => ({
      components: { BaseSelect, BaseField },
      setup: () => ({ args, model: ref<string | null>(initial), Filter }),
      template: field
        ? `<div class="w-72"><BaseField label="Opção" error="Escolha uma opção."><BaseSelect v-model="model" v-bind="args" ${props} /></BaseField></div>`
        : `<div class="w-72"><BaseSelect v-model="model" v-bind="args" ${props} /></div>`,
    }),
  }
}

export const Closed = select('', 'a')
export const NullValue = select('')
export const WithIcon = select(':leading-icon="Filter"')
export const Invalid = select('placeholder="Selecione" :options="args.options.slice(1)"', null, true)
export const Disabled = select(':disabled="true"', 'b')
export const DisabledOption = select(
  `:options="[...args.options.slice(0, 2), { value: 'b', label: 'Opção B', disabled: true }]"`,
)

export const Open: Story = {
  ...select('', 'a'),
  parameters: {
    a11y: {
      context: 'body',
      config: {
        rules: [
          { id: 'region', enabled: false },
          // While the list is open, reka-ui hides the rest of the page (aria-hidden) and
          // keeps the focus in the list: the trigger cannot be reached until it closes
          { id: 'aria-hidden-focus', enabled: false },
        ],
      },
    },
  },
  play: async ({ canvasElement }) => {
    const trigger = within(canvasElement).getByRole('combobox')
    trigger.focus()
    await userEvent.keyboard('{Enter}')
    await expect(await within(document.body).findByRole('listbox')).toBeVisible()
  },
}
