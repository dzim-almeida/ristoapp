import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseTooltipProvider from '../BaseTooltip/BaseTooltipProvider.vue'
import BasePagination from './BasePagination.vue'

const PHONE = { name: 'Celular 375 × 812', styles: { width: '375px', height: '812px' }, type: 'mobile' }

const meta = {
  title: 'Base/BasePagination',
  component: BasePagination,
  parameters: { viewport: { options: { phone: PHONE } } },
  decorators: [
    () => ({ components: { BaseTooltipProvider }, template: '<BaseTooltipProvider><story /></BaseTooltipProvider>' }),
  ],
  args: { pageSize: 20, total: 60 },
} satisfies Meta<typeof BasePagination>

export default meta
type Story = StoryObj<typeof meta>

function pagination(initial: number, total: number): Story {
  return {
    args: { total },
    render: (args) => ({
      components: { BasePagination },
      setup: () => ({ args, page: ref(initial) }),
      template: `
        <div class="w-[720px] max-w-full">
          <BasePagination v-model:page="page" v-bind="args" />
          <p v-if="args.total <= args.pageSize" class="text-sm text-text-muted">Uma página só: a paginação não aparece.</p>
        </div>`,
    }),
  }
}

export const SinglePage = pagination(1, 15)
export const ThreePages = pagination(1, 60)
export const TwelvePagesMiddle = pagination(6, 240)
export const Phone: Story = { ...pagination(6, 240), globals: { viewport: { value: 'phone', isRotated: false } } }
