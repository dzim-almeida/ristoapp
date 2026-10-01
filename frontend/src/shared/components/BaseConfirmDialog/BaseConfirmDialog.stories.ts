import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseButton from '../BaseButton/BaseButton.vue'
import BaseConfirmDialog from './BaseConfirmDialog.vue'

const meta = {
  title: 'Base/BaseConfirmDialog',
  component: BaseConfirmDialog,
  parameters: {
    layout: 'fullscreen',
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
  args: { title: 'Desativar o acesso desta pessoa?', confirmLabel: 'Desativar' },
} satisfies Meta<typeof BaseConfirmDialog>

export default meta
type Story = StoryObj<typeof meta>

function confirm(props: string): Story {
  return {
    render: (args) => ({
      components: { BaseButton, BaseConfirmDialog },
      setup: () => ({ args, open: ref(true) }),
      template: `
        <div class="p-6">
          <BaseButton variant="secondary" @click="open = true">Abrir</BaseButton>
          <BaseConfirmDialog v-model:open="open" v-bind="args" ${props} @confirm="open = false">
            Ela não consegue mais entrar e sai do sistema em até 15 minutos.
          </BaseConfirmDialog>
        </div>`,
    }),
  }
}

export const Danger = confirm('')
export const Neutral = confirm('tone="neutral" title="Alterar o cargo desta pessoa?" confirm-label="Alterar cargo"')
export const Loading = confirm(':loading="true"')
