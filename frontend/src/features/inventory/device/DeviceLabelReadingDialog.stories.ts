import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { ref } from 'vue'

import { operatorsService } from '@/shared/api/operators'
import { BaseTooltipProvider } from '@/shared/components'
import type { LabelReadingRequest } from '@/shared/composables/useLabelReading'

import { LOT_ID, ORDER_ID, WHOLE_LOT_ID, labelInfo, labelUse, wholeInfo } from '../label-reading.fixtures'
import type { LabelInfo } from '../types'
import DeviceLabelReadingDialog from './DeviceLabelReadingDialog.vue'
import { deviceInventoryService } from './service'

/**
 * The "Ler etiqueta" dialog of the shared device (Operational 10, A02 to A14). No API in the story:
 * the services answer with the fixtures. The list writes nothing until the PIN.
 */
function useService(info: LabelInfo): void {
  operatorsService.listOperators = async () => [
    { id: '0f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c', name: 'Marcos Silva' },
    { id: '1f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c', name: 'Ana Souza' },
    { id: '2f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c', name: 'Bruno Lima' },
  ]
  deviceInventoryService.getLabel = async () => info
  deviceInventoryService.labelBatch = async () => ({ results: [{ kind: 'use', use: labelUse(), corrected_lot: null, portion: null }] })
}

function story(request: LabelReadingRequest | null, info: LabelInfo = labelInfo()): Story {
  return {
    decorators: [
      () => {
        useService(info)
        return {
          components: { BaseTooltipProvider },
          provide: { [VUE_QUERY_CLIENT]: new QueryClient({ defaultOptions: { queries: { retry: false } } }) },
          template: '<BaseTooltipProvider><story /></BaseTooltipProvider>',
        }
      },
    ],
    render: () => ({
      components: { DeviceLabelReadingDialog },
      setup: () => ({ open: ref(true), request }),
      template: '<DeviceLabelReadingDialog v-model:open="open" :request="request" :idle-seconds="600" />',
    }),
  }
}

const meta = {
  title: 'Inventory/DeviceLabelReadingDialog',
  component: DeviceLabelReadingDialog,
  parameters: { layout: 'fullscreen', a11y: { context: 'body' } },
} satisfies Meta<typeof DeviceLabelReadingDialog>

export default meta
type Story = StoryObj<typeof meta>

/** A02: the camera, the list empty. */
export const Camera = story(null)
/** A03: a portion in the list, "Tirar", nothing written yet. */
export const PorcaoNaLista = story({ lotId: LOT_ID, portionNumber: 4 })
/** A07: a whole lot asks how much is taken; "Incluir" puts it in the list. */
export const LoteInteiro = story({ lotId: WHOLE_LOT_ID, portionNumber: 1 }, wholeInfo())
/** A06: a used label offers the return and the leftover. */
export const Devolucao = story({ lotId: LOT_ID, portionNumber: 4 }, labelInfo({ use_refusal: 'LABEL_ALREADY_USED', status: 'used', uses: [labelUse()] }))
/** B01: a refused label stays in the list as "Recusada". */
export const Recusada = story({ lotId: LOT_ID, portionNumber: 4 }, labelInfo({ use_refusal: 'PORTION_REPLACED', can_use: false }))
/** C03: inside an order. */
export const NaOrdem = story({ order: { id: ORDER_ID, code: 'OP-2026-090', responsibleName: 'Ana Souza' } })
