import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import BaseSegmentedControl from './BaseSegmentedControl.vue'

const OPTIONS = [
  { value: 'total', label: 'Valor total' },
  { value: 'unit', label: 'Preço por kg' },
]

const meta = {
  title: 'Base/BaseSegmentedControl',
  component: BaseSegmentedControl,
  args: { options: OPTIONS, modelValue: 'total', legend: 'Forma do custo inicial' },
} satisfies Meta<typeof BaseSegmentedControl>

export default meta
type Story = StoryObj<typeof meta>

function story(args: Story['args'], width?: string): Story {
  return {
    args,
    render: (storyArgs) => ({
      components: { BaseSegmentedControl },
      setup: () => ({ storyArgs, value: ref(storyArgs.modelValue ?? 'total'), width }),
      template: `
        <div :style="width ? { width } : undefined">
          <BaseSegmentedControl v-bind="storyArgs" v-model="value" />
        </div>`,
    }),
  }
}

export const Default = story({ options: OPTIONS, modelValue: 'total', legend: 'Forma do custo inicial' })
export const SecondChecked = story({ options: OPTIONS, modelValue: 'unit', legend: 'Forma do custo inicial' })
export const Block = story({ options: OPTIONS, modelValue: 'total', legend: 'Forma do custo inicial', block: true }, '360px')
