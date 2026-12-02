import type { Meta, StoryObj } from '@storybook/vue3-vite'

import { BaseTooltipProvider } from '@/shared/components'

import { provideSettingsContext, type StoryDevice } from './settings-story-context'
import StationView from './StationView.vue'

interface Args {
  device?: StoryDevice | null
}

const meta = {
  title: 'Settings/StationView',
  parameters: { layout: 'padded', a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
  args: { device: null },
  render: (args) => ({
    components: { StationView, BaseTooltipProvider },
    setup() {
      try {
        localStorage.setItem('ristoapp.settings.lastPrintTest', new Date().toISOString())
      } catch {
        // No storage: the story shows "Nenhum teste neste aparelho"
      }
      provideSettingsContext({ device: args.device })
    },
    template: '<BaseTooltipProvider><div style="max-width: 960px"><StationView /></div></BaseTooltipProvider>',
  }),
} satisfies Meta<Args>

export default meta
type Story = StoryObj<typeof meta>

/** This browser is not a kitchen device: the way to pair it. */
export const NaoPareado: Story = {}

export const Pareado: Story = {
  args: { device: { id: '1b4e28ba-2fa1-41d2-883f-0016d3cca427', name: 'Tablet da cozinha', status: 'active' } },
}
