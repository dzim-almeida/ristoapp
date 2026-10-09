<script setup lang="ts">
import { useRouter } from 'vue-router'

import { BaseAlert, BaseLink } from '@/shared/components'

import { ITEM_DETAIL_ROUTE_NAME } from '../route'
import type { SimilarItem } from '../types'

const { similar } = defineProps<{
  /** Similar names, not identical (the identical one is an error of the field). */
  similar: SimilarItem[]
}>()

const router = useRouter()

// A new tab keeps the form being filled (Inventory 08 D9)
const detailHref = (item: SimilarItem) => router.resolve({ name: ITEM_DETAIL_ROUTE_NAME, params: { itemId: item.id } }).href
</script>

<template>
  <!-- Announced once per change; linked to the name field by aria-describedby -->
  <div aria-live="polite">
    <BaseAlert v-if="similar.length" tone="neutral">
      <p>Encontramos insumos com nome parecido:</p>
      <ul class="mt-1 list-disc pl-5">
        <li v-for="item in similar" :key="item.id">
          {{ item.name }}<template v-if="!item.is_active"> (inativo)</template>
          · <BaseLink :href="detailHref(item)" external variant="inline" size="sm">Ver insumo</BaseLink>
        </li>
      </ul>
    </BaseAlert>
  </div>
</template>
