<script setup lang="ts">
import { computed } from 'vue'

import { BaseCard } from '@/shared/components'

import { PURCHASE_LIST_ITEMS_MAX } from '../schemas/purchase-list.schema'
import type { PurchaseItemOption, PurchaseListItem } from '../types'
import PurchaseItemSearchField from './PurchaseItemSearchField.vue'
import PurchaseListItemsTable from './PurchaseListItemsTable.vue'

const { items, pendingItemIds = [], errors = {} } = defineProps<{
  items: PurchaseListItem[]
  pendingItemIds?: string[]
  /** `items` (the list) and `items.{itemId}` (one row). */
  errors?: Record<string, string>
}>()

const emit = defineEmits<{ select: [option: PurchaseItemOption]; remove: [itemId: string] }>()

const atLimit = computed(() => items.length >= PURCHASE_LIST_ITEMS_MAX)
const rowErrors = computed(() =>
  Object.fromEntries(Object.entries(errors).filter(([path]) => path.startsWith('items.')).map(([path, message]) => [path.slice('items.'.length), message])),
)
</script>

<template>
  <BaseCard data-field="items">
    <PurchaseListItemsTable :items="items" removable :pending-item-ids="pendingItemIds" :errors="rowErrors" @remove="emit('remove', $event)">
      <template #toolbar>
        <div class="flex flex-col gap-2">
          <PurchaseItemSearchField
            :existing-keys="items.map((each) => each.item.id)"
            :disabled="atLimit"
            :disabled-hint="atLimit ? 'Limite de 100 insumos por lista.' : null"
            placeholder="Buscar insumo por nome para adicionar à lista"
            already-label="Já na lista"
            @select="emit('select', $event)"
          />
          <p v-if="errors.items" class="text-sm text-danger-text" role="alert">{{ errors.items }}</p>
        </div>
      </template>
    </PurchaseListItemsTable>
  </BaseCard>
</template>
