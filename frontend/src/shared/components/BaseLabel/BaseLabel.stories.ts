import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseButton from '../BaseButton/BaseButton.vue'
import { useLabelPrint, type PrintableLabel } from '../../composables/useLabelPrint'
import BaseLabel from './BaseLabel.vue'

const QR = 'https://app.ristoapp.com.br/l/7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e5f'

const meta = {
  title: 'Base/BaseLabel',
  component: BaseLabel,
  args: {
    title: 'MOLHO DE TOMATE BASE - 2 L',
    lotLine: 'Lote OP-2026-084',
    portionLine: 'Porção 2 de 4',
    producedLine: 'Fabricação: 03/11/26 14:32',
    expiryLine: 'VALIDADE 06/11/26 14:32',
    conservationLine: 'Refrigerado (até 4 °C)',
    qrValue: `${QR}?p=2&q=2L`,
    footerLines: ['Resp.: Ana Souza · Lote 9,5 L', 'Restaurante Bella Massa'],
    scale: 1,
  },
} satisfies Meta<typeof BaseLabel>

export default meta
type Story = StoryObj<typeof meta>

/** Real size: 60 x 40 mm. */
export const RealSize: Story = {}

/** As in the preview of frame 537-2. */
export const Enlarged: Story = {
  args: { scale: 1.9 },
  decorators: [() => ({ template: '<div style="padding: 24px; background: #f1f5f9"><story /></div>' })],
}

export const LongTitle: Story = {
  args: { title: 'CREME DE CONFEITEIRO COM BAUNILHA DE MADAGASCAR - 1,5 KG', scale: 1.9 },
}

export const Remainder: Story = {
  args: { title: 'MOLHO DE TOMATE BASE - 1,5 L', portionLine: 'Restante', qrValue: `${QR}?p=5&q=1.5L`, scale: 1.9 },
}

/**
 * The print sheet as the printer gets it, without the dialog: for checking the PDF
 * (Chromium "Save as PDF" or `--print-to-pdf`) in 60 x 40 mm pages.
 */
export const PrintSheet: Story = {
  render: (args) => ({
    setup() {
      window.print = () => {}
      void useLabelPrint().print(
        [1, 2, 3].map((portion) => ({
          ...args,
          key: String(portion),
          portionLine: `Porção ${portion} de 3`,
          qrValue: `${QR}?p=${portion}&q=2L`,
          scale: 1,
        })),
      )
      return {}
    },
    template: '<p>Folha de impressão montada (3 etiquetas).</p>',
  }),
}

/** Opens the browser print dialog with three labels, one page each. */
export const Print: Story = {
  render: (args) => ({
    components: { BaseButton, BaseLabel },
    setup() {
      const { print, printing } = useLabelPrint()
      const labels: PrintableLabel[] = [1, 2, 3].map((portion) => ({
        ...args,
        key: String(portion),
        portionLine: `Porção ${portion} de 3`,
        qrValue: `${QR}?p=${portion}&q=2L`,
        scale: 1,
      }))
      return { args, print: () => print(labels), printing }
    },
    template: `
      <div style="display: flex; flex-direction: column; gap: 16px; align-items: flex-start">
        <BaseLabel v-bind="args" />
        <BaseButton :loading="printing" @click="print">Imprimir 3 etiquetas</BaseButton>
      </div>`,
  }),
}
