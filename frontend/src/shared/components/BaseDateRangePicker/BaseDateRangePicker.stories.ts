import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseField from '../BaseField/BaseField.vue'
import BaseDateRangePicker, { type DateRange } from './BaseDateRangePicker.vue'

const meta = {
  title: 'Base/BaseDateRangePicker',
  component: BaseDateRangePicker,
  parameters: {
    // The calendar is teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
  args: { modelValue: { start: null, end: null }, max: '2026-10-13' },
} satisfies Meta<typeof BaseDateRangePicker>

export default meta
type Story = StoryObj<typeof meta>

function picker(initial: DateRange, props = ''): Story {
  return {
    render: (args) => ({
      components: { BaseDateRangePicker, BaseField },
      setup: () => ({ args, range: ref<DateRange>(initial) }),
      template: `
        <div class="w-80">
          <BaseField label="Período">
            <BaseDateRangePicker v-bind="args" v-model="range" ${props} />
          </BaseField>
          <p class="mt-3 text-xs text-text-muted">Valor: {{ range.start ?? '—' }} a {{ range.end ?? '—' }}</p>
        </div>`,
    }),
  }
}

export const Empty = picker({ start: null, end: null })
export const WithPeriod = picker({ start: '2026-10-01', end: '2026-10-13' })
export const Invalid = picker({ start: null, end: null }, ':invalid="true"')
export const Disabled = picker({ start: '2026-10-01', end: '2026-10-13' }, ':disabled="true"')
