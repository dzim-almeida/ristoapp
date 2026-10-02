import { Boxes, ChefHat, Shield } from '@lucide/vue'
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
