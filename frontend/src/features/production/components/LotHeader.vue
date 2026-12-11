<script setup lang="ts">
import { EllipsisVertical, FileText, Printer, ScanLine, Tag, Trash2 } from '@lucide/vue'

import {
  BaseButton,
  BaseDropdownMenu,
  BaseDropdownMenuItem,
  BaseIconButton,
} from '@/shared/components'

import { ORDER_ROUTE_NAME } from '../route'
import type { AnyLot } from '../types'
import { lotHasStock } from '../utils'
import LotStatusBadge from './LotStatusBadge.vue'
import { useProductionApi } from '../composables/useProductionApi'

const { routeName } = useProductionApi()
const {
  lot,
  canRead = false,
  /** "Descartar vencido" is a write: the app's cook only consults (decision 159). */
  canDiscard = false,
  canPrint,
  printing = false,
} = defineProps<{
  lot: AnyLot
  /** "Ler etiqueta" (D05): the app with the reading host. The manual Saída is gone (Transactions 20). */
  canRead?: boolean
  /** Some label can be printed. */
  canPrint: boolean
  printing?: boolean
  canDiscard?: boolean
}>()

const emit = defineEmits<{ print: []; discard: []; read: [] }>()

// "Descartar vencido" only on an expired lot with something in stock (decision 69, Production 23 §10.4)
const discardable = () => canDiscard && lot.status === 'expired' && lotHasStock(lot)
</script>

<template>
  <!-- Frame 535-2: the item as the title, the code and the status beside it -->
  <header data-part="lot-header" class="flex flex-wrap items-start justify-between gap-4">
    <div class="min-w-0 flex-1 basis-96">
      <p class="flex items-center gap-1.5 text-xs font-semibold tracking-wider text-primary uppercase">
        <Tag class="size-3.5" aria-hidden="true" />
        Detalhes do lote
      </p>
      <div class="mt-1 flex flex-wrap items-center gap-3">
        <h1 id="lot-title" class="text-3xl font-bold tracking-tight text-text">{{ lot.item.name }}</h1>
        <span class="rounded-md border border-border bg-surface-muted px-2 py-0.5 font-mono text-xs font-bold text-text">{{ lot.code }}</span>
        <LotStatusBadge :status="lot.status" />
      </div>
      <p class="mt-1 text-sm text-text-muted">
        Insumo semi-preparado · {{ lot.item.category_name }} · lote criado na conclusão da produção.
      </p>
    </div>

    <div class="flex w-full flex-wrap items-center gap-3 sm:w-auto">
      <BaseDropdownMenu align="end" width="md">
        <template #trigger>
          <BaseIconButton :icon="EllipsisVertical" label="Mais ações do lote" />
        </template>
        <BaseDropdownMenuItem :icon="FileText" :to="{ name: routeName(ORDER_ROUTE_NAME), params: { orderId: lot.reference_id } }">
          Ver ordem de produção
        </BaseDropdownMenuItem>
        <BaseDropdownMenuItem v-if="discardable()" :icon="Trash2" @select="emit('discard')">Descartar vencido</BaseDropdownMenuItem>
      </BaseDropdownMenu>
      <BaseButton variant="secondary" :leading-icon="Printer" :disabled="!canPrint" :loading="printing" class="flex-1 sm:flex-none" @click="emit('print')">
        Imprimir Etiquetas
      </BaseButton>
      <BaseButton v-if="canRead" :leading-icon="ScanLine" class="flex-1 sm:flex-none" @click="emit('read')">Ler etiqueta</BaseButton>
    </div>
  </header>
</template>
