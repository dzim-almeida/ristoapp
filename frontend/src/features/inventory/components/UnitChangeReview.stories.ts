import type { Meta, StoryObj } from '@storybook/vue3-vite'

import { FULL_PREVIEW, unitChangePreview } from './unit-change.fixtures'
import UnitChangeReview from './UnitChangeReview.vue'

const meta = {
  title: 'Inventory/UnitChangeReview',
  component: UnitChangeReview,
  parameters: { layout: 'padded' },
  args: { preview: FULL_PREVIEW, corrections: {}, password: '' },
} satisfies Meta<typeof UnitChangeReview>

export default meta
type Story = StoryObj<typeof meta>

export const Default: Story = {}

export const WithoutRecipes: Story = { args: { preview: unitChangePreview({ recipes: [] }) } }

export const WrongPassword: Story = { args: { passwordError: 'Senha incorreta.' } }
