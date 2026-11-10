import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseButton from '../BaseButton/BaseButton.vue'
import BaseLotCodeInput from './BaseLotCodeInput.vue'

const meta = {
  title: 'Base/BaseLotCodeInput',
  component: BaseLotCodeInput,
  decorators: [() => ({ template: '<div style="width: 440px"><story /></div>' })],
} satisfies Meta<typeof BaseLotCodeInput>

export default meta
type Story = StoryObj<typeof meta>

function story(initial: string, error?: string): Story {
  return {
    render: () => ({
      components: { BaseLotCodeInput, BaseButton },
      setup: () => ({ number: ref(initial), error }),
      template: `
        <BaseLotCodeInput v-model:number="number" :error="error">
          <template #append><BaseButton variant="secondary">Buscar</BaseButton></template>
        </BaseLotCodeInput>`,
    }),
  }
}

export const Empty = story('')
export const Filled = story('084')
export const NotFound = story('999', 'Nenhum lote com este código.')
