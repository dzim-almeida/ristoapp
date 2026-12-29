<script setup lang="ts">
import { ChartColumn, EllipsisVertical, Eye, Trash2, Truck, X } from '@lucide/vue'
import type { Component } from 'vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseDropdownMenuSeparator, BaseIconButton } from '@/shared/components'

import { PURCHASE_ROW_ACTION_LABELS } from '../constants'
import { PURCHASE_ROUTE_NAME } from '../route'
import type { PurchaseListEntry, PurchaseRowAction } from '../types'
import { rowActions } from '../utils'

const { purchase, disabled = false } = defineProps<{
  purchase: PurchaseListEntry
  /** A discard or a cancel is going on: the menu waits. */
  disabled?: boolean
}>()

const emit = defineEmits<{ discard: [purchase: PurchaseListEntry]; cancel: [purchase: PurchaseListEntry] }>()

const ICONS: Record<PurchaseRowAction, Component> = { open: Eye, receive: Truck, analysis: ChartColumn, discard: Trash2, cancel: X }
const params = { purchaseId: purchase.id }
/** "Receber entrega" opens the purchase, where the receiving already is (Purchasing 08); the analysis is a view of it (Purchasing 19). */
const destination = (action: PurchaseRowAction) => ({
  name: PURCHASE_ROUTE_NAME,
  params,
  ...(action === 'analysis' ? { query: { vista: 'analise' } } : {}),
})
const isLink = (action: PurchaseRowAction) => action === 'open' || action === 'receive' || action === 'analysis'
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações da compra ${purchase.code}`" :disabled="disabled" />
    </template>
    <template v-for="item in rowActions(purchase)" :key="item.action">
      <BaseDropdownMenuSeparator v-if="item.action === 'discard' || item.action === 'cancel'" />
      <BaseDropdownMenuItem v-if="isLink(item.action)" :icon="ICONS[item.action]" :to="destination(item.action)">
        {{ PURCHASE_ROW_ACTION_LABELS[item.action] }}
      </BaseDropdownMenuItem>
      <BaseDropdownMenuItem
        v-else
        :icon="ICONS[item.action]"
        :disabled="item.disabled"
        @select="item.action === 'discard' ? emit('discard', purchase) : emit('cancel', purchase)"
      >
        {{ PURCHASE_ROW_ACTION_LABELS[item.action] }}
        <span v-if="item.hint" class="mt-0.5 block text-xs whitespace-normal text-text-muted" data-part="hint">{{ item.hint }}</span>
      </BaseDropdownMenuItem>
    </template>
  </BaseDropdownMenu>
</template>
