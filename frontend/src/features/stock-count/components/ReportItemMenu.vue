<script setup lang="ts">
// The menu of a row of the report (G01): the movements of the item, in a new tab (Stock-Count 21 §9.3).
import { ArrowLeftRight, EllipsisVertical } from '@lucide/vue'
import { useRouter } from 'vue-router'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import { MOVEMENTS_ROUTE_NAME } from '../constants'

const { name } = defineProps<{ name: string }>()
const router = useRouter()
const available = router.hasRoute(MOVEMENTS_ROUTE_NAME)

function openMovements(): void {
  const { href } = router.resolve({ name: MOVEMENTS_ROUTE_NAME, query: { busca: name } })
  window.open(href, '_blank', 'noopener')
}
</script>

<template>
  <BaseDropdownMenu v-if="available" align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações de ${name}`" data-part="report-item-menu" />
    </template>
    <BaseDropdownMenuItem :icon="ArrowLeftRight" @select="openMovements">Ver movimentações</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
