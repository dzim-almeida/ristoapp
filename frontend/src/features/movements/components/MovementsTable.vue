<script setup lang="ts">
import {
  BaseAvatar,
  BaseBadge,
  BaseButton,
  BaseEmptyState,
  BaseTable,
  type TableColumn,
} from "@/shared/components";

import type { Movement } from "../types";
import {
  formatDateTime,
  formatUnitCost,
  isCostAdjustment,
  movementQuantityText,
  movementValueText,
} from "../utils";
import MovementActionsMenu from "./MovementActionsMenu.vue";
import MovementReference from "./MovementReference.vue";
import MovementTypeBadge from "./MovementTypeBadge.vue";

const {
  movements,
  loading = false,
  busy = false,
  error = null,
  hasFilters = false,
} = defineProps<{
  movements: Movement[];
  /** First load: skeleton rows. */
  loading?: boolean;
  /** A new page or filter is loading: the current rows stay, busy. */
  busy?: boolean;
  /** Message of the failed load. */
  error?: string | null;
  hasFilters?: boolean;
}>();

const emit = defineEmits<{
  details: [movement: Movement];
  reverse: [movement: Movement];
  clearFilters: [];
  retry: [];
}>();

const columns: TableColumn[] = [
  { key: "code", label: "Código / Data" },
  { key: "item", label: "Insumo / Categoria" },
  { key: "type", label: "Tipo" },
  { key: "quantity", label: "Quantidade", align: "end" },
  { key: "value", label: "Valor", align: "end" },
  { key: "actor", label: "Usuário" },
  { key: "reason", label: "Motivo" },
  { key: "actions", label: "Ações", hideLabel: true, align: "end" },
];

const isOutgoing = (movement: Movement) => movement.quantity.startsWith("-");
// A label line has no order nor posting: its lots say where it came from (F13, 2026-12-04)
const lotText = (movement: Movement): string | null => {
  if (movement.reference && movement.origin) return null;
  const codes = (movement.lots ?? []).flatMap((line) =>
    line.lot ? [line.lot.code] : [],
  );
  return codes.length > 0 ? `Lote ${codes.join(", ")}` : null;
};
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <!-- The table sits inside the card of the screen: its own border and radius go away -->
    <BaseTable
      :columns="columns"
      :rows="movements"
      :row-key="(movement: Movement) => movement.id"
      caption="Histórico de movimentações"
      :loading="loading || busy"
    >
      <template #cell-code="{ row }">
        <span class="flex flex-col gap-0.5">
          <span
            data-part="code"
            class="font-mono text-sm font-semibold whitespace-nowrap text-primary"
            >{{ row.code }}</span
          >
          <span class="text-xs whitespace-nowrap text-text-muted">{{
            formatDateTime(row.effective_at)
          }}</span>
        </span>
      </template>
      <template #cell-item="{ row }">
        <span class="flex max-w-44 min-w-0 flex-col gap-0.5">
          <span
            class="truncate font-semibold text-text"
            :title="row.item.name"
            >{{ row.item.name }}</span
          >
          <span class="truncate text-xs text-text-muted">{{
            row.item.category_name
          }}</span>
        </span>
      </template>
      <template #cell-type="{ row }">
        <span class="flex flex-wrap items-center gap-1.5">
          <MovementTypeBadge
            :type="row.movement_type"
            :origin="row.origin"
            :kind="row.item.kind"
          />
          <BaseBadge v-if="row.reversed_by" size="sm" data-part="reversed"
            >Estornado</BaseBadge
          >
        </span>
      </template>
      <template #cell-quantity="{ row }">
        <span
          data-part="quantity"
          class="font-semibold whitespace-nowrap tabular-nums"
          :class="isCostAdjustment(row) ? 'text-text-muted' : isOutgoing(row) ? 'text-danger-text' : 'text-success-text'"
        >
          {{ movementQuantityText(row) }}
        </span>
      </template>
      <template #cell-value="{ row }">
        <span class="flex flex-col items-end gap-0.5">
          <span
            data-part="value"
            class="font-semibold whitespace-nowrap text-text tabular-nums"
          >
            {{ movementValueText(row) }}
          </span>
          <span
            v-if="row.unit_cost !== null"
            data-part="unit-cost"
            class="text-xs whitespace-nowrap text-text-muted"
          >
            <template v-if="isCostAdjustment(row)">Novo custo </template>{{ formatUnitCost(row.unit_cost, row.quantity_unit) }}
          </span>
        </span>
      </template>
      <template #cell-actor="{ row }">
        <span class="flex items-center gap-2">
          <BaseAvatar :name="row.actor_name" size="sm" />
          <span
            class="max-w-32 truncate text-sm text-text-body"
            :title="row.actor_name"
            >{{ row.actor_name }}</span
          >
        </span>
      </template>
      <template #cell-reason="{ row }">
        <!-- The order or the posting first: it is the "why" of the line (Transactions 12 D1) -->
        <MovementReference
          v-if="row.reference && row.origin"
          :reference="row.reference"
          :origin="row.origin"
          class="text-xs font-bold"
        />
        <span
          v-else-if="lotText(row)"
          data-part="lot"
          class="block font-mono text-xs font-bold text-text"
          >{{ lotText(row) }}</span
        >
        <!-- One line; the whole text in the title (decision 30) -->
        <span
          v-if="row.reason || !lotText(row)"
          data-part="reason"
          class="block max-w-48 truncate text-sm text-text-body"
          :title="row.reason ?? undefined"
        >
          {{ row.reason ?? "—" }}
        </span>
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end">
          <MovementActionsMenu
            :movement="row"
            @details="emit('details', $event)"
            @reverse="emit('reverse', $event)"
          />
        </div>
      </template>
      <template #empty>
        <BaseEmptyState
          v-if="error"
          title="Não foi possível carregar as movimentações."
          :description="error"
          as="h3"
        >
          <template #actions>
            <BaseButton variant="secondary" @click="emit('retry')"
              >Tentar novamente</BaseButton
            >
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else-if="hasFilters"
          title="Nenhuma movimentação encontrada com esses filtros."
          as="h3"
        >
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')"
              >Limpar filtros</BaseButton
            >
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else
          title="Nenhuma movimentação neste período."
          as="h3"
        />
      </template>
    </BaseTable>
  </div>
</template>
