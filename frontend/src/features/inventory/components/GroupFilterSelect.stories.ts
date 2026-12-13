import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import GroupFilterSelect from './GroupFilterSelect.vue'

// Fictitious groups: the counts are the items each one holds
const OPTIONS = [
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d71', name: 'Carnes e Aves', itemCount: 42 },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d72', name: 'Hortifrúti', itemCount: 27 },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d73', name: 'Secos e grãos para a cozinha quente', itemCount: 1 },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d74', name: 'Bebidas', itemCount: 0 },
]

const meta = {
  title: 'Inventory/GroupFilterSelect',
  component: GroupFilterSelect,
  parameters: {
    layout: 'padded',
    // The menu is teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
  args: { options: OPTIONS },
  render: (args) => ({
    components: { GroupFilterSelect, BaseTooltipProvider },
    setup: () => ({ args, chosen: ref<string[]>(args.modelValue ?? []) }),
    template:
      '<BaseTooltipProvider><div class="w-60 bg-app-background p-8"><GroupFilterSelect v-bind="args" v-model="chosen" /></div></BaseTooltipProvider>',
  }),
} satisfies Meta<typeof GroupFilterSelect>

export default meta
type Story = StoryObj<typeof meta>

/** No group chosen: every group, no filter. */
export const AllGroups: Story = {}

export const OneGroup: Story = { args: { modelValue: [OPTIONS[0]!.id] } }

/** From two on the trigger counts them. */
export const SeveralGroups: Story = { args: { modelValue: [OPTIONS[0]!.id, OPTIONS[1]!.id] } }

/** While the groups load or fail the trigger stays closed. */
export const Disabled: Story = { args: { disabled: true } }
