<script setup lang="ts">
// The parts of one item in the measure mode (Stock-Count 70 §6.1): "3 × Caixa" and "2 un", to change or remove.
import { Pencil, Trash2 } from '@lucide/vue'

import { BaseButton, BaseDialog, BaseIconButton } from '@/shared/components'

const { itemName, parts, total } = defineProps<{
  itemName: string
  /** The text of each part, in order; blank while it is being typed. */
  parts: string[]
  total: string | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ edit: [index: number]; remove: [index: number] }>()

function edit(index: number): void {
  open.value = false
  emit('edit', index)
}
</script>

<template>
  <BaseDialog v-model:open="open" title="Quantidades somadas" :description="itemName" size="sm">
    <ul class="divide-y divide-border overflow-hidden rounded-xl border border-border">
      <li v-for="(text, index) in parts" :key="index" data-part="part" class="flex items-center gap-1 py-1 pr-1 pl-4">
        <span class="min-w-0 flex-1 text-sm font-semibold break-words text-text">{{ text || 'Sem valor' }}</span>
        <BaseIconButton :icon="Pencil" :label="`Alterar ${text || 'quantidade sem valor'}`" :tooltip="false" @click="edit(index)" />
        <BaseIconButton
          :icon="Trash2"
          :label="`Remover ${text || 'quantidade sem valor'}`"
          :tooltip="false"
          :disabled="parts.length < 2"
          @click="emit('remove', index)"
        />
      </li>
    </ul>
    <p v-if="total !== null" data-part="parts-total" class="flex justify-between text-sm text-text-body">
      Total<span class="font-bold text-text">{{ total }}</span>
    </p>
    <template #footer>
      <BaseButton @click="open = false">Pronto</BaseButton>
    </template>
  </BaseDialog>
</template>
