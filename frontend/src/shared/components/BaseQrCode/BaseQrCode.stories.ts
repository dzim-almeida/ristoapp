import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseQrCode from './BaseQrCode.vue'

const meta = {
  title: 'Base/BaseQrCode',
  component: BaseQrCode,
  args: {
    value: 'https://app.ristoapp.com.br/l/7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e5f?p=2&q=2L',
    label: 'QR Code do lote OP-2026-084',
    size: 120,
  },
} satisfies Meta<typeof BaseQrCode>

export default meta
type Story = StoryObj<typeof meta>

export const Default: Story = {}
export const Small: Story = { args: { size: 84 } }
