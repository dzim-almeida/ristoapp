<script setup lang="ts">
import { Ellipsis, Eye, Lock, Trash2 } from '@lucide/vue'
import { computed } from 'vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'
import { compareDecimal } from '@/shared/utils/decimal'

import { LOT_ROUTE_NAME } from '../route'
import type { LotListItem } from '../types'
import { useProductionApi } from '../composables/useProductionApi'

// On the device the discard shows a padlock: it asks for the PIN (Production 19)
const { routeName, device } = useProductionApi()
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

    <BaseDropdownMenuItem :icon="Eye" :to="{ name: routeName(LOT_ROUTE_NAME), params: { lotId: lot.id } }">Ver detalhes</BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="discardable" :icon="Trash2" text-value="Descartar lote" @select="emit('discard')">
      Descartar lote
      <template v-if="device" #trailing>
        <Lock data-part="pin-lock" class="size-4 shrink-0 text-text-muted" aria-hidden="true" />
        <span class="sr-only">(pede PIN)</span>
      </template>
    </BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
