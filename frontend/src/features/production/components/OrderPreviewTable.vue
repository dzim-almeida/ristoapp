<script setup lang="ts">
import { Archive, Info, TriangleAlert } from '@lucide/vue'

import { BaseBadge, BaseButton, BaseSkeleton, BaseTable, type TableColumn } from '@/shared/components'

import { USE_FIRST_MAX } from '../constants'
import type { OrderPreview, PreviewItem } from '../types'
import { dayMonth, formatQuantity } from '../utils'

const { preview, loading = false, error = null } = defineProps<{
  /** The consolidated items of the selection; null before the first preview. */
  preview: OrderPreview | null
  loading?: boolean
  /** Message of a failed preview. */
  error?: string | null
}>()

const emit = defineEmits<{ retry: [] }>()

// No balance and no status: the order reserves and checks nothing (count decision 88)
const columns: TableColumn[] = [
  { key: 'item', label: 'Insumo' },
  { key: 'required', label: 'Qtd. necessária', align: 'end' },
  { key: 'useFirst', label: 'Usar primeiro' },
]
const semi = (row: PreviewItem) => row.item.kind === 'semi_prepared'
</script>

<template>
  <!-- "Insumos" of the Nova Produção (M02): what the recipes ask and which lots to use first -->
  <section data-part="preview" aria-labelledby="preview-title" class="rounded-2xl border border-border/90 bg-surface p-6 shadow-field">
    <header class="flex items-start gap-3">
      <span class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-primary text-white">
        <Archive class="size-5" aria-hidden="true" />
      </span>
      <div>
        <h2 id="preview-title" class="text-base font-semibold text-text">Insumos</h2>
        <p class="text-xs text-text-muted">O que as fichas pedem para esta produção, somado por insumo</p>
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
                <BaseBadge v-if="semi(row)" tone="violet" shape="pill">Semi-preparado</BaseBadge>
                <BaseBadge v-if="!row.item.is_active" shape="pill">Inativo</BaseBadge>
              </span>
            </template>
            <template #cell-required="{ row }">
              <span class="whitespace-nowrap tabular-nums">{{ formatQuantity(row.required_quantity, row.item.unit) }}</span>
            </template>
            <template #cell-useFirst="{ row }">
              <ul v-if="semi(row) && row.use_first.length > 0" data-part="use-first" class="flex flex-col gap-0.5 text-xs">
                <li v-for="lot in row.use_first.slice(0, USE_FIRST_MAX)" :key="lot.id" class="whitespace-nowrap">
                  <span class="font-mono font-bold text-primary">{{ lot.code }}</span>
                  <span class="text-text-muted"> vence {{ dayMonth(lot.expires_at) }}</span>
                </li>
              </ul>
              <span v-else-if="semi(row)" data-part="use-first" class="text-xs text-amber">Nenhum lote válido</span>
              <span v-else data-part="use-first" class="text-text-muted">—</span>
            </template>
          </BaseTable>
        </div>
      </template>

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
      <p
        v-else-if="preview"
        data-part="preview-note"
        class="flex items-center gap-2 border-t border-divider bg-surface-muted/60 px-4 py-3 text-xs text-text-body"
      >
        <Info class="size-4 shrink-0 text-text-muted" aria-hidden="true" />
        Abrir não reserva nem confere saldo. O semi-preparado sai do estoque quando a etiqueta é lida na OP; o bruto, na contagem.
      </p>
    </div>
  </section>
</template>
