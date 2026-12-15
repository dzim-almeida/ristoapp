<script setup lang="ts">
import { ArrowLeftRight, EllipsisVertical, History, RefreshCw, Tag, Trash2 } from '@lucide/vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import type { ResultItem } from '../types'

const { item, mode = 'review', canExclude = true, recountMarked = false } = defineProps<{
  item: Pick<ResultItem, 'recount_count' | 'item'>
  /** The review acts on the item; the result only reads (F13; Stock-Count 20 §9.5). */
  mode?: 'review' | 'result'
  /** False for the last item of the count: nothing would be left to validate (pending item 13). */
  canExclude?: boolean
  /** The item is marked for the recount asked together at the end: the entry takes it off (pending item 16). */
  recountMarked?: boolean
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
      <BaseDropdownMenuItem :icon="RefreshCw" data-part="recount-item" @select="emit('recount')">
        {{ recountMarked ? 'Tirar da recontagem' : 'Marcar para recontagem' }}
      </BaseDropdownMenuItem>
      <BaseDropdownMenuItem v-if="item.recount_count > 0" :icon="History" @select="emit('rounds')">Ver rodadas anteriores</BaseDropdownMenuItem>
      <BaseDropdownMenuItem :icon="Trash2" :disabled="!canExclude" data-part="exclude-item" @select="emit('exclude')">
        {{ canExclude ? 'Excluir item' : 'Excluir item (último da contagem)' }}
      </BaseDropdownMenuItem>
    </template>
    <template v-else>
      <BaseDropdownMenuItem :icon="History" @select="emit('rounds')">Ver rodadas</BaseDropdownMenuItem>
      <BaseDropdownMenuItem :icon="ArrowLeftRight" @select="emit('movements')">Ver movimentações</BaseDropdownMenuItem>
      <BaseDropdownMenuItem v-if="item.item.kind === 'semi_prepared'" :icon="Tag" @select="emit('labels')">Ver etiquetas</BaseDropdownMenuItem>
    </template>
  </BaseDropdownMenu>
</template>
