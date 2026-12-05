import { Info, ShieldCheck } from '@lucide/vue'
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
export const Warning = withText('2 insumos têm saldo sem lote.', { tone: 'warning' })
/** One line sits at the middle of the icon tile (UI 10). */
export const NeutralOneLine = withText('Separe os insumos antes de concluir.', { tone: 'neutral', icon: Info })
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

/** A notice to read, not a problem (the count series: "Rateado", the all-items total). */
export const InfoTone = withText('Hoje são 312 insumos: os ativos e os inativos que ainda têm saldo.', { tone: 'info' })
