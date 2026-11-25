import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseChipGroup from './BaseChipGroup.vue'

const DAYS = [
  { value: 'sun', label: 'DOM' },
  { value: 'mon', label: 'SEG' },
  { value: 'tue', label: 'TER' },
  { value: 'wed', label: 'QUA' },
  { value: 'thu', label: 'QUI' },
  { value: 'fri', label: 'SEX' },
  { value: 'sat', label: 'SÁB' },
]

const meta = {
  title: 'Base/BaseChipGroup',
  component: BaseChipGroup,
  args: { options: DAYS, modelValue: ['mon'], legend: 'Dias da semana' },
} satisfies Meta<typeof BaseChipGroup>

export default meta
type Story = StoryObj<typeof meta>

function story(args: Story['args'], width?: string): Story {
  return {
    args,
    render: (storyArgs) => ({
      components: { BaseChipGroup },
      setup: () => ({ storyArgs, value: ref<string[]>(storyArgs.modelValue ?? []), width }),
      template: `
        <div :style="width ? { width } : undefined">
          <BaseChipGroup v-bind="storyArgs" v-model="value" />
        </div>`,
    }),
  }
}

export const Default = story({ options: DAYS, modelValue: ['mon'], legend: 'Dias da semana' })
export const SeveralChecked = story({ options: DAYS, modelValue: ['mon', 'wed', 'fri'], legend: 'Dias da semana' })
export const Invalid = story({ options: DAYS, modelValue: [], legend: 'Dias da semana', invalid: true })
export const Disabled = story({ options: DAYS, modelValue: ['mon'], legend: 'Dias da semana', disabled: true })
/** At 343 px (a 375 px phone with the gutters) the chips wrap into two lines, never scroll. */
export const Phone = story({ options: DAYS, modelValue: ['mon'], legend: 'Dias da semana' }, '343px')
