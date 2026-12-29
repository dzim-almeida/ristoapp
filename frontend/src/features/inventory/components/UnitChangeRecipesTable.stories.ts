import type { Meta, StoryObj } from '@storybook/vue3-vite'

import { FULL_PREVIEW } from './unit-change.fixtures'
import UnitChangeRecipesTable from './UnitChangeRecipesTable.vue'

const meta = {
  title: 'Inventory/UnitChangeRecipesTable',
  component: UnitChangeRecipesTable,
  parameters: { layout: 'padded' },
  args: { recipes: FULL_PREVIEW.recipes, modelValue: {} },
} satisfies Meta<typeof UnitChangeRecipesTable>

export default meta
type Story = StoryObj<typeof meta>

export const Default: Story = {}

export const Corrected: Story = { args: { modelValue: { [FULL_PREVIEW.recipes[1]!.recipe_id]: '0.500' } } }

export const Empty: Story = { args: { recipes: [] } }
