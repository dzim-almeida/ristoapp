import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { userEvent, within } from 'storybook/test'

import { BaseTooltipProvider } from '@/shared/components'

import type { Company, Parameters } from '../types'
import ParametersView from './ParametersView.vue'
import { provideSettingsContext, STORY_COMPANY, STORY_PARAMETERS } from './settings-story-context'

interface Args {
  company?: Company
  parameters?: Parameters
}

const meta = {
  title: 'Settings/ParametersView',
  parameters: {
    layout: 'padded',
    // Dialogs are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
  args: { company: STORY_COMPANY, parameters: STORY_PARAMETERS },
  render: (args) => ({
    components: { ParametersView, BaseTooltipProvider },
    setup() {
      provideSettingsContext(args)
    },
    template: '<BaseTooltipProvider><div style="max-width: 960px"><ParametersView /></div></BaseTooltipProvider>',
  }),
} satisfies Meta<Args>

export default meta
type Story = StoryObj<typeof meta>

export const Administrador: Story = {}

/** Already confirmed: no blue notice. */
export const Confirmados: Story = { args: { parameters: { ...STORY_PARAMETERS, confirmed: true } } }

/** The audit history open. */
export const Historico: Story = {
  play: async ({ canvasElement }) => {
    await userEvent.click(await within(canvasElement).findByRole('button', { name: /Histórico de auditoria/ }))
  },
}
