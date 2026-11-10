<script setup lang="ts">
import { Archive, CircleCheck, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseButton, BaseSkeleton, BaseTable, type TableColumn } from '@/shared/components'

import type { OrderPreview, PreviewItem } from '../types'
import { formatQuantity } from '../utils'
import StockStatusBadge from './StockStatusBadge.vue'

const { preview, loading = false, error = null } = defineProps<{
  /** The consolidated items of the selection; null before the first preview. */
  preview: OrderPreview | null
  loading?: boolean
  /** Message of a failed preview. */
  error?: string | null
}>()

const emit = defineEmits<{ retry: [] }>()

const hasSemiPrepared = computed(() => preview?.items.some((item) => item.item.kind === 'semi_prepared') ?? false)

const columns = computed<TableColumn[]>(() => [
  { key: 'item', label: 'Insumo consolidado' },
  { key: 'required', label: 'Qtd. necessária', align: 'end' },
  // The free stock: the reservations of pending orders are out (decision 4)
  { key: 'free', label: 'Saldo livre', align: 'end' },
  // Informative (V4): the status follows the free stock
  ...(hasSemiPrepared.value ? ([{ key: 'separated', label: 'Separado', align: 'end' }] satisfies TableColumn[]) : []),
  { key: 'status', label: 'Status estoque', align: 'end' },
])

const short = computed(() => preview?.items.filter((item) => item.status !== 'available').length ?? 0)
const shortText = computed(() =>
  short.value === 1 ? 'Há 1 insumo com saldo livre insuficiente ou parcial' : `Há ${short.value} insumos com saldo livre insuficiente ou parcial`,
)
</script>

<template>
  <!-- The "Insumos" card of the Figma (480:2), moved to the Nova Produção (decision 10) -->
  <section data-part="preview" aria-labelledby="preview-title" class="rounded-2xl border border-border/90 bg-surface p-6 shadow-field">
    <header class="flex items-start gap-3">
      <span class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-primary text-white">
        <Archive class="size-5" aria-hidden="true" />
      </span>
      <div>
        <h2 id="preview-title" class="text-base font-semibold text-text">Insumos</h2>
        <p class="text-xs text-text-muted">Insumos consolidados e conferência de saldo livre para a produção</p>
      </div>
    </header>

    <div class="mt-5 overflow-hidden rounded-xl border border-border">
      <div v-if="!preview && loading" data-part="preview-loading" class="flex flex-col gap-3 p-4" aria-busy="true">
        <BaseSkeleton v-for="row in 3" :key="row" class="h-5 w-full" />
      </div>
      <template v-else-if="preview">
        <div class="[&>div]:rounded-none [&>div]:border-0">
          <BaseTable
            :columns="columns"
            :rows="preview.items"
            :row-key="(row: PreviewItem) => row.item.id"
            caption="Insumos consolidados da produção"
            :loading="loading"
          >
            <template #cell-item="{ row }">
              <span class="flex flex-wrap items-center gap-1.5">
                <span class="font-semibold text-text">{{ row.item.name }}</span>
                <BaseBadge v-if="row.item.kind === 'semi_prepared'" tone="violet" shape="pill">Semi-preparado</BaseBadge>
                <BaseBadge v-if="!row.item.is_active" shape="pill">Inativo</BaseBadge>
              </span>
            </template>
            <template #cell-required="{ row }">
              <span class="whitespace-nowrap tabular-nums">{{ formatQuantity(row.required_quantity, row.item.unit) }}</span>
            </template>
            <template #cell-free="{ row }">
              <span
                data-part="free"
                :class="['whitespace-nowrap tabular-nums', row.status === 'available' ? 'text-text-body' : 'font-semibold text-danger-text']"
              >
                {{ formatQuantity(row.free_quantity, row.item.unit) }}
              </span>
            </template>
            <template #cell-separated="{ row }">
              <span v-if="row.separated_quantity !== null" data-part="separated" class="whitespace-nowrap text-text-body tabular-nums">
                {{ formatQuantity(row.separated_quantity, row.item.unit) }}
              </span>
              <span v-else class="text-text-muted">—</span>
            </template>
            <template #cell-status="{ row }">
              <StockStatusBadge :status="row.status" />
            </template>
          </BaseTable>
        </div>
      </template>

      <p v-if="hasSemiPrepared && !error" data-part="separated-note" class="border-t border-divider px-4 py-3 text-xs text-text-muted">
        "Separado" mostra o que já está pronto para uso. Depois de abrir, separe os semi-preparados que faltam para poder concluir.
      </p>
      <footer
        v-if="error"
        data-part="preview-footer"
        class="flex flex-wrap items-center justify-between gap-3 border-t border-divider bg-surface-muted/60 px-4 py-3 text-xs"
      >
        <p class="flex items-center gap-2 text-danger-text">
          <TriangleAlert class="size-4 shrink-0" aria-hidden="true" />
          {{ error }}
        </p>
        <BaseButton variant="secondary" size="sm" @click="emit('retry')">Tentar de novo</BaseButton>
      </footer>
      <footer
        v-else-if="preview"
        data-part="preview-footer"
        class="flex flex-wrap items-center justify-between gap-3 border-t border-divider bg-surface-muted/60 px-4 py-3 text-xs"
      >
        <template v-if="preview.can_open">
          <p class="flex items-center gap-2 text-text-body">
            <CircleCheck class="size-4 shrink-0 text-success-text" aria-hidden="true" />
            Todos os insumos têm saldo livre suficiente para esta produção.
          </p>
          <strong class="font-bold tracking-wider text-success-text uppercase">Estoque OK</strong>
        </template>
        <template v-else>
          <p class="flex items-center gap-2 text-text-body">
            <TriangleAlert class="size-4 shrink-0 text-danger-text" aria-hidden="true" />
            {{ shortText }} para esta produção.
          </p>
          <strong class="font-bold tracking-wider text-danger-text uppercase">Atenção necessária</strong>
        </template>
      </footer>
    </div>
  </section>
</template>
