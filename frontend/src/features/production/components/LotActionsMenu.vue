<script setup lang="ts">
import { Ellipsis, Eye, Flame, Lock, Trash2 } from '@lucide/vue'
import { computed } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import { LOT_ROUTE_NAME } from '../route'
import type { AnyLotListItem } from '../types'
import { lotHasStock } from '../utils'
import { useProductionApi } from '../composables/useProductionApi'

// On the device the protected actions show a padlock: they ask for the PIN (Production 19)
const { routeName, device } = useProductionApi()
const { lot } = defineProps<{ lot: AnyLotListItem }>()

const emit = defineEmits<{ loss: []; discard: [] }>()
// Registrar perda and Descartar vencido are writes: the app's cook only consults (decision 159)
const auth = useAuthStore()
const canWrite = computed(() => device || auth.hasRole('admin', 'stockist'))

// "Registrar perda" of a lot not expired with stock (Production 23 D1, decision 162); "Descartar
// vencido" of an expired one with stock (decision 163). Never both on the same lot
const lossable = computed(() => canWrite.value && lot.status !== 'expired' && lotHasStock(lot))
const discardable = computed(() => canWrite.value && lot.status === 'expired' && lotHasStock(lot))
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="Ellipsis" :label="`Ações para o lote ${lot.code}`" />
    </template>

    <BaseDropdownMenuItem :icon="Eye" :to="{ name: routeName(LOT_ROUTE_NAME), params: { lotId: lot.id } }">Ver detalhes</BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="lossable" :icon="Flame" text-value="Registrar perda" @select="emit('loss')">
      Registrar perda
      <template v-if="device" #trailing>
        <Lock data-part="pin-lock" class="size-4 shrink-0 text-text-muted" aria-hidden="true" />
        <span class="sr-only">(pede PIN)</span>
      </template>
    </BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="discardable" :icon="Trash2" text-value="Descartar vencido" @select="emit('discard')">
      Descartar vencido
      <template v-if="device" #trailing>
        <Lock data-part="pin-lock" class="size-4 shrink-0 text-text-muted" aria-hidden="true" />
        <span class="sr-only">(pede PIN)</span>
      </template>
    </BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
