import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { movementsKeys } from '../constants'
import { ITEM_ID, OUTGOING, movement, movementItem } from '../fixtures'
import type { Movement } from '../types'
import ReversalDialog from './ReversalDialog.vue'

/** The item already cached with the given balance: the story never calls the API. */
function filledClient(stock: string): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(movementsKeys.item(ITEM_ID), movementItem({ stock }))
  return client
}

const meta = {
  title: 'Movements/ReversalDialog',
  component: ReversalDialog,
  parameters: {
    layout: 'fullscreen',
    // The dialog is teleported to <body>
    a11y: {
      context: 'body',
      config: {
        rules: [
          { id: 'region', enabled: false },
          { id: 'landmark-one-main', enabled: false },
          { id: 'page-has-heading-one', enabled: false },
        ],
      },
    },
  },
  args: { open: true, movement: OUTGOING },
} satisfies Meta<typeof ReversalDialog>

export default meta
type Story = StoryObj<typeof meta>

function dialog(value: Movement, stock: string): Story {
  return {
    decorators: [
      () => ({
        components: { BaseTooltipProvider },
        provide: { [VUE_QUERY_CLIENT]: filledClient(stock) },
        template: '<BaseTooltipProvider><story /></BaseTooltipProvider>',
      }),
    ],
    render: () => ({
      components: { ReversalDialog },
      setup: () => ({ value, open: ref(true) }),
      template: '<ReversalDialog v-model:open="open" :movement="value" />',
    }),
  }
}

/** An outgoing movement of 10 kg with 35,5 kg in stock: the balance goes back to 45,5 kg. */
export const Normal = dialog(OUTGOING, '35.500')

/** A purchase of 10 kg with only 5,5 kg left: the reversal is blocked before the password. */
export const SaldoInsuficiente = dialog(movement({ quantity: '10.000', total_value: '1000.00' }), '5.500')
