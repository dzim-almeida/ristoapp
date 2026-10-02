import type { Meta, StoryObj } from '@storybook/vue3-vite'
import BaseTooltip from './BaseTooltip.vue'
import BaseTooltipProvider from './BaseTooltipProvider.vue'

const meta = {
  title: 'Base/BaseTooltip',
  component: BaseTooltip,
  parameters: {
    layout: 'centered',
    // The tooltip is teleported to <body>: analyze the whole document (UI-02 §12)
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
  decorators: [
    () => ({ components: { BaseTooltipProvider }, template: '<BaseTooltipProvider><story /></BaseTooltipProvider>' }),
  ],
  args: { text: 'Recolher menu' },
} satisfies Meta<typeof BaseTooltip>

export default meta
type Story = StoryObj<typeof meta>

/** Hover or focus a button (Tab) to see the tooltip on its side. */
export const Sides: Story = {
  render: () => ({
    components: { BaseTooltip },
    template: `
      <div class="grid grid-cols-2 gap-16 p-16">
        <BaseTooltip v-for="side in ['top', 'right', 'bottom', 'left']" :key="side" :side="side" :text="'Dica: ' + side">
          <button type="button" class="rounded-md border border-border bg-surface px-3 py-2 text-sm">{{ side }}</button>
        </BaseTooltip>
      </div>`,
  }),
}
/** As used in the collapsed sidebar. */
export const Right: Story = {
  render: (args) => ({
    components: { BaseTooltip },
    setup: () => ({ args }),
    template: '<BaseTooltip v-bind="args" side="right"><button type="button" class="rounded-md border border-border px-3 py-2 text-sm">Estoque</button></BaseTooltip>',
  }),
}
