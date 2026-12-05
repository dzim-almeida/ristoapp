<script setup lang="ts">
// The menu of a line of Minhas movimentações (D10; Inventory 34 §11.4). It only asks: the page opens
// the dialogs (frontend rule §2).
import { EllipsisVertical, Eye, Pencil, Trash2, Undo2 } from '@lucide/vue'
import { computed } from 'vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'
import { isLabelReadingAvailable } from '@/shared/composables/useLabelReading'

import type { MyMovement } from '../types'

export type MyMovementAction = 'lot' | 'return' | 'edit' | 'cancel'

const {
  row,
  disabled = false,
  pinChecksAuthor = false,
} = defineProps<{
  row: MyMovement
  disabled?: boolean
  /** The device: the PIN tells the author of a loss, so it is offered unless refused (Operational 10). */
  pinChecksAuthor?: boolean
}>()

const emit = defineEmits<{ request: [action: MyMovementAction, row: MyMovement] }>()

/** The lot of the line: a production's lot has the order's code. */
const lotCode = computed(() => (row.kind === 'production' ? row.reference_code : row.lot_code))
const isLoss = computed(() => row.kind === 'declared_loss')
// "Devolver" always on a reading: the dialog refuses with the right text (D6)
const canReturn = computed(() => row.kind === 'label_use' && Boolean(row.lot_code && row.label) && isLabelReadingAvailable())
const canEdit = computed(() => (pinChecksAuthor ? row.can_edit !== false : row.can_edit === true))
const hasItems = computed(() => (isLoss.value ? canEdit.value : Boolean(lotCode.value) || canReturn.value))
</script>

<template>
  <BaseDropdownMenu v-if="hasItems" align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações para ${row.item.name}`" :disabled="disabled" />
    </template>
    <template v-if="isLoss">
      <BaseDropdownMenuItem :icon="Pencil" @select="emit('request', 'edit', row)">Corrigir perda</BaseDropdownMenuItem>
      <BaseDropdownMenuItem :icon="Trash2" @select="emit('request', 'cancel', row)">Cancelar a declaração</BaseDropdownMenuItem>
    </template>
    <template v-else>
      <BaseDropdownMenuItem v-if="lotCode" :icon="Eye" @select="emit('request', 'lot', row)">Ver lote</BaseDropdownMenuItem>
      <BaseDropdownMenuItem v-if="canReturn" :icon="Undo2" @select="emit('request', 'return', row)">Devolver</BaseDropdownMenuItem>
    </template>
  </BaseDropdownMenu>
</template>
