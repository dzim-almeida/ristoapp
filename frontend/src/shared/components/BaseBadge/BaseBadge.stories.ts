import { Star } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseBadge from './BaseBadge.vue'

const meta = {
  title: 'Base/BaseBadge',
  component: BaseBadge,
  argTypes: {
    tone: { control: 'inline-radio', options: ['neutral', 'brand', 'success', 'danger', 'inverse', 'violet', 'amber', 'info'] },
    shape: { control: 'inline-radio', options: ['rounded', 'pill'] },
    size: { control: 'inline-radio', options: ['sm', 'md'] },
  },
} satisfies Meta<typeof BaseBadge>

export default meta
type Story = StoryObj<typeof meta>

/** Story with a fixed badge text (the default slot). */
function withText(text: string, args: Story['args'] = {}, dark = false): Story {
  return {
    args,
    render: (storyArgs) => ({
      components: { BaseBadge },
      setup: () => ({ storyArgs, text }),
      template: '<BaseBadge v-bind="storyArgs">{{ text }}</BaseBadge>',
    }),
    decorators: dark
      ? [() => ({ template: '<div class="rounded-xl bg-slate-950 p-6"><story /></div>' })]
      : [],
  }
}

export const Neutral = withText('Acesso Seguro')
export const Pill = withText('Fiscal', { shape: 'pill' })
export const Uppercase = withText('Isolado', { uppercase: true })
export const Brand = withText('Novo', { tone: 'brand' })
export const Success = withText('Ativo', { tone: 'success' })
export const Danger = withText('Vencido', { tone: 'danger' })
export const InverseOnDark = withText(
  'Alto padrão de mercado',
  { tone: 'inverse', uppercase: true, icon: Star, size: 'md' },
  true,
)

// UI-04: role and status tones of the team screens, with and without the dot
export const Violet = withText('Tipo B', { tone: 'violet', size: 'md' })
export const Amber = withText('Tipo C', { tone: 'amber', size: 'md' })
export const Info = withText('Aguardando primeiro acesso', { tone: 'info', shape: 'pill', uppercase: true, dot: true })
export const SuccessDot = withText('Ativo', { tone: 'success', shape: 'pill', uppercase: true, dot: true })
export const NeutralDot = withText('Inativo', { shape: 'pill', uppercase: true, dot: true })
