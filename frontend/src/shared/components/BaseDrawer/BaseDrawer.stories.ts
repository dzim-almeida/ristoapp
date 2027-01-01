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

/** UI-06: a form panel with a description, a scrolling body and fixed buttons. */
export const Panel: Story = {
  args: { title: 'Nova Movimentação' },
  render: (args) => ({
    components: { BaseButton, BaseDrawer },
    setup: () => ({ args, open: ref(true) }),
    template: `
      <div class="p-6">
        <BaseButton variant="secondary" @click="open = true">Abrir</BaseButton>
        <BaseDrawer
          v-model:open="open"
          v-bind="args"
          variant="panel"
          side="right"
          width="lg"
          description="Lance entradas, saídas, perdas ou ajustes operacionais de estoque com rastreabilidade total."
        >
          <div class="flex flex-col gap-4 text-sm text-text-body">
            <p v-for="n in 12" :key="n">Bloco {{ n }} do formulário.</p>
          </div>
          <template #footer>
            <div class="flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
              <BaseButton variant="secondary" @click="open = false">Cancelar</BaseButton>
              <BaseButton>Confirmar entrada</BaseButton>
            </div>
          </template>
        </BaseDrawer>
      </div>`,
  }),
}

/** UI 22: the list of the period on a phone, from the bottom, with the footer always in sight. */
export const Bottom: Story = {
  args: { title: 'Período' },
  globals: { viewport: { value: 'mobile1' } },
  render: (args) => ({
    components: { BaseButton, BaseDrawer },
    setup: () => ({ args, open: ref(true) }),
    template: `
      <div class="p-6">
        <BaseButton variant="secondary" @click="open = true">Abrir</BaseButton>
        <BaseDrawer v-model:open="open" v-bind="args" variant="panel" side="bottom">
          <div class="flex flex-col gap-4 text-sm text-text-body">
            <p v-for="n in 24" :key="n">Opção {{ n }}</p>
          </div>
          <template #footer><p class="text-sm font-semibold">Novembro · 2 ciclos completos</p></template>
        </BaseDrawer>
      </div>`,
  }),
}
