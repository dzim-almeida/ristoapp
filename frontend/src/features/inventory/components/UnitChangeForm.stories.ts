import type { Meta, StoryObj } from '@storybook/vue3-vite'

import { CHEESE, unitChangePreview } from './unit-change.fixtures'
import UnitChangeForm from './UnitChangeForm.vue'

const meta = {
  title: 'Inventory/UnitChangeForm',
  component: UnitChangeForm,
  parameters: { layout: 'padded' },
  args: { item: CHEESE, hasStock: true, modelValue: { unit: 'un', quantity: '50.000', equivalentUnit: 'g' } },
} satisfies Meta<typeof UnitChangeForm>

export default meta
type Story = StoryObj<typeof meta>

export const Empty: Story = { args: { modelValue: { unit: null, quantity: null, equivalentUnit: 'g' } } }

export const WithPreview: Story = { args: { preview: unitChangePreview() } }

export const WithoutStock: Story = {
  args: { item: { ...CHEESE, stock: '0.000' }, hasStock: false, modelValue: { unit: 'un', quantity: '200', equivalentUnit: 'g' } },
}

export const Blocked: Story = {
  args: {
    preview: unitChangePreview({
      review_token: null,
      blocks: [{ code: 'ITEM_IN_OPEN_COUNT', message: 'A contagem CT-0041 já mediu este insumo. Valide ou cancele a contagem.' }],
    }),
  },
}
