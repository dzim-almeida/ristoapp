<script setup lang="ts">
import { ArrowLeftRight, EllipsisVertical, History, RefreshCw, Tag, Trash2 } from '@lucide/vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import type { ResultItem } from '../types'

const { item, mode = 'review' } = defineProps<{
  item: Pick<ResultItem, 'recount_count' | 'item'>
  /** The review acts on the item; the result only reads (F13; Stock-Count 20 §9.5). */
  mode?: 'review' | 'result'
}>()
const emit = defineEmits<{ recount: []; rounds: []; exclude: []; movements: []; labels: [] }>()
</script>

<template>
  <!-- Only the admin reaches the review and the menu of the result -->
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações de ${item.item.name}`" data-part="item-menu" />
    </template>
    <template v-if="mode === 'review'">
      <BaseDropdownMenuItem :icon="RefreshCw" @select="emit('recount')">Pedir recontagem</BaseDropdownMenuItem>
      <BaseDropdownMenuItem v-if="item.recount_count > 0" :icon="History" @select="emit('rounds')">Ver rodadas anteriores</BaseDropdownMenuItem>
      <BaseDropdownMenuItem :icon="Trash2" @select="emit('exclude')">Excluir item</BaseDropdownMenuItem>
    </template>
    <template v-else>
      <BaseDropdownMenuItem :icon="History" @select="emit('rounds')">Ver rodadas</BaseDropdownMenuItem>
      <BaseDropdownMenuItem :icon="ArrowLeftRight" @select="emit('movements')">Ver movimentações</BaseDropdownMenuItem>
      <BaseDropdownMenuItem v-if="item.item.kind === 'semi_prepared'" :icon="Tag" @select="emit('labels')">Ver etiquetas</BaseDropdownMenuItem>
    </template>
  </BaseDropdownMenu>
</template>
