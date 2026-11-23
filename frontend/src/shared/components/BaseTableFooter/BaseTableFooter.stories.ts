import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseTooltipProvider from '../BaseTooltip/BaseTooltipProvider.vue'
import BaseTableFooter from './BaseTableFooter.vue'

const meta = {
  title: 'Base/BaseTableFooter',
  parameters: { layout: 'padded' },
  decorators: [
    () => ({ components: { BaseTooltipProvider }, template: '<BaseTooltipProvider><story /></BaseTooltipProvider>' }),
  ],
} satisfies Meta

export default meta
type Story = StoryObj

const noun = (total: number) => (total === 1 ? 'insumo' : 'insumos')

/** The footer under a table card: the range at the left, the pagination at the right. */
function footer(total: number, note = false): Story {
  return {
    render: () => ({
      components: { BaseTableFooter },
      setup: () => ({ page: ref(1), total, note, noun }),
      template: `
        <div class="max-w-5xl rounded-2xl border border-border bg-surface">
          <BaseTableFooter v-model:page="page" :page-size="10" :count="Math.min(10, total - (page - 1) * 10)" :total="total" :noun="noun">
            <template v-if="note" #note>
              <p class="text-xs font-medium text-text-body">Ordenado por validade (PVPS): o lote que vence primeiro sai primeiro.</p>
            </template>
          </BaseTableFooter>
        </div>`,
    }),
  }
}

export const Paginated = footer(124)
export const SinglePage = footer(4)
export const WithNote = footer(37, true)
