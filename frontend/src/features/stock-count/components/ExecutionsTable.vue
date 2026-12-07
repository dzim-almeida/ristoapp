<script setup lang="ts">
import {
  Check,
  ClipboardCheck,
  Ban,
  ClipboardPlus,
  EllipsisVertical,
  Eye,
  FileText,
  RefreshCw,
  Search,
  TriangleAlert,
  Undo2,
  UserRoundCog,
} from "@lucide/vue";
import { computed } from "vue";
import { RouterLink, useRouter } from "vue-router";

import { useAuthStore } from "@/features/auth/store";
import {
  BaseAvatar,
  BaseBadge,
  BaseButton,
  BaseDropdownMenu,
  BaseDropdownMenuItem,
  BaseEmptyState,
  BaseIconButton,
  BaseTable,
  type TableColumn,
} from "@/shared/components";

import { usePhone } from "../composables/useScreen";
import { REPORT_ROUTE_NAME, RESULT_ROUTE_NAME } from "../constants";
import type { ExecutionListEntry } from "../types";
import { executionKindChip } from "../utils";
import {
  executionDate,
  executionDestination,
  executionNotes,
  executionOriginText,
  executionStage,
} from "../utils";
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
const columns = computed<TableColumn[]>(() => [
  { key: "code", label: "Código" },
  { key: "origin", label: "Contagem / Origem" },
  // The kind of the count: the chip that closes the cycle, or not (Stock-Count 32 §10.1)
  { key: "kind", label: "Composição" },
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
          width: "w-32",
        },
      ]
    : []),
]);
const isDone = (execution: ExecutionListEntry) =>
  isAdmin.value && execution.status === "completed";
// Everything the row offers lives in the three dots: assign and cancel an open count, the menu of a completed one
const hasMenu = (execution: ExecutionListEntry) =>
  isDone(execution) || canAssign(execution) || canCancel(execution);
const resultRoute = (execution: ExecutionListEntry) =>
  router.hasRoute(RESULT_ROUTE_NAME)
    ? { name: RESULT_ROUTE_NAME, params: { executionId: execution.id } }
    : undefined;
// A reversed count is no cut of CMV: it has no report
const reportRoute = (execution: ExecutionListEntry) =>
  !execution.reversed_at && router.hasRoute(REPORT_ROUTE_NAME)
    ? { name: REPORT_ROUTE_NAME, params: { executionId: execution.id } }
    : undefined;

// Each row turns into a card on phones (frame 13)
const phone = usePhone();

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
                data-part="origin"
                :to="destination(row)!"
                class="w-fit font-semibold break-words text-text hover:text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
                >{{ executionOriginText(row) }}</RouterLink
              >
              <span
                v-else
                data-part="origin"
                class="font-semibold break-words text-text"
                >{{ executionOriginText(row) }}</span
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
                  kind="execution"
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
              <BaseDropdownMenu v-if="hasMenu(row)" align="end" width="md">
                <template #trigger>
                  <BaseIconButton
                    :icon="EllipsisVertical"
                    :label="`Ações da contagem ${row.code}`"
                    data-part="row-menu"
                  />
                </template>
                <BaseDropdownMenuItem
                  v-if="canAssign(row)"
                  :icon="UserRoundCog"
                  data-part="row-assign"
                  @select="emit('assign', row)"
                  >Atribuir contagem</BaseDropdownMenuItem
                >
                <BaseDropdownMenuItem
                  v-if="canCancel(row)"
                  :icon="Ban"
                  data-part="row-cancel"
                  @select="emit('cancel', row)"
                  >Cancelar contagem</BaseDropdownMenuItem
                >
                <template v-if="isDone(row)">
                  <BaseDropdownMenuItem
                    v-if="resultRoute(row)"
                    :icon="Eye"
                    :to="resultRoute(row)"
                    >Ver resultado</BaseDropdownMenuItem
                  >
                  <BaseDropdownMenuItem
                    v-if="reportRoute(row)"
                    :icon="FileText"
                    :to="reportRoute(row)"
                    >Ver relatório</BaseDropdownMenuItem
                  >
                  <BaseDropdownMenuItem
                    v-if="!row.corrected_by"
                    :icon="ClipboardPlus"
                    @select="emit('correct', row)"
                    >Contagem corretiva</BaseDropdownMenuItem
                  >
                  <BaseDropdownMenuItem
                    v-if="!row.reversed_at"
                    :icon="Undo2"
                    @select="emit('reverse', row)"
                    >Estornar contagem</BaseDropdownMenuItem
                  >
                </template>
              </BaseDropdownMenu>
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
            data-part="origin"
            :to="destination(row)!"
            class="w-fit font-semibold text-text hover:text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            >{{ executionOriginText(row) }}</RouterLink
          >
          <span v-else data-part="origin" class="font-semibold text-text">{{
            executionOriginText(row)
          }}</span>
          <span data-part="details" class="text-xs text-text-muted">{{
            details(row)
          }}</span>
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
            kind="execution"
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
          <BaseDropdownMenu v-if="hasMenu(row)" align="end" width="md">
            <template #trigger>
              <BaseIconButton
                :icon="EllipsisVertical"
                :label="`Ações da contagem ${row.code}`"
                data-part="row-menu"
              />
            </template>
            <BaseDropdownMenuItem
              v-if="canAssign(row)"
              :icon="UserRoundCog"
              data-part="row-assign"
              @select="emit('assign', row)"
              >Atribuir contagem</BaseDropdownMenuItem
            >
            <BaseDropdownMenuItem
              v-if="canCancel(row)"
              :icon="Ban"
              data-part="row-cancel"
              @select="emit('cancel', row)"
              >Cancelar contagem</BaseDropdownMenuItem
            >
            <template v-if="isDone(row)">
              <BaseDropdownMenuItem
                v-if="resultRoute(row)"
                :icon="Eye"
                :to="resultRoute(row)"
                >Ver resultado</BaseDropdownMenuItem
              >
              <BaseDropdownMenuItem
                v-if="reportRoute(row)"
                :icon="FileText"
                :to="reportRoute(row)"
                >Ver relatório</BaseDropdownMenuItem
              >
              <BaseDropdownMenuItem
                v-if="!row.corrected_by"
                :icon="ClipboardPlus"
                @select="emit('correct', row)"
                >Contagem corretiva</BaseDropdownMenuItem
              >
              <BaseDropdownMenuItem
                v-if="!row.reversed_at"
                :icon="Undo2"
                @select="emit('reverse', row)"
                >Estornar contagem</BaseDropdownMenuItem
              >
            </template>
          </BaseDropdownMenu>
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
        <!-- Not drawn (frame 9 has the routines one): the wording follows it -->
        <BaseEmptyState
          v-else
          title="Nenhuma contagem ainda"
          description="As contagens iniciadas pelas rotinas ou criadas como avulsas aparecem aqui."
          :icon="ClipboardCheck"
          as="h3"
        />
      </template>
    </BaseTable>
  </div>
</template>
