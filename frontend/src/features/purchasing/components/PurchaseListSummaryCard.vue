<script setup lang="ts">
import { RouterLink } from 'vue-router'

import { BaseCard } from '@/shared/components'

import { PURCHASE_ROUTE_NAME } from '../route'
import type { PurchaseListDetail } from '../types'
import { formatDate, listLastOrderText } from '../utils'

const { list } = defineProps<{ list: PurchaseListDetail }>()
</script>

<template>
  <BaseCard>
    <dl class="grid gap-6 sm:grid-cols-[2fr_1.2fr_1fr] sm:gap-0 sm:divide-x sm:divide-divider">
      <div class="min-w-0 sm:pr-6">
        <dt class="text-xs font-semibold uppercase tracking-wide text-text-muted">Descrição</dt>
        <dd v-if="list.description" class="mt-1.5 whitespace-pre-line break-words text-sm text-text">{{ list.description }}</dd>
        <dd v-else class="mt-1.5 text-sm text-text-muted">Sem descrição</dd>
      </div>
      <div class="min-w-0 sm:px-6">
        <dt class="text-xs font-semibold uppercase tracking-wide text-text-muted">Última compra</dt>
        <dd v-if="list.last_purchase" class="mt-1.5 text-sm">
          <RouterLink
            :to="{ name: PURCHASE_ROUTE_NAME, params: { purchaseId: list.last_purchase.id } }"
            class="rounded font-semibold text-text hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          >
            {{ list.last_purchase.code }}
          </RouterLink>
          <p class="mt-0.5 text-text-muted">{{ listLastOrderText(list.last_purchase, true) }}</p>
        </dd>
        <dd v-else class="mt-1.5 text-sm text-text-muted">Nenhuma compra feita com esta lista</dd>
      </div>
      <div class="min-w-0 sm:pl-6">
        <dt class="text-xs font-semibold uppercase tracking-wide text-text-muted">Atualizada</dt>
        <dd class="mt-1.5 text-sm text-text">
          {{ formatDate(list.updated_at) }}
          <p class="mt-0.5 text-text-muted">por {{ list.updated_by_name }}</p>
        </dd>
      </div>
    </dl>
  </BaseCard>
</template>
