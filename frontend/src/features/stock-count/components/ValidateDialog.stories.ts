import type { Meta, StoryObj } from '@storybook/vue3-vite'

import { BaseTooltipProvider } from '@/shared/components'

import { executionInProgress, PENDINGS, RESULT_SUMMARY } from '../fixtures'
import ValidateDialog from './ValidateDialog.vue'

// "Validar e baixar o estoque?" with the declared day marked (Stock-Count 32 §6.1; no frame, decision 78)
const meta = {
  title: 'StockCount/ValidateDialog',
  component: ValidateDialog,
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
  decorators: [() => ({ components: { BaseTooltipProvider }, template: '<BaseTooltipProvider><story /></BaseTooltipProvider>' })],
  args: {
    open: true,
    execution: executionInProgress({ status: 'awaiting_validation', closing_day: '2026-11-23', covers_all_items: true, period_start: '2026-11-17' }),
    summary: RESULT_SUMMARY,
    cutAt: PENDINGS.cut_at,
  },
} satisfies Meta<typeof ValidateDialog>

export default meta
type Story = StoryObj<typeof meta>

/** The day declared by who submitted comes marked; the admin may change it. */
export const DiaDeclarado: Story = {}
