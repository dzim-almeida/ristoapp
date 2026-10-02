import type { Meta, StoryObj } from '@storybook/vue3-vite'

import { BaseTooltipProvider } from '@/shared/components'

import TemporaryPasswordDialog from './TemporaryPasswordDialog.vue'

const meta = {
  title: 'Team/TemporaryPasswordDialog',
  component: TemporaryPasswordDialog,
  parameters: {
    // The dialog is teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
  decorators: [() => ({ components: { BaseTooltipProvider }, template: '<BaseTooltipProvider><story /></BaseTooltipProvider>' })],
  args: {
    open: true,
    variant: 'created',
    name: 'Fernanda Santos',
    email: 'fernanda.santos@exemplo.com',
    // Sample only: never a real password
    password: 'K7QM-9XRT-4HWZ',
  },
} satisfies Meta<typeof TemporaryPasswordDialog>

export default meta
type Story = StoryObj<typeof meta>

/** Right after the registration (Figma 225:762). */
export const Created: Story = {}

/** "Gerar nova senha provisória" from the list. */
export const Reset: Story = { args: { variant: 'reset' } }
