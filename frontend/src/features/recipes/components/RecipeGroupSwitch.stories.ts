import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import RecipeGroupSwitch from './RecipeGroupSwitch.vue'

const meta = {
  title: 'Recipes/RecipeGroupSwitch',
  component: RecipeGroupSwitch,
  parameters: { layout: 'padded' },
  args: { modelValue: 'dish' },
  render: (args) => ({
    components: { RecipeGroupSwitch },
    setup: () => ({ args, group: ref(args.modelValue) }),
    template: '<div class="flex flex-col items-start"><RecipeGroupSwitch v-bind="args" v-model="group" /></div>',
  }),
} satisfies Meta<typeof RecipeGroupSwitch>

export default meta
type Story = StoryObj<typeof meta>

/** The tabs are named alone, and as wide as the names: the counts are not in the tabs (Tech-spec 21). */
export const Dishes: Story = {}
export const ProductionSelected: Story = { args: { modelValue: 'production' } }
