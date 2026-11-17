import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseEmptyState from '../BaseEmptyState/BaseEmptyState.vue'
import OperatorStrip from './OperatorStrip.vue'
import type { OperatorOption } from './types'

const meta = {
  title: 'Base/OperatorStrip',
  component: OperatorStrip,
  decorators: [() => ({ template: '<div style="width: min(640px, calc(100vw - 32px))"><story /></div>' })],
} satisfies Meta<typeof OperatorStrip>

export default meta
type Story = StoryObj<typeof meta>

const RECENT: OperatorOption[] = [
  { id: 'marcos', name: 'Marcos Silva' },
  { id: 'ana', name: 'Ana Lima' },
  { id: 'bruno', name: 'Bruno Costa' },
]

function story(options: OperatorOption[], selected: string | null = null): Story {
  return {
    args: { options },
    render: (args) => ({
      components: { OperatorStrip, BaseEmptyState },
      setup: () => ({ args, chosen: ref(selected) }),
      template: `
        <OperatorStrip v-model="chosen" v-bind="args" selected-label="abriu a OP">
          <template #empty>
            <BaseEmptyState title="Nenhum cozinheiro com PIN" description="Cada cozinheiro define o PIN em Minha conta › Meu PIN." />
          </template>
        </OperatorStrip>`,
    }),
  }
}

export const Recent = story(RECENT, 'marcos')
export const Blocked = story([RECENT[0]!, { ...RECENT[1]!, disabled: true, hint: 'bloqueado, 4:32' }, RECENT[2]!])
export const Empty = story([])
