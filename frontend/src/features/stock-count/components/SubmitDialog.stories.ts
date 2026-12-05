import type { Meta, StoryObj } from '@storybook/vue3-vite'

import { BaseTooltipProvider } from '@/shared/components'

import { NOW } from '../fixtures'
import SubmitDialog from './SubmitDialog.vue'

// "Enviar a contagem" with the period of the count (Stock-Count 32; no frame, dashboard decision 78)
const meta = {
  title: 'StockCount/SubmitDialog',
  component: SubmitDialog,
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
    code: 'CT-0041',
    subtitle: 'Contagem da semana · 148 insumos',
    items: 148,
    labels: { labels: 62, pots: 5 },
    cutAt: null,
    now: NOW,
    choices: { previous: '2026-11-23', same: '2026-11-24' },
    closingDay: null,
    periodStart: '2026-11-17',
    coversAllItems: true,
  },
} satisfies Meta<typeof SubmitDialog>

export default meta
type Story = StoryObj<typeof meta>

/** The first submission of a complete count: the start, the two days, none marked. */
export const PrimeiroEnvio: Story = {}
/** A count of part of the items: no single start. */
export const ParteDosInsumos: Story = { args: { coversAllItems: false, periodStart: null } }
/** A new submission after a recount: the period written, no options. */
export const Reenvio: Story = { args: { cutAt: '2026-11-23T17:10:00Z', choices: null, closingDay: '2026-11-23' } }
