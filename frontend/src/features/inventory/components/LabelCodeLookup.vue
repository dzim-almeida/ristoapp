<script setup lang="ts">
// "Digitar código" in the app (A04, Inventory 32 §11.9 and D4): the lot code, then the portion at hand.
import { Search } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseButton, BaseLotCodeInput } from '@/shared/components'

import type { LotByCode } from '../types'
import { formatQuantity } from '../utils'
import LabelLotCard from './LabelLotCard.vue'

const {
  lot,
  error = null,
  disabled = false,
  device = false,
  included = [],
} = defineProps<{
  lot: LotByCode | null
  error?: string | null
  disabled?: boolean
  /** The shared device (Operational 10 §11.4): the portion goes into the list, nothing is written. */
  device?: boolean
  /** Device: the portions of this lot already in the list, marked "lida agora" (F7). */
  included?: number[]
}>()

const emit = defineEmits<{ find: [code: string]; read: [lotId: string, portionNumber: number] }>()

// On the device the portion goes into the list: the choice clears, the grid marks it (F7)
function readChosen(lotId: string, portionNumber: number): void {
  emit('read', lotId, portionNumber)
  if (device) chosen.value = null
}

const prefix = ref(`OP-${new Date().getFullYear()}-`)
const number = ref('')
const chosen = ref<number | null>(null)

type Portion = LotByCode['portions'][number]

watch(
  () => lot,
  (current) => {
    chosen.value = null
    // A whole lot has one label: the last portion that was not replaced (Inventory 30 §6.6)
    if (current?.portioning === 'whole') {
      const label = [...current.portions].reverse().find((portion) => portion.status !== 'replaced')
      if (label) emit('read', current.id, label.number)
    }
  },
)

const portions = computed(() => (lot?.portioning === 'portions' ? lot.portions : []))
const stored = computed(() => portions.value.filter((portion) => portion.status === 'stored').length)
const portionQuantity = computed(() => portions.value.find((portion) => portion.quantity)?.quantity ?? null)
const selected = computed(() => portions.value.find((portion) => portion.number === chosen.value) ?? null)

const blocked = (portion: Portion) => portion.status === 'replaced' || portion.status === 'label_pending'
const reason = (portion: Portion) =>
  portion.status === 'replaced' ? 'Etiqueta trocada.' : portion.status === 'label_pending' ? 'Etiqueta sem impressão confirmada.' : undefined
const show = (quantity: string | null) => (quantity && lot ? formatQuantity(quantity, lot.item.unit) : '')

const action = computed(() => {
  const portion = selected.value
  if (!portion) return null
  if (portion.status === 'used') return `Ver a porção ${portion.number}`
  return `${device ? 'Incluir' : 'Usar'} a porção ${portion.number} · ${show(portion.quantity)}`
})

function find(code: string): void {
  emit('find', code)
}
</script>

<template>
  <div data-part="code-lookup" class="flex flex-col gap-4">
    <BaseLotCodeInput v-model:prefix="prefix" v-model:number="number" :error="error ?? undefined" :disabled="disabled" @submit="find">
      <template #append="{ submit }">
        <BaseButton variant="secondary" :leading-icon="Search" :disabled="disabled" @click="submit">Buscar</BaseButton>
      </template>
    </BaseLotCodeInput>

    <template v-if="lot && lot.portioning === 'portions'">
      <LabelLotCard
        :item-name="lot.item.name"
        :code="lot.code"
        :status="lot.status"
        :expires-at="lot.expires_at"
        :conservation="`${lot.conservation_mode.name} (${lot.conservation_mode.temperature_range})`"
      >
        <p data-part="stored-count" class="text-xs text-text-body">
          {{ stored }} de {{ portions.length }} porções<template v-if="portionQuantity"> de {{ show(portionQuantity) }}</template>
        </p>
      </LabelLotCard>

      <fieldset class="flex flex-col gap-2">
        <legend class="mb-2 text-sm font-semibold text-text">Qual porção está na mão?</legend>
        <div role="radiogroup" aria-label="Porções do lote" class="grid grid-cols-4 gap-2 sm:grid-cols-5">
          <button
            v-for="portion in portions"
            :key="portion.number"
            type="button"
            role="radio"
            data-part="portion"
            :data-status="portion.status"
            :aria-checked="chosen === portion.number"
            :disabled="disabled || blocked(portion)"
            :title="reason(portion)"
            :class="[
              'flex flex-col items-center rounded-lg border px-2 py-2 text-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-50',
              chosen === portion.number ? 'border-primary bg-primary-soft text-primary' : 'border-border text-text',
              portion.status === 'used' && chosen !== portion.number && 'bg-surface-muted text-text-muted',
            ]"
            @click="chosen = portion.number"
          >
            <span class="font-semibold">{{ portion.number }}</span>
            <span class="text-2xs">{{ included.includes(portion.number) ? 'lida agora' : portion.status === 'used' ? 'usada' : show(portion.quantity) }}</span>
          </button>
        </div>
        <p class="text-xs text-text-muted">O número da porção está impresso na etiqueta, acima do QR. Tocar numa porção usada oferece devolver.</p>
      </fieldset>

      <BaseButton v-if="selected && action" :disabled="disabled" @click="readChosen(lot.id, selected.number)">{{ action }}</BaseButton>
    </template>
  </div>
</template>
