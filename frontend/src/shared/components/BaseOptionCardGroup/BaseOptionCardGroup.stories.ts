import { ArrowDown, ArrowUp, Boxes, ChefHat, Scale, Shield, Trash2 } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseOptionCard from './BaseOptionCard.vue'
import BaseOptionCardGroup from './BaseOptionCardGroup.vue'

const PHONE = { name: 'Celular 375 × 812', styles: { width: '375px', height: '812px' }, type: 'mobile' }

const meta = {
  title: 'Base/BaseOptionCardGroup',
  component: BaseOptionCardGroup,
  parameters: { layout: 'padded', viewport: { options: { phone: PHONE } } },
  args: { legend: 'Nível de permissão' },
} satisfies Meta<typeof BaseOptionCardGroup>

export default meta
type Story = StoryObj<typeof meta>

// Sample texts of the Figma "Cadastro de Membro" (225:619); the component knows no role
function group(initial: string | null, props = '', thirdProps = ''): Story {
  return {
    render: (args) => ({
      components: { BaseOptionCardGroup, BaseOptionCard },
      setup: () => ({ args, model: ref(initial), Shield, Boxes, ChefHat }),
      template: `
        <div class="max-w-[830px]">
          <BaseOptionCardGroup v-model="model" v-bind="args" ${props}>
            <BaseOptionCard value="a" title="Administrador" description="Acesso irrestrito a relatórios fiscais, estoque, compras e gestão de equipe." :icon="Shield" tone="brand" />
            <BaseOptionCard value="b" title="Estoquista" description="Acesso a entradas, saídas, contagem cíclica e valoração de inventário." :icon="Boxes" tone="violet" />
            <BaseOptionCard value="c" title="Cozinheiro" description="Acesso a fichas técnicas, fracionamento e baixa de insumos em tempo real." :icon="ChefHat" tone="amber" ${thirdProps} />
          </BaseOptionCardGroup>
        </div>`,
    }),
  }
}

export const FigmaOptions = group('b')
export const NoneSelected = group(null)
export const Invalid = group(null, ':invalid="true" :required="true"')
export const DisabledOption = group('a', '', ':disabled="true"')
export const Phone: Story = { ...group('b'), globals: { viewport: { value: 'phone', isRotated: false } } }

/** The movement types of the "Nova Movimentação" panel, as the Figma (317:1014, UI-07 §6.5). */
export const Compact: Story = {
  render: (args) => ({
    components: { BaseOptionCardGroup, BaseOptionCard },
    setup: () => ({ args, model: ref('purchase'), ArrowDown, ArrowUp, Trash2, Scale }),
    template: `
      <div class="max-w-[412px]">
        <BaseOptionCardGroup v-model="model" v-bind="args" :columns="2" size="compact" legend="Tipo de movimentação">
          <BaseOptionCard value="purchase" title="Entrada" description="Recebimento / Compra" :icon="ArrowDown" tone="success" />
          <BaseOptionCard value="production_use" title="Saída" description="Consumo / Requisição" :icon="ArrowUp" tone="brand" />
          <BaseOptionCard value="waste" title="Perda" description="Validade / Descarte" :icon="Trash2" tone="brand" />
          <BaseOptionCard value="stock_adjustment" title="Ajuste" description="Balanço de inventário" :icon="Scale" tone="violet" />
        </BaseOptionCardGroup>
      </div>`,
  }),
}

/** A badge beside the radio mark, as the rhythm dialog of the sales (Sales 10, Figma 663:558). */
export const WithBadge: Story = {
  render: (args) => ({
    components: { BaseOptionCardGroup, BaseOptionCard },
    setup: () => ({ args, model: ref('weekly') }),
    template: `
      <div class="max-w-[456px]">
        <BaseOptionCardGroup v-model="model" v-bind="args" :columns="1">
          <BaseOptionCard value="daily" title="Diário" description="Lanço as vendas todo dia" tone="brand">
            <template #badge><span class="rounded-full bg-surface-muted px-2 text-2xs uppercase">Avisa depois de 2 dias</span></template>
          </BaseOptionCard>
          <BaseOptionCard value="weekly" title="Semanal" description="Lanço as vendas toda semana" tone="brand">
            <template #badge><span class="rounded-full bg-amber-soft px-2 text-2xs text-amber uppercase">Avisa depois de 9 dias</span></template>
          </BaseOptionCard>
        </BaseOptionCardGroup>
      </div>`,
  }),
  args: { legend: 'Ritmo de lançamento' },
}
