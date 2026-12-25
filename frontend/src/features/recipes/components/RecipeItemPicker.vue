<script setup lang="ts">
import { computed, nextTick, onMounted, ref, useTemplateRef } from 'vue'

import { BaseButton, BaseCombobox, BaseField, type ComboboxOption } from '@/shared/components'

import { useItemSearch } from '../composables/useItemSearch'
import type { ItemOption } from '../types'

const { usedItemIds } = defineProps<{
  /** Items already in the composition: offered as such, never added twice (Tech-spec 07 §8.3). */
  usedItemIds: string[]
}>()

const emit = defineEmits<{ pick: [item: ItemOption]; cancel: [] }>()

const search = ref('')
const { items, loading } = useItemSearch(search)
const repeated = ref(false)
const root = useTemplateRef<HTMLElement>('root')

const options = computed<ComboboxOption[]>(() =>
  items.value.map((item) => ({
    value: item.id,
    label: item.name,
    description: usedItemIds.includes(item.id)
      ? 'Já está na composição'
      : item.kind === 'semi_prepared'
        ? 'Produção'
        : (item.category?.name ?? 'Sem categoria'),
  })),
)

function onChoose(option: ComboboxOption | null): void {
  if (!option) return
  const item = items.value.find((candidate) => candidate.id === option.value)
  if (!item) return
  // The combobox has no disabled option: a repeated item is refused here, with the reason
  if (usedItemIds.includes(item.id)) {
    repeated.value = true
    return
  }
  emit('pick', item)
}

onMounted(async () => {
  await nextTick()
  root.value?.querySelector<HTMLInputElement>('input')?.focus()
})
</script>

<template>
  <div ref="root" data-part="item-picker" class="flex flex-col gap-3 sm:flex-row sm:items-end">
    <BaseField
      label="Insumo ou produção"
      :error="repeated ? 'Este insumo já está na composição. Ajuste a quantidade da linha existente.' : undefined"
      class="flex-1"
    >
      <BaseCombobox
        :model-value="null"
        :options="options"
        :search="search"
        :loading="loading"
        placeholder="Buscar insumo ou produção..."
        hint="Digite ao menos 2 letras."
        empty-text="Nenhum insumo encontrado."
        @update:search="
          (term) => {
            search = term
            repeated = false
          }
        "
        @update:model-value="onChoose"
      />
    </BaseField>
    <BaseButton variant="secondary" @click="emit('cancel')">Cancelar</BaseButton>
  </div>
</template>
