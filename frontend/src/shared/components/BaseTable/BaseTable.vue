<script setup lang="ts" generic="Row">
import BaseSkeleton from '../BaseSkeleton/BaseSkeleton.vue'
import type { TableColumn } from './types'

const {
  columns,
  rows,
  rowKey,
  caption,
  loading = false,
  skeletonRows = 5,
  rowMuted,
  groupOf,
  rowExpanded,
  stickyFirstColumn = true,
  stacked = false,
} = defineProps<{
  columns: TableColumn[]
  rows: Row[]
  /** Stable key of each row. */
  rowKey: (row: Row) => string
  /** Name of the table for screen readers. */
  caption?: string
  /** Skeleton rows without data; with data, the current rows stay dimmed and busy. */
  loading?: boolean
  skeletonRows?: number
  /** Dimmed row (the Figma dims inactive members); the semantics do not change. */
  rowMuted?: (row: Row) => boolean
  /** The group a row opens, or null when it continues the one above: a full-width row with the
   * `group` slot comes before it (Sales 12, the pairing groups). */
  groupOf?: (row: Row, index: number) => string | null
  /** A row with a full-width band under it: the `expanded` slot (UI 16, the pairing picker). */
  rowExpanded?: (row: Row) => boolean
  /** First column fixed while the table scrolls sideways (UI-04 D7). */
  stickyFirstColumn?: boolean
  /** Rows as cards (the `card` slot) instead of a table; the screen decides when, e.g. on a phone
   * (Stock-Count 13). Without the `card` slot the table stays. groupOf and rowExpanded are table only. */
  stacked?: boolean
}>()

defineSlots<
  {
    /** Content of a cell; without it the cell shows row[key] as text. */
    [cell: `cell-${string}`]: ((props: { row: Row }) => unknown) | undefined
  } & {
    /** Content of a header cell; without it the header shows the label (UI 14). */
    [header: `header-${string}`]: ((props: { column: TableColumn }) => unknown) | undefined
  } & {
    /** Shown when there are no rows and nothing is loading. */
    empty?: () => unknown
    /** Title of a group of rows (see groupOf). */
    group?: (props: { group: string; row: Row }) => unknown
    /** The band under an expanded row (see rowExpanded). */
    expanded?: (props: { row: Row }) => unknown
    /** One row as a card, when `stacked`. */
    card?: (props: { row: Row }) => unknown
  }
>()

const aligns: Record<NonNullable<TableColumn['align']>, string> = {
  start: 'text-left',
  center: 'text-center',
  end: 'text-right',
}

// The column that stays visible: the one marked `sticky`, else the first (UI-04 D7)
function stickyIndex(): number {
  const marked = columns.findIndex((column) => column.sticky)
  return marked >= 0 ? marked : 0
}

function cellClasses(column: TableColumn, index: number): string[] {
  return [
    // 24 px of the Figma from 1024 px of table; narrower, 16 px, so a table of five
    // columns fits a 1280 px window with the sidebar open (UI-04 revision 2)
    'px-4 @5xl:px-6',
    aligns[column.align ?? 'start'],
    column.width ?? '',
    column.class ?? '',
    // The fixed cell needs its own background, or the scrolled cells show through
    stickyFirstColumn && index === stickyIndex() ? 'sticky left-0 z-10 bg-inherit' : '',
  ]
}

function text(row: Row, key: string): unknown {
  return (row as Record<string, unknown>)[key]
}
</script>

<template>
  <div v-if="stacked && $slots.card" data-part="stacked" class="rounded-2xl border border-border bg-surface">
    <!-- Cards: the same box, loading and empty states, one list item per row -->
    <div v-if="loading && rows.length === 0" class="flex flex-col gap-3 p-4" aria-busy="true">
      <BaseSkeleton v-for="index in Math.min(skeletonRows, 3)" :key="index" shape="block" />
    </div>
    <div v-else-if="rows.length === 0" class="px-4 py-10">
      <slot name="empty" />
    </div>
    <ul
      v-else
      :aria-label="caption"
      :aria-busy="loading || undefined"
      :class="['divide-y divide-divider transition-opacity motion-reduce:transition-none', loading && 'opacity-60']"
    >
      <li
        v-for="row in rows"
        :key="rowKey(row)"
        :data-key="rowKey(row)"
        data-part="card"
        :class="['p-4', rowMuted?.(row) && 'text-text-muted']"
      >
        <slot name="card" :row="row" />
      </li>
    </ul>
  </div>
  <div v-else class="@container relative overflow-x-auto rounded-2xl border border-border bg-surface">
    <!-- Measures of the team list (Figma 225:209): 11 px uppercase header, 64 px rows, 24 px gutters -->
    <table class="w-full border-collapse text-sm" :aria-busy="loading || undefined">
      <caption v-if="caption" class="sr-only">{{ caption }}</caption>
      <thead>
        <tr class="bg-surface-muted">
          <th
            v-for="(column, index) in columns"
            :key="column.key"
            scope="col"
            :class="[...cellClasses(column, index), 'py-3 text-2xs font-semibold tracking-wider whitespace-nowrap text-text-muted uppercase']"
          >
            <!-- header-{key}: the label with something beside it (the stale balance marker, UI 14) -->
            <slot :name="`header-${column.key}`" :column="column">
              <span v-if="column.hideLabel" class="sr-only">{{ column.label }}</span>
              <template v-else>{{ column.label }}</template>
            </slot>
          </th>
        </tr>
      </thead>

      <tbody v-if="loading && rows.length === 0">
        <tr v-for="index in skeletonRows" :key="index" class="h-16 border-t border-divider bg-surface">
          <td v-for="(column, columnIndex) in columns" :key="column.key" :class="cellClasses(column, columnIndex)">
            <BaseSkeleton :width="columnIndex === 0 ? 'w-40' : 'w-20'" />
          </td>
        </tr>
      </tbody>

      <tbody v-else-if="rows.length === 0">
        <tr class="border-t border-divider bg-surface">
          <td :colspan="columns.length" class="px-6 py-10">
            <!-- The message takes the visible width of the scroll area and stays on screen when the table is
                 scrolled sideways (audit ISSUE-009): the cell is as wide as all the columns -->
            <div class="sticky left-0 w-[calc(100cqw-3rem)]">
              <slot name="empty" />
            </div>
          </td>
        </tr>
      </tbody>

      <tbody v-else :class="['transition-opacity motion-reduce:transition-none', loading && 'opacity-60']">
        <template v-for="(row, rowIndex) in rows" :key="rowKey(row)">
          <tr v-if="groupOf?.(row, rowIndex)" data-part="group" class="border-t border-divider">
            <th :colspan="columns.length" scope="colgroup" class="p-0 text-left font-normal">
              <slot name="group" :group="groupOf(row, rowIndex)!" :row="row" />
            </th>
          </tr>
          <tr
            :data-key="rowKey(row)"
            :class="[
              'h-16 border-t border-divider bg-surface hover:bg-surface-muted',
              rowMuted?.(row) && 'text-text-muted',
            ]"
          >
            <td v-for="(column, index) in columns" :key="column.key" :class="[...cellClasses(column, index), 'py-3']">
              <slot :name="`cell-${column.key}`" :row="row">{{ text(row, column.key) }}</slot>
            </td>
          </tr>
          <tr v-if="rowExpanded?.(row) && $slots.expanded" data-part="expanded" class="border-t border-divider bg-surface-muted">
            <td :colspan="columns.length" class="px-6 py-4"><slot name="expanded" :row="row" /></td>
          </tr>
        </template>
      </tbody>
    </table>
  </div>
</template>
