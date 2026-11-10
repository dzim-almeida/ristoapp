<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDecimalInput, BaseField, BaseLotCodeInput } from '@/shared/components'
import { addDecimal, compareDecimal } from '@/shared/utils/decimal'

import { useLotLookup, useSeparate } from '../composables/useSeparate'
import { UNIT_LABELS } from '../constants'
import { shortDateTime } from '../labels'
import type { Lot } from '../types'
import { formatQuantity, joinLabels, portionShortcuts, quantityShortcuts } from '../utils'
import LotStatusBadge from './LotStatusBadge.vue'
import PortionChips from './PortionChips.vue'

const { lotId = null, code = null } = defineProps<{
  /** A lot read by its QR without portion. */
  lotId?: string | null
  /** The suggested lot of an order (Production 10 preset): "OP-2026-084". */
  code?: string | null
}>()

const emit = defineEmits<{
  done: [message: string]
  /** The button of the dialog footer. */
  action: [action: { label: string; disabled: boolean; loading: boolean }]
}>()

const { find } = useLotLookup()
const { separate, pending } = useSeparate()

const prefix = ref<string | undefined>(undefined)
const number = ref('')
const lot = ref<Lot | null>(null)
const searching = ref(false)
const codeError = ref<string | null>(null)
const lotError = ref<string | null>(null)
const quantityError = ref<string | null>(null)
const chosen = ref<number[]>([])
const quantity = ref<string | null>(null)

async function load(by: { code: string } | { id: string }): Promise<void> {
  codeError.value = null
  lotError.value = null
  quantityError.value = null
  searching.value = true
  const outcome = await find(by)
  searching.value = false
  chosen.value = []
  quantity.value = null
  if ('error' in outcome) {
    lot.value = null
    codeError.value = outcome.error.status === 404 ? 'Lote não encontrado.' : outcome.error.message
    return
  }
  lot.value = outcome.lot
}

// "OP-2026-084" → prefix "OP-2026-" and number "084" (a suggested lot or a lot read by QR)
function fill(text: string): void {
  const match = /^(.*-)(\d+)$/.exec(text)
  if (!match) return
  prefix.value = match[1]
  number.value = match[2]!
}

watch(
  () => code,
  (value) => {
    if (!value) return
    fill(value)
    void load({ code: value })
  },
  { immediate: true },
)
watch(
  () => lotId,
  async (value) => {
    if (!value) return
    await load({ id: value })
    if (lot.value) fill(lot.value.code)
  },
  { immediate: true },
)

const unit = computed(() => lot.value?.item.unit ?? 'kg')
const show = (value: string) => formatQuantity(value, unit.value)
const stored = computed(() => lot.value?.portions.filter((portion) => portion.status === 'stored') ?? [])
const portioned = computed(() => lot.value?.portioning === 'portions')
const shortcuts = computed(() => portionShortcuts(stored.value.length))
const qtyShortcuts = computed(() => (lot.value ? quantityShortcuts(lot.value.stored_quantity, unit.value) : []))

const chosenPortions = computed(() => stored.value.filter((portion) => chosen.value.includes(portion.number)))
const chosenTotal = computed(() => chosenPortions.value.reduce((sum, portion) => addDecimal(sum, portion.quantity, 3), '0'))
const keptPortions = computed(() => stored.value.filter((portion) => !chosen.value.includes(portion.number)))
const keptTotal = computed(() => keptPortions.value.reduce((sum, portion) => addDecimal(sum, portion.quantity, 3), '0'))
const short = (label: string) => label.replace(/ de \d+$/, '')

// The note of the preview for the whole lot: how much is stored
const storedNote = computed(() => {
  if (!lot.value) return ''
  if (!portioned.value) return `Guardado ${show(lot.value.stored_quantity)}`
  return `Guardado ${show(lot.value.stored_quantity)} em ${stored.value.length} ${stored.value.length === 1 ? 'etiqueta' : 'etiquetas'}`
})

function useShortcut(count: number): void {
  chosen.value = stored.value.slice(0, count).map((portion) => portion.number)
}

const actionLabel = computed(() => {
  if (portioned.value) {
    const count = chosen.value.length
    return count === 0 ? 'Separar' : `Separar ${count} ${count === 1 ? 'porção' : 'porções'}`
  }
  return quantity.value ? `Separar ${show(quantity.value)}` : 'Separar'
})
/** An expired lot is only discarded: nothing in it can be chosen (production review R17). */
const expired = computed(() => lot.value?.status === 'expired')
const ready = computed(() => Boolean(lot.value) && !expired.value && (portioned.value ? chosen.value.length > 0 : Boolean(quantity.value && compareDecimal(quantity.value, '0') > 0)))

watch(
  [actionLabel, ready, pending],
  () => emit('action', { label: actionLabel.value, disabled: !ready.value, loading: pending.value }),
  { immediate: true },
)

async function submit(): Promise<void> {
  const current = lot.value
  if (!current || !ready.value) return
  lotError.value = null
  quantityError.value = null
  const outcome = portioned.value
    ? await separate({ lot_id: current.id, portion_numbers: chosen.value })
    : await separate({ lot_id: current.id, quantity: quantity.value! })
  if ('error' in outcome) {
    // Someone else may have separated or used part of the lot meanwhile: the card reloads,
    // keeping the reason and only the chosen portions still stored (final verification V5)
    const refreshed = await find({ id: current.id })
    if ('lot' in refreshed) {
      lot.value = refreshed.lot
      const storedNow = new Set(refreshed.lot.portions.filter((portion) => portion.status === 'stored').map((portion) => portion.number))
      chosen.value = chosen.value.filter((number) => storedNow.has(number))
    }
    if (outcome.error.code === 'INSUFFICIENT_STORED_STOCK') quantityError.value = outcome.error.message
    else lotError.value = outcome.error.message
    return
  }
  const what = portioned.value ? `${joinLabels(chosenPortions.value.map((portion) => short(portion.label)))} (${show(chosenTotal.value)})` : show(quantity.value!)
  emit('done', `Separado do lote ${current.code}: ${what}.`)
}

defineExpose({ submit })
</script>

<template>
  <div class="flex flex-col gap-5">
    <BaseLotCodeInput v-model:prefix="prefix" v-model:number="number" :error="codeError ?? undefined" @submit="(text) => load({ code: text })">
      <!-- The field's own submit: the prefix starts inside the field, this ref only follows an
           edit, so building the code here searched "008" without "OP-2026-" (review R16) -->
      <template #append="{ submit: search }">
        <BaseButton variant="secondary" :loading="searching" @click="search">Buscar</BaseButton>
      </template>
    </BaseLotCodeInput>

    <template v-if="lot">
      <div data-part="lot-card" class="flex flex-col gap-1 rounded-xl border border-border p-4">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <p class="flex flex-wrap items-center gap-2">
            <span class="font-semibold text-text">{{ lot.item.name }}</span>
            <span class="font-mono text-xs font-bold text-primary">{{ lot.code }}</span>
            <LotStatusBadge :status="lot.status" />
          </p>
          <span class="text-xs text-text-muted">{{ lot.item.category_name }}</span>
        </div>
        <p class="text-xs text-text-body">
          Validade <strong class="text-text">{{ shortDateTime(lot.expires_at) }}</strong> · {{ lot.conservation_mode.name }}
          ({{ lot.conservation_mode.temperature_range }}) · {{ storedNote }}
        </p>
      </div>

      <BaseAlert v-if="lotError" data-part="lot-error" tone="danger" live>{{ lotError }}</BaseAlert>
      <BaseAlert v-if="expired" data-part="expired-lot" tone="danger">
        Lote vencido não pode ser separado. Descarte o saldo em Lotes e Validade.
      </BaseAlert>

      <template v-if="portioned">
        <section class="flex flex-col gap-3" aria-labelledby="portions-title">
          <div class="flex flex-wrap items-baseline justify-between gap-2">
            <h3 id="portions-title" class="text-xs font-semibold tracking-wider text-text-body uppercase">Porções para separar</h3>
            <span v-if="!expired" class="text-xs text-text-muted">Toque para marcar ou use um atalho</span>
          </div>
          <PortionChips v-model="chosen" :portions="lot.portions" :unit="unit" :blocked="expired ? 'Lote vencido' : undefined" />
          <div v-if="shortcuts.length > 0 && !expired" class="flex flex-wrap items-center gap-2">
            <span class="text-xs text-text-muted">Atalhos</span>
            <BaseButton
              v-for="shortcut in shortcuts"
              :key="shortcut.label"
              variant="secondary"
              size="sm"
              :aria-pressed="chosen.length === shortcut.count"
              :class="chosen.length === shortcut.count && 'border-primary! bg-primary-soft! text-primary!'"
              @click="useShortcut(shortcut.count)"
            >
              {{ shortcut.label }}
            </BaseButton>
          </div>
        </section>
        <!-- One fact per line (production review R18): what leaves, which portions, what stays -->
        <dl v-if="chosenPortions.length > 0" data-part="separate-summary" class="flex flex-col gap-2 rounded-xl border border-border bg-surface-muted p-4">
          <div class="flex flex-wrap items-baseline justify-between gap-x-3">
            <dt class="text-sm font-semibold text-text">{{ actionLabel }}</dt>
            <dd class="text-sm font-bold text-text tabular-nums">{{ show(chosenTotal) }}</dd>
          </div>
          <dd data-part="separate-portions" class="text-xs text-text-body">{{ joinLabels(chosenPortions.map((portion) => short(portion.label))) }}</dd>
          <div data-part="separate-kept" class="border-t border-divider pt-2 text-xs text-text-muted">
            <template v-if="keptPortions.length > 0">
              <dt class="inline">Ficam guardados</dt>
              {{ ' ' }}
              <dd class="inline">
                <strong class="font-semibold text-text-body tabular-nums">{{ show(keptTotal) }}</strong> ·
                {{ joinLabels(keptPortions.map((portion) => short(portion.label))) }}
              </dd>
            </template>
            <dd v-else>Não fica nada guardado deste lote.</dd>
          </div>
        </dl>
      </template>

      <template v-else-if="!expired">
        <BaseField label="Quantidade" :hint="`Guardado ${show(lot.stored_quantity)}`" :error="quantityError ?? undefined">
          <BaseDecimalInput v-model="quantity" :places="3" :suffix="UNIT_LABELS[unit]" name="lotQuantity" />
        </BaseField>
        <div v-if="qtyShortcuts.length > 0" class="flex flex-wrap items-center gap-2">
          <span class="text-xs text-text-muted">Atalhos</span>
          <BaseButton v-for="shortcut in qtyShortcuts" :key="shortcut.label" variant="secondary" size="sm" @click="quantity = shortcut.quantity">
            {{ shortcut.label }}
          </BaseButton>
        </div>
      </template>
    </template>

    <p class="text-xs text-text-muted">
      Separar não muda o saldo do estoque: o insumo passa de guardado para separado e só as produções podem usá-lo. Vencido não pode
      ser separado.
    </p>
  </div>
</template>
