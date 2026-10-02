import { Lock } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseButton from '../BaseButton/BaseButton.vue'
import BaseTooltipProvider from '../BaseTooltip/BaseTooltipProvider.vue'
import BaseDialog from './BaseDialog.vue'

const PHONE = { name: 'Celular 375 × 812', styles: { width: '375px', height: '812px' }, type: 'mobile' }

const meta = {
  title: 'Base/BaseDialog',
  component: BaseDialog,
  parameters: {
    layout: 'fullscreen',
    viewport: { options: { phone: PHONE } },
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
  args: { title: 'Senha Provisória Gerada' },
} satisfies Meta<typeof BaseDialog>

export default meta
type Story = StoryObj<typeof meta>

const BODY = `
  <p class="text-xs leading-5 text-text-body">Texto de exemplo do corpo do diálogo, com uma frase curta.</p>
  <BaseButton variant="secondary" size="sm">Ação do corpo</BaseButton>`

const LONG_BODY = Array.from({ length: 14 }, (_, i) => `<p class="text-sm text-text-body">Parágrafo de exemplo ${i + 1}, para a rolagem do corpo.</p>`).join('')

/** Starts open; "Abrir" reopens it after closing. */
function dialog(props: string, body = BODY): Story {
  return {
    render: (args) => ({
      components: { BaseButton, BaseDialog },
      setup: () => ({ args, open: ref(true), Lock }),
      template: `
        <div class="p-6">
          <BaseButton variant="secondary" @click="open = true">Abrir</BaseButton>
          <BaseDialog v-model:open="open" v-bind="args" ${props}>
            ${body}
            <template #footer>
              <BaseButton size="sm" @click="open = false">Concluir e Fechar</BaseButton>
            </template>
          </BaseDialog>
        </div>`,
    }),
  }
}

export const Default = dialog('')
export const WithIcon = dialog(':icon="Lock" description="Credencial mostrada uma única vez."')
export const NotDismissible = dialog(':icon="Lock" :dismissible="false"')
export const LongContent = dialog('', LONG_BODY)
export const Phone: Story = { ...dialog(':icon="Lock"'), globals: { viewport: { value: 'phone', isRotated: false } } }
