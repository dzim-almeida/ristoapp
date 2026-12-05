<script setup lang="ts">
// A whole lot (A07, A08; Inventory 32 §11.10): take a quantity from the pot, or give some back.
import { PackageOpen, Undo2 } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseButton, BaseDecimalInput, BaseField, BaseSegmentedControl } from '@/shared/components'

import { quantityPlaces, refusalText, useMoment } from '../label-reading'
import type { LabelInfo, LabelUse } from '../types'
import { UNIT_LABELS } from '../constants'
import { formatQuantity } from '../utils'
import LabelLotCard from './LabelLotCard.vue'

const {
  info,
  error = null,
  disabled = false,
  device = false,
} = defineProps<{
  info: LabelInfo
  /** The message under the quantity field. */
  error?: string | null
  disabled?: boolean
  /** The shared device (Operational 10 §11.4): "Incluir" puts it in the list, nothing is written. */
  device?: boolean
}>()

const tab = defineModel<'take' | 'return'>('tab', { required: true })

const emit = defineEmits<{ take: [quantity: string | null]; giveBack: [use: LabelUse, quantity: string | null]; back: [] }>()

const quantity = ref<string | null>(null)
const returnable = computed(() => info.uses.filter((use) => use.can_return))
const chosenId = ref<string | null>(returnable.value[0]?.id ?? null)
const chosen = computed(() => info.uses.find((use) => use.id === chosenId.value) ?? null)

watch(tab, () => (quantity.value = null))

const options = computed(() => [
  { value: 'take', label: 'Tirar' },
  { value: 'return', label: 'Devolver' },
])
const unit = computed(() => UNIT_LABELS[info.item.unit])
const show = (value: string) => formatQuantity(value, info.item.unit)
const takeLabel = computed(() => {
  if (device) return quantity.value ? `Incluir ${show(quantity.value)}` : 'Incluir'
  return quantity.value ? `Tirar ${show(quantity.value)}` : 'Tirar'
})
const returnLabel = computed(() => {
  if (device) return 'Incluir a devolução'
  return quantity.value ? `Devolver ${show(quantity.value)}` : 'Devolver'
})
const refusal = (use: LabelUse) => {
  const text = refusalText(use.return_refusal ?? '', { returns: use.returns, lotStatus: info.lot_status, device }, 'Esta leitura não pode ser devolvida.')
  return text.title ? `${text.title} ${text.text}` : text.text
}
</script>

<template>
  <div data-part="whole-lot-panel" class="flex flex-col gap-4">
    <LabelLotCard :item-name="info.item.name" :code="info.lot.code" :status="info.lot_status" :expires-at="info.lot.expires_at" />

    <div class="flex items-center gap-2">
      <PackageOpen v-if="tab === 'take'" class="size-4 text-text-muted" aria-hidden="true" />
      <Undo2 v-else class="size-4 text-text-muted" aria-hidden="true" />
      <BaseSegmentedControl v-model="tab" :options="options" legend="Tirar ou devolver" :disabled="disabled || returnable.length === 0" block class="flex-1" />
    </div>

    <template v-if="tab === 'take'">
      <BaseField label="Quanto você está tirando?" :error="error ?? undefined">
        <BaseDecimalInput v-model="quantity" :places="quantityPlaces(info.item.unit)" :suffix="unit" :invalid="!!error" :disabled="disabled" />
      </BaseField>
      <p class="text-xs text-text-muted">A etiqueta continua guardada até o pote acabar. Não existe etiqueta de sobra no lote inteiro.</p>
      <BaseButton :disabled="disabled" @click="emit('take', quantity)">{{ takeLabel }}</BaseButton>
    </template>

    <template v-else>
      <fieldset class="flex flex-col gap-2">
        <legend class="mb-2 text-sm font-semibold text-text">De qual leitura?</legend>
        <label
          v-for="use in info.uses"
          :key="use.id"
          data-part="whole-use"
          :class="['flex items-start gap-3 rounded-lg border border-border px-3 py-2', !use.can_return && 'opacity-60']"
        >
          <input v-model="chosenId" type="radio" name="whole-use" :value="use.id" :disabled="disabled || !use.can_return" class="mt-1" />
          <span class="flex flex-col">
            <span class="text-sm text-text">{{ use.actor_name }} tirou {{ show(use.quantity) }} {{ useMoment(use.used_at) }}</span>
            <span class="text-xs text-text-muted">{{ use.can_return ? `Ainda pode devolver até ${show(use.remaining_quantity)}` : refusal(use) }}</span>
          </span>
        </label>
      </fieldset>
      <BaseField label="Quanto volta para o pote?" :error="error ?? undefined">
        <BaseDecimalInput v-model="quantity" :places="quantityPlaces(info.item.unit)" :suffix="unit" :invalid="!!error" :disabled="disabled" />
      </BaseField>
      <BaseButton :disabled="disabled || !chosen?.can_return" @click="chosen && emit('giveBack', chosen, quantity)">
        {{ returnLabel }}
      </BaseButton>
    </template>

    <BaseButton variant="ghost" class="self-start" :disabled="disabled" @click="emit('back')">Voltar à leitura</BaseButton>
  </div>
</template>
