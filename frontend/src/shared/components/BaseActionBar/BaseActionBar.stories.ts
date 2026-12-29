import { CircleCheck, Trash2 } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseButton from '../BaseButton/BaseButton.vue'
import BaseActionBar from './BaseActionBar.vue'

const meta = {
  title: 'Base/BaseActionBar',
  component: BaseActionBar,
  decorators: [() => ({ template: '<div style="width: 720px; min-height: 240px"><story /></div>' })],
} satisfies Meta<typeof BaseActionBar>

export default meta
type Story = StoryObj<typeof meta>

export const Default: Story = {
  render: (args) => ({
    components: { BaseActionBar, BaseButton },
    setup: () => ({ args, Trash2, CircleCheck }),
    template: `
      <BaseActionBar v-bind="args">
        <template #start><BaseButton variant="ghost" size="sm" :leading-icon="Trash2">Descartar</BaseButton></template>
        <template #status>Alterações não salvas</template>
        <template #end>
          <BaseButton variant="secondary" size="sm">Salvar rascunho</BaseButton>
          <BaseButton size="sm" :leading-icon="CircleCheck">Fazer compra</BaseButton>
        </template>
      </BaseActionBar>`,
  }),
}

/** Without a start action the end actions stay at the right. */
export const OnlyEnd: Story = {
  render: (args) => ({
    components: { BaseActionBar, BaseButton },
    setup: () => ({ args }),
    template: `
      <BaseActionBar v-bind="args">
        <template #end>
          <BaseButton variant="secondary" size="sm">Cancelar</BaseButton>
          <BaseButton size="sm">Salvar</BaseButton>
        </template>
      </BaseActionBar>`,
  }),
}

export const InTheFlow: Story = { ...OnlyEnd, args: { sticky: false } }
