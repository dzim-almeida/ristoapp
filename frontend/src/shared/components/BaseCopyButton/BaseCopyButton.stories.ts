import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseCopyButton from './BaseCopyButton.vue'

const meta = {
  title: 'Base/BaseCopyButton',
  component: BaseCopyButton,
  args: { value: 'K7QM-9XRT-4HWZ', label: 'Copiar Senha' },
} satisfies Meta<typeof BaseCopyButton>

export default meta
type Story = StoryObj<typeof meta>

/** A clipboard that answers as the story says, so success and failure can be seen. */
function withClipboard(works: boolean) {
  return () => {
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: { writeText: () => (works ? Promise.resolve() : Promise.reject(new Error('denied'))) },
    })
    return { template: '<story />' }
  }
}

export const Secondary: Story = { decorators: [withClipboard(true)] }

/** Over the dark secret panel of the Figma dialog (225:793). */
export const OnDark: Story = {
  args: { variant: 'on-dark' },
  decorators: [
    withClipboard(true),
    () => ({ template: '<div class="rounded-xl bg-secret p-4"><story /></div>' }),
  ],
}

export const Failure: Story = { decorators: [withClipboard(false)] }
