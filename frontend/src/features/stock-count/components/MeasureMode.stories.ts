import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { expect, userEvent, within } from 'storybook/test'

import { BaseTooltipProvider } from '@/shared/components'

import { stockCountKeys } from '../constants'
import { createSaveTracker } from '../composables/useSaveTracker'
import { BOX_12, executionItem, PENDING_ITEM, SEMI_ITEM } from '../test-support/fixtures'
import { STORY_VIEWPORTS } from '../test-support/test-utils'
import type { ExecutionItem } from '../types'
import MeasureMode from './MeasureMode.vue'

const ID = 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e'
const BEER = executionItem({
  status: 'pending',
  measurements: [],
  total: null,
  item: { ...executionItem().item, packages: [BOX_12, { ...BOX_12, id: '1a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c3d', name: 'Engradado', factor: '24.0000' }, { ...BOX_12, id: '2a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c3d', name: 'Palete', factor: '480.0000' }] },
})
const SEMI: ExecutionItem = { ...SEMI_ITEM, status: 'pending', labels_read: 0, measurements: [], total: null }

/** The mode covers the whole screen: each story opens on a phone. */
const meta = {
  title: 'StockCount/MeasureMode',
  component: MeasureMode,
  parameters: { layout: 'fullscreen', viewport: { options: { ...STORY_VIEWPORTS, small: { name: 'Celular 360 × 640', styles: { width: '360px', height: '640px' }, type: 'mobile' } } }, docs: { story: { inline: false, height: '844px' } } },
  globals: { viewport: { value: 'phone', isRotated: false } },
  args: {
    executionId: ID, groupId: 'measure', groupName: 'Bebidas do Salão', tracker: createSaveTracker(), closed: null, canSend: true, sending: false, sendError: null,
    nextGroupName: 'Secos e óleos', onSaved: () => {},
  },
} satisfies Meta<typeof MeasureMode>

export default meta
type Story = StoryObj<typeof meta>

/** The items are already in the cache: no story calls the API. */
const withItems = (items: ExecutionItem[]): NonNullable<Story['render']> => (args) => ({
  components: { BaseTooltipProvider, MeasureMode },
  provide: () => {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    client.setQueryDefaults(stockCountKeys.groupItems(ID, 'measure'), { queryFn: () => items })
    client.setQueryData(stockCountKeys.groupItems(ID, 'measure'), items)
    return { [VUE_QUERY_CLIENT]: client }
  },
  setup: () => ({ args }),
  template: '<BaseTooltipProvider><MeasureMode v-bind="args" /></BaseTooltipProvider>',
})

export const Item: Story = {
  render: withItems([BEER, PENDING_ITEM, SEMI]),
  play: async () => {
    const screen = within(document.body)
    await userEvent.click(await screen.findByRole('button', { name: '3' }))
    await expect(screen.getByRole('button', { name: 'Próximo item' })).toBeEnabled()
  },
}
export const SmallPhone: Story = { ...Item, globals: { viewport: { value: 'small', isRotated: false } } }
export const Landscape: Story = { ...Item, globals: { viewport: { value: 'phone', isRotated: true } } }
export const SemiPrepared: Story = { render: withItems([SEMI, BEER]) }
export const Finished: Story = { render: withItems([executionItem()]) }
export const Sent: Story = {
  args: { closed: { title: 'Grupo enviado', text: 'Enviado por Ana Souza às 14:32. O grupo está só para leitura.' } },
  render: withItems([executionItem()]),
}
