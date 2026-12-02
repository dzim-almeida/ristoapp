import type { Meta, StoryObj } from '@storybook/vue3-vite'

import { BaseTooltipProvider } from '@/shared/components'

import type { Company, Parameters } from '../types'
import CompanyView from './CompanyView.vue'
import { provideSettingsContext, STORY_COMPANY, STORY_PARAMETERS } from './settings-story-context'

interface Args {
  company?: Company
  parameters?: Parameters
}

const meta = {
  title: 'Settings/CompanyView',
  parameters: {
    layout: 'padded',
    // Dialogs are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
  args: { company: STORY_COMPANY, parameters: STORY_PARAMETERS },
  render: (args) => ({
    components: { CompanyView, BaseTooltipProvider },
    setup() {
      provideSettingsContext(args)
    },
    template: '<BaseTooltipProvider><div style="max-width: 960px"><CompanyView /></div></BaseTooltipProvider>',
  }),
} satisfies Meta<Args>

export default meta
type Story = StoryObj<typeof meta>

export const Administrador: Story = {}

/** No address yet: every address field empty. */
export const SemEndereco: Story = { args: { company: { ...STORY_COMPANY, address: null } } }
