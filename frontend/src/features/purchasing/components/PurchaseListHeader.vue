<script setup lang="ts">
import { ArrowLeft, Pencil, Repeat, ShoppingCart } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseBadge, BaseButton } from '@/shared/components'

import { PURCHASE_LIST_STATUS_BADGES } from '../constants'
import { PURCHASE_LIST_EDIT_ROUTE_NAME, PURCHASE_LISTS_ROUTE_NAME, PURCHASE_NEW_ROUTE_NAME } from '../route'
import type { PurchaseListDetail } from '../types'
import { canMakePurchase, frequencyText, nextDatesText } from '../utils'

const { list } = defineProps<{ list: PurchaseListDetail }>()

const status = computed(() => PURCHASE_LIST_STATUS_BADGES[list.status])
// An inactive list has no dates: the badge already says why (the server sends `next_dates: []`)
const nextDates = computed(() => nextDatesText(list))
const canBuy = computed(() => canMakePurchase(list))
</script>

<template>
  <header class="flex flex-col gap-4 border-b border-border/80 pb-5">
    <div>
      <RouterLink v-slot="{ navigate }" :to="{ name: PURCHASE_LISTS_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Listas de compra</BaseButton>
      </RouterLink>
    </div>
    <div class="flex flex-wrap items-start justify-between gap-4">
      <div class="min-w-0 flex-1 basis-80">
        <div class="flex flex-wrap items-center gap-3">
          <h1 id="purchase-list-title" class="min-w-0 break-words text-2xl font-bold tracking-tight text-text">{{ list.name }}</h1>
          <BaseBadge :tone="status.tone" dot>{{ status.label }}</BaseBadge>
        </div>
        <p class="mt-2 flex flex-wrap items-center gap-x-1.5 text-sm text-text-muted">
          <Repeat class="size-4 shrink-0" aria-hidden="true" />
          <span>{{ frequencyText(list) }}</span>
          <span v-if="nextDates">· Próxima compra: {{ nextDates }}</span>
        </p>
      </div>
      <div data-part="header-actions" class="flex w-full flex-col items-stretch gap-2 sm:w-auto sm:items-end">
        <div class="flex flex-wrap gap-3">
          <RouterLink v-slot="{ navigate }" :to="{ name: PURCHASE_LIST_EDIT_ROUTE_NAME, params: { listId: list.id } }" custom>
            <BaseButton variant="secondary" :leading-icon="Pencil" class="w-full sm:w-auto" @click="navigate">Editar lista</BaseButton>
          </RouterLink>
          <RouterLink v-slot="{ navigate }" :to="{ name: PURCHASE_NEW_ROUTE_NAME, query: { lista: list.id } }" custom>
            <BaseButton :leading-icon="ShoppingCart" :disabled="!canBuy" class="w-full sm:w-auto" @click="navigate">Fazer compra</BaseButton>
          </RouterLink>
        </div>
        <p v-if="!canBuy" class="text-xs text-text-muted" data-part="make-purchase-hint">Todos os insumos desta lista estão inativos.</p>
      </div>
    </div>
  </header>
</template>
