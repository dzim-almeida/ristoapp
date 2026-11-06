<script setup lang="ts">
import { Info } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDecimalInput, BaseField, BaseSelect, type SelectOption } from '@/shared/components'
import { compareDecimal } from '@/shared/utils/decimal'

import { useSeparate, useUnlottedItems } from '../composables/useSeparate'
import { UNIT_LABELS } from '../constants'
import { formatQuantity, quantityShortcuts } from '../utils'

const { active, itemId = null } = defineProps<{
  active: boolean
  /** The item of an order (Production 10 preset). */
  itemId?: string | null
}>()

const emit = defineEmits<{
  done: [message: string]
  action: [action: { label: string; disabled: boolean; loading: boolean }]
}>()

const items = useUnlottedItems(computed(() => active))
const { separate, pending } = useSeparate()

const chosenId = ref<string | null>(itemId)
const quantity = ref<string | null>(null)
const quantityError = ref<string | null>(null)
const error = ref<string | null>(null)

const item = computed(() => items.value.find((candidate) => candidate.id === chosenId.value) ?? null)
const options = computed<SelectOption[]>(() =>
  items.value.map((candidate) => ({ value: candidate.id, label: `${candidate.name} · ${formatQuantity(candidate.unlotted_quantity!, candidate.unit)} sem lote` })),
)
const shortcuts = computed(() => (item.value ? quantityShortcuts(item.value.unlotted_quantity!, item.value.unit) : []))

const ready = computed(() => Boolean(item.value && quantity.value && compareDecimal(quantity.value, '0') > 0))
const actionLabel = computed(() => (item.value && quantity.value ? `Separar ${formatQuantity(quantity.value, item.value.unit)}` : 'Separar'))
watch(
  [actionLabel, ready, pending],
  () => emit('action', { label: actionLabel.value, disabled: !ready.value, loading: pending.value }),
  { immediate: true },
)
watch(chosenId, () => {
  quantity.value = null
  quantityError.value = null
})

async function submit(): Promise<void> {
  if (!item.value || !ready.value) return
  quantityError.value = null
  error.value = null
  if (compareDecimal(quantity.value!, item.value.unlotted_quantity!) > 0) {
    quantityError.value = `Só ${formatQuantity(item.value.unlotted_quantity!, item.value.unit)} guardados sem lote.`
    return
  }
  const outcome = await separate({ item_id: item.value.id, quantity: quantity.value! })
  if ('error' in outcome) {
    if (outcome.error.code === 'INSUFFICIENT_STORED_STOCK') quantityError.value = outcome.error.message
    else error.value = outcome.error.message
    return
  }
  emit('done', `Separado sem lote: ${formatQuantity(quantity.value!, item.value.unit)} de ${item.value.name}.`)
}

defineExpose({ submit })
</script>

<template>
  <div class="flex flex-col gap-5">
    <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
    <BaseField label="Insumo semi-preparado">
      <BaseSelect v-model="chosenId" :options="options" placeholder="Escolha o insumo" />
    </BaseField>
    <p v-if="items.length === 0" class="text-sm text-text-muted">Nenhum insumo tem saldo sem lote.</p>

    <template v-if="item">
      <BaseField
        label="Quantidade"
        :hint="`Sem lote disponível: ${formatQuantity(item.unlotted_quantity!, item.unit)}`"
        :error="quantityError ?? undefined"
      >
        <BaseDecimalInput v-model="quantity" :places="3" :suffix="UNIT_LABELS[item.unit]" name="unlottedQuantity" />
      </BaseField>
      <div v-if="shortcuts.length > 0" class="flex flex-wrap items-center gap-2">
        <span class="text-xs text-text-muted">Atalhos</span>
        <BaseButton v-for="shortcut in shortcuts" :key="shortcut.label" variant="secondary" size="sm" @click="quantity = shortcut.quantity">
          {{ shortcut.label }}
        </BaseButton>
      </div>
    </template>

    <!-- Decision 63: balance from before the lots is separated without a label -->
    <BaseAlert :icon="Info">Saldo de antes dos lotes, sem etiqueta. O lote gerado com ele leva a marca "Origem sem lote".</BaseAlert>
  </div>
</template>
