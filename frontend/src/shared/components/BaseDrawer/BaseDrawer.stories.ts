import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseButton from '../BaseButton/BaseButton.vue'
import BaseTooltipProvider from '../BaseTooltip/BaseTooltipProvider.vue'
import BaseDrawer from './BaseDrawer.vue'

const meta = {
  title: 'Base/BaseDrawer',
  component: BaseDrawer,
  parameters: {
    layout: 'fullscreen',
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
  decorators: [
    () => ({ components: { BaseTooltipProvider }, template: '<BaseTooltipProvider><story /></BaseTooltipProvider>' }),
  ],
  args: { title: 'Menu' },
} satisfies Meta<typeof BaseDrawer>

export default meta
type Story = StoryObj<typeof meta>

/** Starts open; "Abrir" reopens it after closing (Esc, overlay or the close button). */
function drawer(props: string): Story {
  return {
    render: (args) => ({
      components: { BaseButton, BaseDrawer },
      setup: () => ({ args, open: ref(true) }),
      template: `
        <div class="p-6">
          <BaseButton variant="secondary" @click="open = true">Abrir</BaseButton>
          <BaseDrawer v-model:open="open" v-bind="args" ${props}>
            <nav aria-label="Exemplo" class="flex flex-col gap-1 p-6 pt-16 text-sm">
              <a href="#painel" class="rounded-md border border-transparent px-3 py-2 hover:border-highlight-border hover:bg-highlight hover:text-brand focus-visible:border-highlight-border focus-visible:bg-highlight focus-visible:text-brand focus-visible:outline-none">Painel</a>
              <a href="#estoque" class="rounded-md border border-transparent px-3 py-2 hover:border-highlight-border hover:bg-highlight hover:text-brand focus-visible:border-highlight-border focus-visible:bg-highlight focus-visible:text-brand focus-visible:outline-none">Estoque</a>
              <a href="#compras" class="rounded-md border border-transparent px-3 py-2 hover:border-highlight-border hover:bg-highlight hover:text-brand focus-visible:border-highlight-border focus-visible:bg-highlight focus-visible:text-brand focus-visible:outline-none">Compras</a>
            </nav>
          </BaseDrawer>
        </div>`,
    }),
  }
}

export const Left = drawer('')
export const Right = drawer('side="right"')
export const Wide = drawer('width="md"')
export const VisibleTitle = drawer('title="Filtros" side="right"')
