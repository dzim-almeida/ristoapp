import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseEmptyState from '../BaseEmptyState/BaseEmptyState.vue'
import type { OperatorOption } from '../OperatorStrip/types'
import OperatorGrid from './OperatorGrid.vue'

const meta = {
  title: 'Base/OperatorGrid',
  component: OperatorGrid,
  decorators: [() => ({ template: '<div style="width: min(880px, calc(100vw - 32px))"><story /></div>' })],
} satisfies Meta<typeof OperatorGrid>

export default meta
type Story = StoryObj<typeof meta>

const ALL: OperatorOption[] = [
  'Marcos Silva', 'Ana Lima', 'Bruno Costa', 'Júlia Prado', 'Rafael Souza', 'Carla Mendes', 'Juca Dias', 'Paula Reis',
].map((name, index) => ({ id: `p${index}`, name, ...(index === 2 ? { disabled: true, hint: 'bloqueado, 12:00' } : {}) }))

function story(options: OperatorOption[]): Story {
  return {
    args: { options },
    render: (args) => ({
      components: { OperatorGrid, BaseEmptyState },
      setup: () => ({ args, chosen: ref<string | null>('p0') }),
      template: `
        <OperatorGrid v-model="chosen" v-bind="args">
          <template #empty>
            <BaseEmptyState title="Nenhum cozinheiro com PIN" description="Cada cozinheiro define o PIN em Minha conta › Meu PIN." />
          </template>
        </OperatorGrid>`,
    }),
  }
}

export const Grid = story(ALL)
export const Empty = story([])
