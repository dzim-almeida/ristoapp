import { ShieldCheck } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseBadge from '../BaseBadge/BaseBadge.vue'
import BaseAlert from './BaseAlert.vue'

// Fictional texts: the "Ambiente Multi-tenant Dedicado" copy is still under
// review (UI-01 §10.12) and must not be used as an example.
const meta = {
  title: 'Base/BaseAlert',
  component: BaseAlert,
  decorators: [() => ({ template: '<div style="width: 520px"><story /></div>' })],
} satisfies Meta<typeof BaseAlert>

export default meta
type Story = StoryObj<typeof meta>

/** Story with a fixed alert text (the default slot). */
function withText(text: string, args: Story['args']): Story {
  return {
    args,
    render: (storyArgs) => ({
      components: { BaseAlert },
      setup: () => ({ storyArgs, text }),
      template: '<BaseAlert v-bind="storyArgs">{{ text }}</BaseAlert>',
    }),
  }
}

export const Danger = withText('E-mail ou senha incorretos.', { tone: 'danger', live: true })
export const Success = withText('Cadastro concluído.', { tone: 'success', live: true })
export const NeutralWithBadge: Story = {
  args: { tone: 'neutral', title: 'Ambiente de exemplo', icon: ShieldCheck },
  render: (args) => ({
    components: { BaseAlert, BaseBadge },
    setup: () => ({ args }),
    template: `
      <BaseAlert v-bind="args">
        <template #badge><BaseBadge uppercase>Exemplo</BaseBadge></template>
        Texto informativo fictício para revisar o componente com o design.
      </BaseAlert>`,
  }),
}
