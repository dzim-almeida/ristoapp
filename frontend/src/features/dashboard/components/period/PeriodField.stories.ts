import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { NOVEMBER_PERIODS, OPEN_PERIODS } from '../../test-support/fixtures'
import type { PeriodChoice, Periods } from '../../types'
import PeriodField from './PeriodField.vue'

const meta = {
  title: 'Dashboard/PeriodField',
  component: PeriodField,
  parameters: { layout: 'fullscreen' },
  args: { periods: NOVEMBER_PERIODS },
  render: (args) => ({
    components: { BaseTooltipProvider, PeriodField },
    setup: () => {
      const chosen = ref<PeriodChoice | null>(null)
      return { args, chosen }
    },
    template: `
      <BaseTooltipProvider>
        <div class="flex justify-end bg-app-background p-6">
          <PeriodField v-bind="args" @select="chosen = $event" />
        </div>
      </BaseTooltipProvider>`,
  }),
} satisfies Meta<typeof PeriodField>

export default meta
type Story = StoryObj<typeof meta>

const counts: Periods['counts'] = [
  ...NOVEMBER_PERIODS.counts,
  { id: '00000000-0000-4000-8000-000000000099', code: 'CT-0000', day: '2026-07-20', complete: false, closes_cycle: false },
]

export const Month: Story = { args: { periods: { ...NOVEMBER_PERIODS, counts } } }
export const OpenCycle: Story = { args: { periods: OPEN_PERIODS } }
export const NoCount: Story = {
  args: {
    periods: {
      selected: { ...OPEN_PERIODS.selected, stage: 'no_count', start_day: null, first_count: null, last_count: null },
      last_cycle: null,
      last_3_cycles: null,
      months: [],
      last_3_months: null,
      years: [],
      open_since: null,
      counts: [],
    },
  },
}
export const Loading: Story = { args: { periods: undefined } }
