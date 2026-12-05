<script setup lang="ts">
import { CircleCheck, Printer, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseAlert, BaseBadge, BaseButton, BaseDialog, BaseLabel } from '@/shared/components'

import { useLotLabels, useLotLabelsQuery } from '../composables/useLotLabels'
import { useProductionApi } from '../composables/useProductionApi'
import { lotLabels, shortDateTime } from '@/shared/utils/lot-label'
import type { OperatorIdentity } from '../types'

const { lotId, leftoverIds, summary, operator } = defineProps<{
  lotId: string
  /** The new portions in "Etiqueta pendente" (decision 80). */
  leftoverIds: string[]
  /** "Devolvido ao estoque: 2,5 L do lote OP-2026-084." */
  summary: string
  /** On the device: who returned prints the leftover label (decision 50). */
  operator?: OperatorIdentity
}>()

const open = defineModel<boolean>('open', { required: true })

const auth = useAuthStore()
// The device reads no user session (decision 34): its labels go without the company name
const { device } = useProductionApi()
const companyName = device ? '' : (auth.company?.trade_name ?? '')
const labelsQuery = useLotLabelsQuery(computed(() => lotId), open)
const printing = useLotLabels()

const source = computed(() => labelsQuery.data.value ?? null)
const leftovers = computed(() => source.value?.labels.filter((label) => leftoverIds.includes(label.portion_id)) ?? [])
const previews = computed(() =>
  source.value ? lotLabels(source.value, leftovers.value, companyName, window.location.origin) : [],
)
const printLabel = computed(() => (leftovers.value.length === 1 ? 'Imprimir 1 etiqueta' : `Imprimir ${leftovers.value.length} etiquetas`))

async function print(): Promise<void> {
  if (!source.value) return
  if (await printing.print(source.value, leftoverIds, operator)) open.value = false
}
</script>

<template>
  <BaseDialog
    v-model:open="open"
    title="Etiqueta da sobra"
    :description="source ? `${source.item_name} · ${source.code}` : undefined"
    :icon="Printer"
    size="lg"
  >
    <div class="flex flex-col gap-4">
      <BaseAlert tone="success" :icon="CircleCheck">{{ summary }}</BaseAlert>
      <BaseAlert v-if="printing.error.value" tone="danger" live>{{ printing.error.value }}</BaseAlert>

      <div v-if="source" class="flex flex-wrap gap-2">
        <BaseBadge shape="pill">{{ leftovers.length === 1 ? '1 etiqueta nova' : `${leftovers.length} etiquetas novas` }}</BaseBadge>
        <BaseBadge v-for="label in leftovers" :key="label.portion_id" shape="pill">{{ label.label }}</BaseBadge>
        <BaseBadge tone="info" shape="pill">{{ source.conservation_mode_name }} · validade {{ shortDateTime(source.expires_at) }}</BaseBadge>
      </div>

      <!-- The label of the UI 09 in a larger scale (frame 537-2) -->
      <div class="flex flex-col items-center gap-2 overflow-x-auto rounded-2xl bg-surface-subtle p-6">
        <BaseLabel v-for="{ key, ...label } in previews" :key="key" v-bind="label" :scale="1.6" class="rounded-lg border border-border-strong shadow-card" />
        <p class="text-xs text-text-body">Etiqueta de 60 × 40 mm, em escala ampliada</p>
      </div>

      <BaseAlert :icon="TriangleAlert" class="border-amber-border! bg-amber-soft! text-amber!">
        A sobra fica com <strong>"Etiqueta pendente"</strong> e não pode ser separada até a impressão. Cole a etiqueta nova por cima da
        antiga: o QR antigo deixou de valer.
      </BaseAlert>
    </div>

    <template #footer>
      <BaseButton variant="secondary" size="sm" @click="open = false">Imprimir depois</BaseButton>
      <BaseButton size="sm" :leading-icon="Printer" :loading="printing.busy.value" :disabled="leftovers.length === 0" @click="print">
        {{ printLabel }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>
