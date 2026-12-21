<script setup lang="ts">
import { Check, ClipboardCheck, RefreshCw, Search, TriangleAlert } from "@lucide/vue";
import { computed } from "vue";
import { RouterLink, useRouter } from "vue-router";

import { useAuthStore } from "@/features/auth/store";
import {
  BaseAvatar,
  BaseBadge,
  BaseButton,
  BaseEmptyState,
  BaseTable,
  type TableColumn,
} from "@/shared/components";

import { useCompact, usePhone, useTablet } from "../composables/useScreen";
import type { ExecutionListEntry } from "../types";
import { executionKindChip } from "../utils";
import {
  executionDate,
  executionDestination,
  executionNotes,
  executionOriginNote,
  executionTitle,
  executionStage,
} from "../utils";
import ExecutionRowMenu from "./ExecutionRowMenu.vue";
import StatusBadge from "./StatusBadge.vue";

const {
  executions,
  now,
  loading = false,
  busy = false,
  error = false,
  hasFilters = false,
} = defineProps<{
  executions: ExecutionListEntry[];
  /** "Hoje" is read against it. */
  now: Date;
  loading?: boolean;
  busy?: boolean;
  error?: boolean;
  hasFilters?: boolean;
}>();

const emit = defineEmits<{
  retry: [];
  clearFilters: [];
  /** The menu of a completed count (F13; Stock-Count 20 §9.5): the view opens the dialogs. */
  correct: [execution: ExecutionListEntry];
  reverse: [execution: ExecutionListEntry];
  /** The open counts act from the row, with no need to enter them (assign and cancel). */
  assign: [execution: ExecutionListEntry];
  cancel: [execution: ExecutionListEntry];
}>();

const auth = useAuthStore();
const router = useRouter();

/** The screen of the row, only once its route exists (D4); a cancelled day opens nothing. */
function destination(execution: ExecutionListEntry) {
  const target = executionDestination(execution, auth.role);
  return target && router.hasRoute(target.name) ? target : null;
}

// The menu of a completed count is the admin's (F13)
const isAdmin = computed(() => auth.hasRole("admin"));
// While not concluded (§9.2): the admin assigns and cancels; the stockist cancels only the own count
const isOpen = (execution: ExecutionListEntry) =>
  ["draft", "in_progress", "awaiting_validation"].includes(execution.status);
const canAssign = (execution: ExecutionListEntry) =>
  isAdmin.value && isOpen(execution);
const canCancel = (execution: ExecutionListEntry) =>
  isOpen(execution) &&
  (isAdmin.value || execution.responsible.id === auth.user?.id);
const showActions = computed(
  () => isAdmin.value || executions.some((execution) => canCancel(execution)),
);
// Each row turns into a card on phones (frame 13)
const phone = usePhone();
// On a tablet, or a phone held sideways (640 to 1023 px), the kind goes under the origin: with its own
// column the row is wider than the screen and the menu of the row ends up off to the right
const tablet = useTablet();
// From 640 to 767 px the five columns were 38 px wider than the screen, for the padding of the cells alone:
// 8 px a side there (responsive review 2026-12-14)
const compact = useCompact();
const tight = computed(() => (compact.value && !phone.value ? "px-2!" : ""));

const baseColumns = computed<TableColumn[]>(() => [
  { key: "code", label: "Código" },
  { key: "origin", label: "Contagem" },
  // The kind of the count: the chip that closes the cycle, or not (Stock-Count 32 §10.1)
  ...(tablet.value ? [] : [{ key: "kind", label: "Composição" }]),
  // The responsible leaves on tablets and phones (frame 13)
  { key: "responsible", label: "Responsável", class: "hidden lg:table-cell" },
  { key: "status", label: "Situação" },
  { key: "date", label: "Data" },
  ...(showActions.value
    ? [
        {
          key: "actions",
          label: "Ações",
          hideLabel: true,
          align: "end" as const,
          // One three-dots button: it fits 56 px (the cell has its own padding)
          width: "w-14",
        },
      ]
    : []),
]);
const columns = computed<TableColumn[]>(() =>
  baseColumns.value.map((column) => ({
    ...column,
    class: [column.class, tight.value].filter(Boolean).join(" "),
  })),
);
// Everything the row offers lives in the three dots (ExecutionRowMenu), the same in the table and the card
const isDone = (execution: ExecutionListEntry) =>
  isAdmin.value && execution.status === "completed";

const itemCount = (count: number) =>
  `${count} ${count === 1 ? "insumo" : "insumos"}`;
const details = (execution: ExecutionListEntry) =>
  [itemCount(execution.progress.total), ...executionNotes(execution)].join(
    " · ",
  );
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <BaseTable
      :columns="columns"
      :rows="executions"
      :row-key="(execution: ExecutionListEntry) => execution.id"
      caption="Contagens"
      :loading="loading || busy"
      sticky-first-column
      :stacked="phone"
    >
      <template #card="{ row }">
        <div data-part="execution-card" class="flex flex-col gap-2">
          <div class="flex items-start justify-between gap-3">
            <span class="flex min-w-0 flex-col gap-0.5">
              <RouterLink
                v-if="destination(row)"
                data-part="code"
                :to="destination(row)!"
                class="w-fit font-mono text-sm font-semibold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
                >{{ row.code }}</RouterLink
              >
              <span
                v-else
                data-part="code"
                class="font-mono text-sm font-semibold text-text-muted"
                >{{ row.code }}</span
              >
              <RouterLink
                v-if="destination(row)"
                data-part="title"
                :to="destination(row)!"
                class="w-fit font-semibold break-words text-text hover:text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
                >{{ executionTitle(row) }}</RouterLink
              >
              <span
                v-else
                data-part="title"
                class="font-semibold break-words text-text"
                >{{ executionTitle(row) }}</span
              >
              <span
                v-if="executionOriginNote(row)"
                data-part="origin-note"
                class="text-sm text-text-muted"
                >{{ executionOriginNote(row) }}</span
              >
              <BaseBadge
                data-part="kind"
                :tone="executionKindChip(row).tone"
                shape="pill"
                size="sm"
                class="w-fit"
                >{{ executionKindChip(row).label }}</BaseBadge
              >
              <span data-part="details" class="text-xs text-text-muted">{{
                details(row)
              }}</span>
            </span>
            <span class="flex shrink-0 items-start gap-1">
              <span class="flex flex-col items-end gap-1">
                <StatusBadge
                  :status="row.status"
                  :reversed="Boolean(row.reversed_at)"
                />
                <span
                  v-if="row.status === 'in_progress'"
                  data-part="progress"
                  class="text-2xs whitespace-nowrap text-text-muted"
                  >{{ row.progress.counted }} de
                  {{ itemCount(row.progress.total) }}</span
                >
              </span>
              <ExecutionRowMenu
                :execution="row"
                :can-assign="canAssign(row)"
                :can-cancel="canCancel(row)"
                :done="isDone(row)"
                @assign="emit('assign', $event)"
                @cancel="emit('cancel', $event)"
                @correct="emit('correct', $event)"
                @reverse="emit('reverse', $event)"
              />
            </span>
          </div>
          <p class="flex flex-wrap items-baseline gap-x-2 text-sm">
            <span data-part="date" class="text-text-body">{{
              executionDate(row, now)
            }}</span>
            <span data-part="stage" class="text-2xs text-text-muted">{{
              executionStage(row)
            }}</span>
          </p>
        </div>
      </template>
      <template #cell-kind="{ row }">
        <BaseBadge
          data-part="kind"
          :tone="executionKindChip(row).tone"
          shape="pill"
          size="sm"
          :icon="executionKindChip(row).tone === 'success' ? Check : undefined"
          >{{ executionKindChip(row).label }}</BaseBadge
        >
      </template>
      <template #cell-code="{ row }">
        <RouterLink
          v-if="destination(row)"
          data-part="code"
          :to="destination(row)!"
          class="font-mono text-sm font-semibold whitespace-nowrap text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          >{{ row.code }}</RouterLink
        >
        <span
          v-else
          data-part="code"
          class="font-mono text-sm font-semibold whitespace-nowrap text-text-muted"
          >{{ row.code }}</span
        >
      </template>
      <template #cell-origin="{ row }">
        <span class="flex flex-col gap-0.5">
          <RouterLink
            v-if="destination(row)"
            data-part="title"
            :to="destination(row)!"
            class="w-fit font-semibold text-text hover:text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            >{{ executionTitle(row) }}</RouterLink
          >
          <span v-else data-part="title" class="font-semibold text-text">{{
            executionTitle(row)
          }}</span>
          <span
            v-if="executionOriginNote(row)"
            data-part="origin-note"
            class="text-sm text-text-muted"
            >{{ executionOriginNote(row) }}</span
          >
          <span data-part="details" class="text-xs text-text-muted">{{
            details(row)
          }}</span>
          <BaseBadge
            v-if="tablet"
            data-part="kind"
            :tone="executionKindChip(row).tone"
            shape="pill"
            size="sm"
            class="w-fit"
            >{{ executionKindChip(row).label }}</BaseBadge
          >
        </span>
      </template>
      <template #cell-responsible="{ row }">
        <span class="flex items-center gap-2">
          <BaseAvatar :name="row.responsible.name" size="sm" />
          <span
            data-part="responsible"
            class="max-w-32 truncate text-text-body"
            :title="row.responsible.name"
            >{{ row.responsible.name }}</span
          >
        </span>
      </template>
      <template #cell-status="{ row }">
        <span class="flex flex-col items-start gap-1">
          <StatusBadge
            :status="row.status"
            :reversed="Boolean(row.reversed_at)"
          />
          <span
            v-if="row.status === 'in_progress'"
            data-part="progress"
            class="text-2xs whitespace-nowrap text-text-muted"
            >{{ row.progress.counted }} de
            {{ itemCount(row.progress.total) }}</span
          >
        </span>
      </template>
      <template #cell-actions="{ row }">
        <span class="flex items-center justify-end gap-1">
          <ExecutionRowMenu
            :execution="row"
            :can-assign="canAssign(row)"
            :can-cancel="canCancel(row)"
            :done="isDone(row)"
            @assign="emit('assign', $event)"
            @cancel="emit('cancel', $event)"
            @correct="emit('correct', $event)"
            @reverse="emit('reverse', $event)"
          />
        </span>
      </template>
      <template #cell-date="{ row }">
        <span class="flex flex-col gap-0.5 whitespace-nowrap">
          <span data-part="date" class="text-text-body">{{
            executionDate(row, now)
          }}</span>
          <span data-part="stage" class="text-2xs text-text-muted">{{
            executionStage(row)
          }}</span>
        </span>
      </template>
      <template #empty>
        <BaseEmptyState
          v-if="error"
          title="Não foi possível carregar as contagens"
          description="Verifique sua conexão e tente novamente. Se o problema continuar, avise o administrador."
          :icon="TriangleAlert"
          as="h3"
        >
          <template #actions>
            <BaseButton
              variant="secondary"
              :leading-icon="RefreshCw"
              @click="emit('retry')"
              >Tentar novamente</BaseButton
            >
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else-if="hasFilters"
          title="Nenhuma contagem encontrada"
          description="Nenhum resultado para os filtros aplicados. Ajuste a busca ou limpe os filtros."
          :icon="Search"
          as="h3"
        >
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')"
              >Limpar filtros</BaseButton
            >
          </template>
        </BaseEmptyState>
        <!-- Not drawn: the wording is the spec's (Stock-Count 54 §8.3) -->
        <BaseEmptyState
          v-else
          title="Nenhuma contagem ainda"
          description='As contagens criadas em "Nova contagem" aparecem aqui.'
          :icon="ClipboardCheck"
          as="h3"
        />
      </template>
    </BaseTable>
  </div>
</template>
