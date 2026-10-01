import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseSkeleton from './BaseSkeleton.vue'

const meta = {
  title: 'Base/BaseSkeleton',
  component: BaseSkeleton,
} satisfies Meta<typeof BaseSkeleton>

export default meta
type Story = StoryObj<typeof meta>

/** The three shapes, as a loading row of a table would combine them. */
export const Shapes: Story = {
  render: () => ({
    components: { BaseSkeleton },
    template: `
      <div class="flex w-96 items-center gap-3" aria-busy="true">
        <BaseSkeleton shape="circle" />
        <div class="flex flex-1 flex-col gap-2">
          <BaseSkeleton width="w-40" />
          <BaseSkeleton width="w-24" height="h-3" />
        </div>
        <BaseSkeleton shape="block" width="w-20" height="h-8" />
      </div>`,
  }),
}
