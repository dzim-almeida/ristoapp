<script setup lang="ts">
// "Ver etiquetas" of the result (F13; Stock-Count 20 §9.5): the labels of a semi-prepared item, read only.
import { RefreshCw, Tag } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseButton, BaseDrawer, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import { useItemLabels } from '../composables/useItemLabels'
import type { ResultItem } from '../types'
import { formatDate, instantTime, quantityText } from '../utils'

const { executionId, item } = defineProps<{
  executionId: string
  /** Kept while the drawer closes. */
  item: ResultItem | null
}>()

const open = defineModel<boolean>('open', { default: false })

const { labels } = useItemLabels(
  computed(() => executionId),
  computed(() => item?.id ?? ''),
  computed(() => open.value && item !== null),
)
const rows = computed(() => labels.data.value ?? [])
const readText = (readAt: string, name: string | null) => `${name ? `${name}, ` : ''}${formatDate(readAt).slice(0, 5)} às ${instantTime(readAt)}`
</script>

<template>
  <BaseDrawer v-model:open="open" :title="item ? `Etiquetas de ${item.item.name}` : 'Etiquetas'" description="As etiquetas lidas nesta contagem." side="right" width="lg" variant="panel">
    <div v-if="labels.isPending.value" class="flex flex-col gap-3" aria-busy="true">
      <BaseSkeleton v-for="n in 3" :key="n" width="w-full" height="h-16" />
    </div>
    <BaseEmptyState v-else-if="labels.isError.value" title="Não foi possível carregar as etiquetas" description="Verifique sua conexão e tente novamente." :icon="Tag" as="h3">
      <template #actions>
        <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="labels.refetch()">Tentar novamente</BaseButton>
      </template>
    </BaseEmptyState>
    <BaseEmptyState v-else-if="rows.length === 0" title="Nenhuma etiqueta lida" description="Este insumo foi contado sem etiquetas." :icon="Tag" as="h3" />
    <ul v-else class="flex flex-col gap-2">
      <li v-for="label in rows" :key="label.portion_id" data-part="item-label" class="flex items-start justify-between gap-3 rounded-xl border border-border p-3">
        <span class="flex min-w-0 flex-col gap-0.5">
          <span class="font-semibold text-text">{{ label.label }} <span class="font-mono text-xs text-text-muted">{{ label.lot_code }}</span></span>
          <span class="text-xs text-text-muted">
            {{ label.read_at ? readText(label.read_at, label.read_by_name) : 'Sem leitura' }}{{ label.weight && item ? ` · ${quantityText(label.weight, item.item.unit)}` : '' }}
          </span>
        </span>
        <BaseBadge v-if="label.already_used" tone="amber" shape="pill" size="sm" uppercase dot>Já usada</BaseBadge>
        <BaseBadge v-else-if="!label.read_at" tone="neutral" shape="pill" size="sm" uppercase dot>Sem leitura</BaseBadge>
      </li>
    </ul>
  </BaseDrawer>
</template>
