<script setup lang="ts">
import { ChevronLeft, ChevronRight } from '@lucide/vue'
import { PaginationEllipsis, PaginationList, PaginationListItem, PaginationRoot } from 'reka-ui'
import { computed } from 'vue'

import BaseIconButton from '../BaseIconButton/BaseIconButton.vue'

const { pageSize, total, label = 'Paginação' } = defineProps<{
  /** Items per page. */
  pageSize: number
  /** Total of items (meta.total_items of CORE-01). */
  total: number
  /** Name of the <nav>. */
  label?: string
}>()

const page = defineModel<number>('page', { default: 1 })

const pageCount = computed(() => Math.ceil(total / pageSize))

// Previous and next stay focusable at the ends (aria-disabled), like every
// BaseIconButton: reka-ui's own buttons would use the native disabled
function go(target: number): void {
  if (target >= 1 && target <= pageCount.value) page.value = target
}
</script>

<template>
  <nav v-if="pageCount > 1" :aria-label="label" class="flex items-center justify-between gap-4">
    <!-- With a single page (or none) there is nothing to navigate -->
    <p data-part="summary" class="text-sm text-text-muted" aria-live="polite">
      Página {{ page }} de {{ pageCount }}
    </p>

    <PaginationRoot v-model:page="page" :total="total" :items-per-page="pageSize" :sibling-count="1" show-edges>
      <PaginationList v-slot="{ items }" class="flex items-center gap-1">
        <BaseIconButton
          :icon="ChevronLeft"
          label="Página anterior"
          :disabled="page <= 1"
          @click="go(page - 1)"
        />
        <!-- On the phone, the "Página 2 de 12" text replaces the numbers -->
        <div data-part="pages" class="hidden items-center gap-1 sm:flex">
          <template v-for="(item, index) in items" :key="index">
            <PaginationListItem
              v-if="item.type === 'page'"
              :value="item.value"
              :class="[
                'inline-flex size-11 items-center justify-center rounded-xl text-sm font-medium tabular-nums transition-colors',
                'focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none motion-reduce:transition-none',
                item.value === page ? 'bg-primary text-white' : 'text-text-body hover:bg-surface-subtle',
              ]"
            >
              {{ item.value }}
            </PaginationListItem>
            <PaginationEllipsis v-else :index="index" class="inline-flex size-11 items-center justify-center text-text-muted">
              …
            </PaginationEllipsis>
          </template>
        </div>
        <BaseIconButton
          :icon="ChevronRight"
          label="Próxima página"
          :disabled="page >= pageCount"
          @click="go(page + 1)"
        />
      </PaginationList>
    </PaginationRoot>
  </nav>
</template>
