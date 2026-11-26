<script setup lang="ts">
import { EllipsisVertical } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseTooltip } from '@/shared/components'

import { MOVEMENTS_ROUTE_NAME } from '../constants'
import type { ResultItem } from '../types'
import { adjustmentLink } from '../utils'

const { item, code, completed } = defineProps<{
  item: Pick<ResultItem, 'item' | 'difference'>
  /** "CT-0031": the reason of the adjustment. */
  code: string
  /** Only a completed count is adjusted (decision 14). */
  completed: boolean
}>()

const router = useRouter()
// D3: a link to a route that is not registered would throw
const query = computed(() => (completed && router.hasRoute(MOVEMENTS_ROUTE_NAME) ? adjustmentLink(item, code) : null))
const HINT = 'Ajustar estoque: um clique abre Movimentações com o insumo, a direção, a quantidade e o motivo "Contagem {código}" preenchidos.'
</script>

<template>
  <!-- Nothing is sent by this click: the movements panel opens filled and the person confirms there (D2) -->
  <BaseTooltip v-if="query" :text="HINT.replace('{código}', code)">
    <RouterLink
      data-part="adjust-stock"
      :to="{ name: MOVEMENTS_ROUTE_NAME, query }"
      :aria-label="`Ajustar estoque de ${item.item.name}`"
      class="inline-flex size-9 items-center justify-center rounded-lg text-text-muted transition-colors hover:bg-surface-muted hover:text-text focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      <EllipsisVertical class="size-5" aria-hidden="true" />
    </RouterLink>
  </BaseTooltip>
</template>
