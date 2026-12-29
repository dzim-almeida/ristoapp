<script setup lang="ts">
import { CircleCheck, Printer } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseAlert, BaseBadge, BaseButton, BaseDialog, BaseLabel } from '@/shared/components'

import { useLotLabels, useLotLabelsQuery } from '../composables/useLotLabels'
import { useProductionApi } from '../composables/useProductionApi'
import { lotLabels, shortDateTime } from '@/shared/utils/lot-label'
import type { OperatorIdentity } from '../types'
import { formatQuantity } from '../utils'

const { lotId, message, operator } = defineProps<{
  lotId: string
  /** "Produção concluída. O lote OP-2026-084 entrou no estoque com 9,5 L." */
  message: string
  /** On the device: who completed the order prints its labels (decision 50). */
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
// 60 mm at 1.6x is wider than a phone screen: the enlarged preview fits the width on phones (audit ENH-008)
const previewScale = (window.matchMedia?.('(min-width: 640px)').matches ?? true) ? 1.6 : 1
const printable = computed(() => source.value?.labels.filter((label) => label.printable) ?? [])
const previews = computed(() =>
  source.value ? lotLabels(source.value, source.value.labels, companyName, window.location.origin) : [],
)
const selected = ref(0)
watch(open, (isOpen) => {
  if (isOpen) selected.value = 0
})
const current = computed(() => {
  const preview = previews.value[selected.value]
  if (!preview) return null
  const { key: _key, ...label } = preview
  return label
})
const printLabel = computed(() => (printable.value.length === 1 ? 'Imprimir 1 Etiqueta' : `Imprimir ${printable.value.length} Etiquetas`))

// The print is recorded first (decision 77); closing without printing loses nothing (D3)
async function print(): Promise<void> {
  if (!source.value) return
  if (await printing.print(source.value, undefined, operator)) open.value = false
}
</script>

<template>
  <!-- Frame 537-2 -->
  <BaseDialog
    v-model:open="open"
    title="Pré-visualização das etiquetas"
    :description="source ? `${source.item_name} · ${source.code}` : undefined"
    :icon="Printer"
    size="lg"
  >
    <div class="flex flex-col gap-4">
      <BaseAlert tone="success" :icon="CircleCheck">{{ message }}</BaseAlert>
      <BaseAlert v-if="printing.error.value" tone="danger" live>{{ printing.error.value }}</BaseAlert>

      <template v-if="source">
        <div class="flex flex-wrap gap-2">
          <BaseBadge shape="pill">{{ source.labels.length === 1 ? '1 etiqueta' : `${source.labels.length} etiquetas` }}</BaseBadge>
          <BaseBadge tone="info" shape="pill">{{ source.conservation_mode_name }} · validade {{ shortDateTime(source.expires_at) }}</BaseBadge>
        </div>

        <div class="flex flex-col items-center gap-2 overflow-x-auto rounded-2xl bg-surface-subtle p-6">
          <BaseLabel v-if="current" v-bind="current" :scale="previewScale" class="rounded-lg border border-border-strong shadow-card" />
          <p class="text-xs text-text-body">Etiqueta de 60 × 40 mm, em escala ampliada</p>
        </div>

        <section aria-labelledby="labels-preview-title" class="flex flex-col gap-2">
          <div class="flex flex-wrap items-baseline justify-between gap-2">
            <h3 id="labels-preview-title" class="text-xs font-semibold tracking-wider text-text-body uppercase">Etiquetas</h3>
            <span class="text-xs text-text-muted">Selecione para ver cada uma</span>
          </div>
          <ul class="flex flex-wrap gap-2">
            <li v-for="(label, index) in source.labels" :key="label.portion_id">
              <button
                type="button"
                data-part="label-card"
                :aria-pressed="selected === index"
                :class="[
                  'flex min-w-24 flex-col items-start rounded-xl border px-3 py-2 text-left transition-colors focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none',
                  selected === index ? 'border-primary bg-primary-soft' : 'border-border bg-surface hover:border-border-strong',
                ]"
                @click="selected = index"
              >
                <span class="text-xs font-semibold text-text">{{ label.label.replace(/ de \d+$/, '') }}</span>
                <span class="text-xs text-text-body">{{ formatQuantity(label.quantity, source.unit) }}</span>
              </button>
            </li>
          </ul>
        </section>
        <p class="text-xs text-text-muted">
          As etiquetas usam as datas gravadas no lote. Se a impressão falhar, você pode imprimir de novo no detalhe da ordem de produção.
        </p>
      </template>
      <p v-else class="text-sm text-text-muted">Carregando as etiquetas…</p>
    </div>

    <template #footer>
      <BaseButton variant="secondary" size="sm" @click="open = false">Imprimir Depois</BaseButton>
      <BaseButton size="sm" :leading-icon="Printer" :loading="printing.busy.value" :disabled="printable.length === 0" @click="print">
        {{ printLabel }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>
