<script setup lang="ts">
import { History } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseButton, BasePagination, BaseSectionHeader, BaseSkeleton } from '@/shared/components'

import { HISTORY_PAGE_SIZE } from '../constants'
import { describeHistoryEntry, historyBaseUnits } from '../history'
import type { HistoryContext, HistoryEntry, PaginationMeta } from '../types'
import { formatDateTime } from '../utils'

const { entries, meta, context, loading = false, error = null } = defineProps<{
  entries: HistoryEntry[]
  meta: PaginationMeta | null
  context: HistoryContext
  /** First load: skeleton lines. */
  loading?: boolean
  error?: string | null
}>()

const page = defineModel<number>('page', { required: true })
const emit = defineEmits<{ retry: [] }>()

const lines = computed(() => {
  const bases = historyBaseUnits(entries, context.baseUnit)
  return entries.map((entry) => ({
    entry,
    text: describeHistoryEntry(entry, { ...context, baseUnit: bases.get(entry.id) ?? context.baseUnit }),
  }))
})
</script>

<template>
  <section class="flex flex-col gap-5" aria-labelledby="item-history-title">
    <BaseSectionHeader
      id="item-history-title"
      title="Histórico de alterações"
      description="Quem mudou o quê no insumo e nas embalagens, do mais recente para o mais antigo."
      :icon="History"
    />

    <div v-if="error" class="flex flex-col items-start gap-3">
      <BaseAlert tone="danger">{{ error }}</BaseAlert>
      <BaseButton variant="secondary" size="sm" @click="emit('retry')">Tentar novamente</BaseButton>
    </div>
    <div v-else-if="loading" class="flex flex-col gap-3">
      <BaseSkeleton v-for="index in 3" :key="index" width="w-full" height="h-14" />
    </div>
    <p v-else-if="lines.length === 0" class="text-sm text-text-muted">Nenhuma alteração registrada.</p>
    <ol v-else class="flex flex-col divide-y divide-divider rounded-xl border border-border">
      <li v-for="{ entry, text } in lines" :key="entry.id" data-part="history-entry" class="flex flex-col gap-1 px-4 py-3">
        <p class="text-xs text-text-muted">
          <time :datetime="entry.created_at">{{ formatDateTime(entry.created_at) }}</time>
          · {{ entry.actor_name }}
        </p>
        <p class="text-sm font-semibold text-text">{{ text.title }}</p>
        <ul v-if="text.details.length" class="flex flex-col gap-0.5 text-sm text-text-body">
          <li v-for="detail in text.details" :key="detail">{{ detail }}</li>
        </ul>
      </li>
    </ol>

    <BasePagination
      v-if="meta && meta.total_pages > 1"
      v-model:page="page"
      :page-size="HISTORY_PAGE_SIZE"
      :total="meta.total_items"
      label="Paginação do histórico"
    />
  </section>
</template>
