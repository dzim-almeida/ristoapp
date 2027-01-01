import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseButton from '../BaseButton/BaseButton.vue'
import BasePopover from './BasePopover.vue'

const meta = {
  title: 'Base/BasePopover',
  component: BasePopover,
  parameters: {
    // The panel is teleported to <body>: analyze the whole document (UI-02 §12)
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
  args: { label: 'Período' },
} satisfies Meta<typeof BasePopover>

export default meta
type Story = StoryObj<typeof meta>

function popover(lines: number): Story {
  return {
    render: (args) => ({
      components: { BaseButton, BasePopover },
      setup: () => ({ args, lines, open: ref(true) }),
      template: `
        <div class="flex justify-end p-6">
          <BasePopover v-bind="args" v-model:open="open">
            <template #trigger><BaseButton variant="secondary">Novembro</BaseButton></template>
            <p v-for="n in lines" :key="n" class="px-3 py-2 text-sm">Opção {{ n }}</p>
          </BasePopover>
        </div>`,
    }),
  }
}

export const Open: Story = popover(4)

/** Taller than the window: the panel stops at its edge and scrolls inside. */
export const Tall: Story = popover(60)
