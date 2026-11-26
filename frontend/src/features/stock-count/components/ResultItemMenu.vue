<script setup lang="ts">
import { EllipsisVertical, History, RefreshCw, Trash2 } from '@lucide/vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import type { ResultItem } from '../types'

const { item } = defineProps<{ item: Pick<ResultItem, 'recount_count' | 'item'> }>()
const emit = defineEmits<{ recount: []; rounds: []; exclude: [] }>()
</script>

<template>
  <!-- Only the admin reaches the review: the menu is his -->
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações de ${item.item.name}`" data-part="item-menu" />
    </template>
    <BaseDropdownMenuItem :icon="RefreshCw" @select="emit('recount')">Pedir recontagem</BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="item.recount_count > 0" :icon="History" @select="emit('rounds')">Ver rodadas anteriores</BaseDropdownMenuItem>
    <BaseDropdownMenuItem :icon="Trash2" @select="emit('exclude')">Excluir item</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
