import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ref } from 'vue'

import PinPad from '../PinPad/PinPad.vue'
import PinInput from './PinInput.vue'

const meta = {
  title: 'Base/PinInput',
  component: PinInput,
  args: { label: 'PIN de Marcos' },
} satisfies Meta<typeof PinInput>

export default meta
type Story = StoryObj<typeof meta>

function story(initial: string, extra: { error?: boolean; disabled?: boolean } = {}): Story {
  return {
    render: (args) => ({
      components: { PinInput },
      setup: () => ({ args, pin: ref(initial), extra }),
      template: '<PinInput v-model="pin" v-bind="{ ...args, ...extra }" />',
    }),
  }
}

export const Empty = story('')
export const Partial = story('48')
export const Error = story('', { error: true })
export const Disabled = story('', { disabled: true })

/** On touch devices the pad types in the field (Production 19, Operational 07). */
export const WithPad: Story = {
  render: (args) => ({
    components: { PinInput, PinPad },
    setup: () => {
      const pin = ref('')
      return {
        args,
        pin,
        digit: (value: string) => (pin.value = (pin.value + value).slice(0, 4)),
        backspace: () => (pin.value = pin.value.slice(0, -1)),
      }
    },
    template: `
      <div style="width: min(420px, calc(100vw - 32px)); display: flex; flex-direction: column; gap: 16px">
        <div style="display: flex; justify-content: center"><PinInput v-model="pin" v-bind="args" on-screen-pad /></div>
        <PinPad @digit="digit" @clear="pin = ''" @backspace="backspace" />
      </div>`,
  }),
}
