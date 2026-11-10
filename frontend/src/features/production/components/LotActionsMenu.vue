<script setup lang="ts">
import { Ellipsis, Eye, Trash2 } from '@lucide/vue'
import { computed } from 'vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'
import { compareDecimal } from '@/shared/utils/decimal'

import { LOT_ROUTE_NAME } from '../route'
import type { LotListItem } from '../types'

const { lot } = defineProps<{ lot: Pick<LotListItem, 'id' | 'code' | 'status' | 'balance'> }>()

const emit = defineEmits<{ discard: [] }>()

// Only an expired lot with balance is discarded (decision 69): the loss "Validade vencida"
const discardable = computed(() => lot.status === 'expired' && compareDecimal(lot.balance, '0') > 0)
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="Ellipsis" :label="`Ações para o lote ${lot.code}`" />
    </template>

    <BaseDropdownMenuItem :icon="Eye" :to="{ name: LOT_ROUTE_NAME, params: { lotId: lot.id } }">Ver detalhes</BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="discardable" :icon="Trash2" @select="emit('discard')">Descartar lote</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
