<script setup lang="ts">
// After the PIN (A12; Operational 10 §11.5): who wrote, what changed and the labels of the
// leftovers to print.
import { CircleCheck, Printer } from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseLabel, BaseSkeleton } from '@/shared/components'
import { useLabelPrint, type PrintableLabel } from '@/shared/composables/useLabelPrint'
import { lotLabels } from '@/shared/utils/lot-label'

import type { PrintLabels } from '../types'
import type { BatchOutcome } from './useDeviceLabelReading'
import { deviceInventoryService } from './service'

/** Without a leftover, the result closes by itself (§11.5). */
const AUTO_CLOSE_MS = 3000

const {
  outcome,
  operatorName,
  origin = window.location.origin,
} = defineProps<{
  outcome: BatchOutcome
  operatorName: string
  /** The origin of the QR link (tests pass a fixed one). */
  origin?: string
}>()

const emit = defineEmits<{ close: [] }>()

const printer = useLabelPrint()

const leftovers = computed(() => outcome.results.filter((result) => result.portion !== null))

/** The lots of the new labels, read once to show the preview and print. */
const sources = shallowRef<PrintLabels[] | null>(null)
const loadError = ref<string | null>(null)
const printError = ref<string | null>(null)
const printing = ref(false)
const printed = ref(false)

const portionIds = computed(() => new Set(leftovers.value.map((result) => result.portion!.id)))

function printable(source: PrintLabels): PrintableLabel[] {
  const labels = source.labels.filter((label) => portionIds.value.has(label.portion_id))
  // The device reads no user session (decision 34): no company name on its labels
  return lotLabels(source, labels, '', origin)
}

const previews = computed(() => (sources.value ?? []).flatMap(printable))

async function loadSources(): Promise<void> {
  const lotIds = [...new Set(leftovers.value.map((result) => result.use.lot.id))]
  loadError.value = null
  try {
    sources.value = await Promise.all(lotIds.map((lotId) => deviceInventoryService.lotLabels(lotId)))
  } catch (error) {
    loadError.value = toApiError(error).message
  }
}

/** "Imprimir etiqueta": the print is recorded in the name of the cook of the PIN, then printed. */
async function print(): Promise<void> {
  if (!sources.value || printing.value) return
  printing.value = true
  printError.value = null
  try {
    const recorded = await Promise.all(
      sources.value.map((source) =>
        deviceInventoryService.recordLabelPrint(source.lot_id, {
          portion_ids: source.labels.filter((label) => portionIds.value.has(label.portion_id)).map((label) => label.portion_id),
          operator_id: outcome.operatorId,
        }),
      ),
    )
    await printer.print(recorded.flatMap(printable))
    printed.value = true
  } catch (error) {
    printError.value = toApiError(error).message
  } finally {
    printing.value = false
  }
}

let timer: ReturnType<typeof setTimeout> | undefined
onMounted(() => {
  if (leftovers.value.length > 0) void loadSources()
  else timer = setTimeout(() => emit('close'), AUTO_CLOSE_MS)
})
onBeforeUnmount(() => clearTimeout(timer))

const printLabel = computed(() => (leftovers.value.length > 1 ? `Imprimir ${leftovers.value.length} etiquetas` : 'Imprimir etiqueta'))
</script>

<template>
  <div data-part="device-label-result" class="flex flex-col gap-5">
    <BaseAlert data-part="result-saved" tone="success" :icon="CircleCheck" :title="`Gravado no nome de ${operatorName}`" live>
      {{ outcome.summary }}
    </BaseAlert>

    <!-- A12: the new labels of the leftovers -->
    <section v-if="leftovers.length > 0" data-part="result-leftovers" class="flex flex-col gap-4" aria-labelledby="leftover-label-title">
      <header>
        <h3 id="leftover-label-title" class="text-base font-semibold text-text">
          {{ leftovers.length > 1 ? 'Etiquetas das sobras' : 'Etiqueta da sobra' }}
        </h3>
        <p class="text-sm text-text-body">
          {{ leftovers.map((result) => `${result.use.lot.item_name} · ${result.use.lot.code}`).join('; ') }}
        </p>
      </header>
      <BaseAlert v-if="loadError" tone="danger" live>{{ loadError }}</BaseAlert>
      <div v-else-if="!sources" class="flex flex-wrap justify-center gap-3" aria-busy="true" aria-label="Carregando a etiqueta">
        <BaseSkeleton class="h-40 w-60 rounded-lg" />
      </div>
      <div v-else data-part="leftover-previews" class="flex flex-wrap justify-center gap-3">
        <BaseLabel v-for="{ key, ...label } in previews" :key="key" v-bind="label" />
      </div>
      <BaseAlert tone="warning">A sobra fica com "Etiqueta pendente" e não pode ser lida até a impressão ser confirmada.</BaseAlert>
      <BaseAlert v-if="printError" tone="danger" live>{{ printError }}</BaseAlert>
      <BaseAlert v-if="printed" data-part="result-printed" tone="success" live>Impressão registrada. A sobra já pode ser lida.</BaseAlert>
      <div class="flex flex-wrap justify-end gap-3">
        <BaseButton variant="secondary" :disabled="printing" @click="emit('close')">{{ printed ? 'Fechar' : 'Imprimir depois' }}</BaseButton>
        <BaseButton
          v-if="!printed"
          data-part="print-leftover"
          :leading-icon="Printer"
          :loading="printing"
          :disabled="!sources || printing"
          @click="print"
        >
          {{ printLabel }}
        </BaseButton>
      </div>
    </section>

    <div v-else class="flex justify-end">
      <BaseButton variant="secondary" @click="emit('close')">Fechar</BaseButton>
    </div>
  </div>
</template>
