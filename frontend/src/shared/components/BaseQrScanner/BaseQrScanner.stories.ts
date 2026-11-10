import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseQrScanner from './BaseQrScanner.vue'

const meta = {
  title: 'Base/BaseQrScanner',
  component: BaseQrScanner,
  args: { active: true, paused: false },
  decorators: [() => ({ template: '<div style="width: 440px"><story /></div>' })],
} satisfies Meta<typeof BaseQrScanner>

export default meta
type Story = StoryObj<typeof meta>

/** Replaces the camera for the story and gives the real one back afterwards. */
function withCamera(getUserMedia: MediaDevices['getUserMedia'] | undefined): Story['beforeEach'] {
  return () => {
    const original = Object.getOwnPropertyDescriptor(navigator, 'mediaDevices')
    Object.defineProperty(navigator, 'mediaDevices', {
      value: getUserMedia ? { getUserMedia } : undefined,
      configurable: true,
    })
    return () => {
      if (original) Object.defineProperty(navigator, 'mediaDevices', original)
      else delete (navigator as { mediaDevices?: MediaDevices }).mediaDevices
    }
  }
}

// A dark canvas stands in for the camera: the frame and the text show as on the tablet
function fakeStream(): Promise<MediaStream> {
  const canvas = document.createElement('canvas')
  canvas.width = 640
  canvas.height = 360
  const context = canvas.getContext('2d')
  if (context) {
    context.fillStyle = '#334155'
    context.fillRect(0, 0, canvas.width, canvas.height)
  }
  return Promise.resolve(canvas.captureStream(1))
}

export const Scanning: Story = { beforeEach: withCamera(fakeStream) }

export const Requesting: Story = { beforeEach: withCamera(() => new Promise<MediaStream>(() => {})) }

export const Denied: Story = {
  beforeEach: withCamera(() => Promise.reject(new DOMException('denied', 'NotAllowedError'))),
}

export const Unavailable: Story = { beforeEach: withCamera(undefined) }

export const Inactive: Story = { args: { active: false } }
