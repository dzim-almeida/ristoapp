import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'
import type { LabelReadingRequest } from '@/shared/composables/useLabelReading'

import { LOT_ID, ORDER_ID, WHOLE_LOT_ID, labelInfo, labelUse, lotByCode, wholeInfo } from '../label-reading.fixtures'
import { inventoryService } from '../service'
import type { LabelInfo } from '../types'
import LabelReadingDialog from './LabelReadingDialog.vue'

/**
 * The "Ler etiqueta" dialog of the app (Inventory 41 §10.3: a total take). No API in the story: the service
 * answers with the fixtures, and each story opens on the label of its request.
 */
function useService(info: LabelInfo): void {
  inventoryService.getLabel = async () => info
  inventoryService.getLotByCode = async () => lotByCode()
  inventoryService.useLabel = async (payload) =>
    labelUse({ portion_number: payload.portion_number, portion_label: `Porção ${payload.portion_number} de 10` })
  inventoryService.useLabelInOrder = async (_order, payload) => labelUse({ portion_number: payload.portion_number })
  inventoryService.discardExpiredLot = async () => ({}) as never
}

function story(request: LabelReadingRequest | null, info: LabelInfo = labelInfo()): Story {
  return {
    decorators: [
      () => {
        useService(info)
        return {
          components: { BaseTooltipProvider },
          setup: () => {
            const router = useRouter()
            if (!router.hasRoute('producao-lote')) router.addRoute({ path: '/producao/lotes/:lotId', name: 'producao-lote', component: { render: () => null } })
          },
          provide: { [VUE_QUERY_CLIENT]: new QueryClient({ defaultOptions: { queries: { retry: false } } }) },
          template: '<BaseTooltipProvider><story /></BaseTooltipProvider>',
        }
      },
    ],
    render: () => ({
      components: { LabelReadingDialog },
      setup: () => ({ open: ref(true), request }),
      template: '<LabelReadingDialog v-model:open="open" :request="request" />',
    }),
  }
}

const meta = {
  title: 'Inventory/LabelReadingDialog',
  component: LabelReadingDialog,
  parameters: { layout: 'fullscreen', a11y: { context: 'body' } },
} satisfies Meta<typeof LabelReadingDialog>

export default meta
type Story = StoryObj<typeof meta>

/** The camera, nothing read yet. */
export const Camera = story(null)
/** A portion read by its QR link: "Porção baixada." and "Lidas agora · 1". */
export const PorcaoLida = story({ lotId: LOT_ID, portionNumber: 4 })
/** A whole lot ("pote") is read in one go: "Pote baixado: o lote acabou.". */
export const LoteInteiro = story({ lotId: WHOLE_LOT_ID, portionNumber: 1 }, wholeInfo())
/** A label already read by Ana: refused, with no return. */
export const JaUsada = story(
  { lotId: LOT_ID, portionNumber: 3 },
  labelInfo({ portion_number: 3, portion_label: 'Porção 3 de 10', can_use: false, use_refusal: 'LABEL_ALREADY_USED', status: 'used', uses: [labelUse({ portion_number: 3, portion_label: 'Porção 3 de 10', actor_name: 'Ana' })] }),
)
/** An expired lot offers the discard, with its justification (decision 163). */
export const LoteVencido = story({ lotId: LOT_ID, portionNumber: 4 }, labelInfo({ can_use: false, use_refusal: 'LABEL_LOT_EXPIRED', lot_status: 'expired' }))
/** Production 21: the readings go into the order. */
export const NaOrdem = story({ order: { id: ORDER_ID, code: 'OP-2026-095' } })
