import type { Meta, StoryObj } from '@storybook/vue3-vite'

import { BaseTooltipProvider } from '@/shared/components'

import { postingDetail, previewItem, previewItems, RESALE_ITEM_ID } from '../fixtures'
import { toConsumptionRows } from '../utils'
import ConsumptionTable from './ConsumptionTable.vue'

const resale = new Set([RESALE_ITEM_ID])

const meta = {
  title: 'Sales/ConsumptionTable',
  component: ConsumptionTable,
  parameters: { layout: 'padded', a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
  decorators: [
    () => ({ components: { BaseTooltipProvider }, template: '<BaseTooltipProvider><div class="w-full max-w-[958px]"><story /></div></BaseTooltipProvider>' }),
  ],
  args: { rows: toConsumptionRows(previewItems(), resale) },
} satisfies Meta<typeof ConsumptionTable>

export default meta
type Story = StoryObj<typeof meta>

export const Conferencia: Story = {}
export const SemCusto: Story = {
  args: { rows: toConsumptionRows([previewItem({ unit_cost: null, total_value: '0.00' }), previewItem({ item_id: 'x', name: 'Azeite de oliva extravirgem importado' })]) },
}
export const Lancamento: Story = { args: { rows: toConsumptionRows(postingDetail().items) } }
export const Vazio: Story = { args: { rows: [] } }
export const Celular: Story = {
  parameters: { viewport: { options: { phone: { name: 'Celular', styles: { width: '390px', height: '844px' } } } } },
  globals: { viewport: { value: 'phone', isRotated: false } },
}
