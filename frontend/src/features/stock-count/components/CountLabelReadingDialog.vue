<script setup lang="ts">
// "Ler etiquetas" (E07b, E08b, E10b; Stock-Count 19 §9.4): one reading for the whole count, in any
// order. Every reading is already written, so closing only closes.
import { Check, CircleX, Keyboard, ScanLine, TriangleAlert } from '@lucide/vue'
import { useQueryClient } from '@tanstack/vue-query'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseInput, BaseLotCodeInput, BaseQrScanner, BaseSegmentedControl } from '@/shared/components'
import { useAuthStore } from '@/features/auth/store'
import { formatDecimal } from '@/shared/utils/decimal'
import { parseLotQr } from '@/shared/utils/lot-qr'

import { stockCountKeys } from '../constants'
import { type ReadingRow, useCountLabelReading } from '../composables/useCountLabelReading'
import CountPotWeightPanel from './CountPotWeightPanel.vue'

const { executionId, keypad = false } = defineProps<{
  executionId: string
  /** The measure mode of the phone: the weight of a pot has the pad on the screen (Stock-Count 70). */
  keypad?: boolean
}>()

const open = defineModel<boolean>('open', { default: false })

const queryClient = useQueryClient()
const reading = useCountLabelReading(executionId, {
  // The item becomes counted: the progress and the lists read again
  onChanged: () => {
    void queryClient.invalidateQueries({ queryKey: stockCountKeys.execution(executionId) })
    // The cook reads his own detail (Stock-Count 57)
    void queryClient.invalidateQueries({ queryKey: stockCountKeys.cookExecution(executionId), exact: true })
  },
})
const { rows, notice, weightRequest, busy, readCount, itemCount } = reading

// Only the admin types a label code (decision 165, Inventory 42): the other roles read by the camera
const canType = computed(() => useAuthStore().hasRole('admin'))

const mode = ref<'qr' | 'code'>('qr')
const MODES = [
  { value: 'qr', label: 'Ler QR Code', icon: ScanLine },
  { value: 'code', label: 'Digitar código', icon: Keyboard },
]
const prefix = ref(`OP-${new Date().getFullYear()}-`)
const number = ref('')
const portion = ref('')

watch(open, (isOpen) => {
  if (!isOpen) return
  reading.reset()
  mode.value = 'qr'
})

const activeMode = computed(() => (canType.value ? mode.value : 'qr'))
/** The weight of a pot being typed on the pad of the measure mode. */
const padOpen = computed(() => keypad && weightRequest.value !== null)
const scanning = computed(() => open.value && activeMode.value === 'qr' && !weightRequest.value)

function onDecode(text: string): void {
  const qr = parseLotQr(text)
  if (!qr || qr.portionNumber === null) {
    notice.value = { tone: 'danger', title: 'Este QR Code não é de uma etiqueta.' }
    return
  }
  void reading.read({ lot_id: qr.lotId, portion_number: qr.portionNumber })
}

/**
 * The lot code, and the portion when there is one: "OP-2026-084-3" (a whole lot has none). A good
 * reading, or a pot that asks for its weight, empties the code: the next one is not typed after
 * it (F16, 2026-12-04).
 */
async function readCode(code: string): Promise<void> {
  const digits = portion.value.replace(/\D/g, '')
  const done = await reading.read({ code: digits ? `${code}-${Number(digits)}` : code })
  if (done || weightRequest.value) {
    number.value = ''
    portion.value = ''
  }
}

const countText = computed(() => `Lidas · ${readCount.value} em ${itemCount.value} ${itemCount.value === 1 ? 'insumo' : 'insumos'}`)
const doneLabel = computed(() => `Concluir leitura · ${readCount.value} ${readCount.value === 1 ? 'etiqueta' : 'etiquetas'}`)

function labelText(row: ReadingRow): string {
  const label = row.label!
  if (label.portioning === 'whole') return label.weight === null ? 'Lote inteiro' : `Lote inteiro · ${formatDecimal(label.weight, { maxPlaces: 3 })}`
  return label.label
}

function statusText(row: ReadingRow): string {
  if (row.status === 'refused') return row.message ?? ''
  if (row.status === 'used') return 'Já usada. Fica como pendência para o administrador.'
  if (row.label?.portioning === 'whole') return 'Contado'
  const count = reading.labelsOf(row.itemId!)
  // The dialog knows only its own readings (F19): the card of the item has the total
  return `Contado · ${count} ${count === 1 ? 'etiqueta lida' : 'etiquetas lidas'} agora`
}

const ROW_TONES = {
  ok: 'bg-surface text-success-text',
  used: 'bg-amber-soft text-amber',
  refused: 'bg-danger-soft text-danger-text',
} as const
const ROW_ICONS = { ok: Check, used: TriangleAlert, refused: CircleX } as const
</script>

<template>
  <BaseDialog
    v-model:open="open"
    title="Ler etiquetas"
    :description="padOpen ? undefined : 'Leia em qualquer ordem. Cada etiqueta entra sozinha no insumo dela.'"
    :icon="ScanLine"
    size="lg"
  >
    <div data-part="count-label-reading" class="flex flex-col gap-4">
      <CountPotWeightPanel
        v-if="weightRequest"
        :title="weightRequest.title"
        :disabled="busy"
        :keypad="keypad"
        @save="(weight, unit) => reading.saveWeight(weight, unit)"
        @skip="reading.skipWeight"
      />
      <template v-else>
        <BaseSegmentedControl v-if="canType" v-model="mode" :options="MODES" legend="Como ler a etiqueta" tone="brand" block />
        <div v-if="activeMode === 'qr'" class="flex flex-col gap-2">
          <BaseQrScanner :active="scanning" :paused="busy" :can-type-code="canType" @decode="onDecode" />
          <p class="text-xs text-text-muted">Aponte a câmera para o QR Code da etiqueta. A leitura é contínua.</p>
          <!-- E07n (Stock-Count 32 §10.9, 3A): the stockist has only the camera (decision 165) -->
          <p v-if="!canType" class="text-xs text-text-muted">QR danificado ou ilegível? Chame o administrador para ler a etiqueta.</p>
        </div>
        <div v-else-if="canType" data-part="code-entry" class="flex flex-col gap-3">
          <BaseLotCodeInput v-model:prefix="prefix" v-model:number="number" :disabled="busy" @submit="readCode">
            <template #append="{ submit }">
              <BaseInput v-model="portion" aria-label="Número da porção" placeholder="Porção" inputmode="numeric" class="w-24" :disabled="busy" @keydown.enter.prevent="submit" />
              <BaseButton variant="secondary" :disabled="busy" @click="submit">Ler</BaseButton>
            </template>
          </BaseLotCodeInput>
          <p class="text-xs text-text-muted">Deixe a porção vazia na etiqueta do lote inteiro.</p>
        </div>
      </template>

      <BaseAlert v-if="notice" data-part="reading-notice" :tone="notice.tone" :title="notice.text ? notice.title : undefined" live>
        {{ notice.text ?? notice.title }}
      </BaseAlert>

      <section v-if="rows.length > 0" aria-labelledby="count-reads-title" class="flex flex-col gap-2">
        <div class="flex flex-wrap items-baseline justify-between gap-2">
          <h3 id="count-reads-title" data-part="read-count" class="text-xs font-semibold tracking-wide text-text-muted uppercase">{{ countText }}</h3>
          <p class="text-xs text-text-muted">Cada leitura já conta. Nada sai do estoque aqui.</p>
        </div>
        <ul data-part="read-list" class="divide-y divide-border overflow-hidden rounded-lg border border-border">
          <li v-for="row in rows" :key="row.key" :data-status="row.status" class="flex items-center gap-3 px-3 py-2.5" :class="ROW_TONES[row.status]">
            <component :is="ROW_ICONS[row.status]" class="size-4 shrink-0" aria-hidden="true" />
            <div class="min-w-0 flex-1">
              <p class="text-sm font-semibold" :class="row.status === 'refused' ? 'text-danger-text' : 'text-text'">{{ row.title }}</p>
              <p v-if="row.label" class="flex flex-wrap items-center gap-x-2 text-xs text-text-body">
                <span>{{ labelText(row) }}</span>
                <span class="font-mono font-semibold text-primary">{{ row.label.lot_code }}</span>
              </p>
              <p data-part="row-status" class="text-xs" :class="row.status === 'ok' ? 'text-text-muted' : ''">{{ statusText(row) }}</p>
            </div>
            <BaseButton v-if="row.status !== 'refused'" variant="secondary" size="sm" :disabled="busy" @click="reading.remove(row)">Remover</BaseButton>
          </li>
        </ul>
      </section>
    </div>

    <!-- With the pad open the only way on is its own "Salvar": the room goes to the keys -->
    <template v-if="!padOpen" #footer>
      <BaseButton v-if="readCount === 0" variant="secondary" @click="open = false">Fechar</BaseButton>
      <BaseButton v-else :leading-icon="Check" class="max-sm:flex-1" @click="open = false">{{ doneLabel }}</BaseButton>
    </template>
  </BaseDialog>
</template>
