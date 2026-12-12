import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import RecipeGroupSwitch from './RecipeGroupSwitch.vue'

const meta = {
  title: 'Recipes/RecipeGroupSwitch',
  component: RecipeGroupSwitch,
  parameters: { layout: 'padded' },
  args: { modelValue: 'dish', counts: { dish: '38', production: '12' } },
  render: (args) => ({
    components: { RecipeGroupSwitch },
    setup: () => ({ args, group: ref(args.modelValue) }),
    template: '<RecipeGroupSwitch v-bind="args" v-model="group" />',
  }),
} satisfies Meta<typeof RecipeGroupSwitch>

export default meta
type Story = StoryObj<typeof meta>

/** The overview: how many recipes each tab holds. */
export const Counts: Story = {}
export const ProductionSelected: Story = { args: { modelValue: 'production' } }
/** While the summary loads: the names alone. */
export const Loading: Story = { args: { counts: null } }
/** The summary failed. */
export const Failed: Story = { args: { counts: { dish: '—', production: '—' } } }
/** The categories screen: "N de 15". */
export const CategoryLimit: Story = { args: { counts: { dish: '15 de 15', production: '2 de 15' } } }
