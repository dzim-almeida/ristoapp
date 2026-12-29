<script setup lang="ts">
import { Check, ChevronDown } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseDropdownMenu, BaseDropdownMenuItem } from '@/shared/components'

import { groupsLabel } from '../utils'

// BaseDropdownMenu renders no element of its own: the positioning classes go on the trigger
defineOptions({ inheritAttrs: false })

const { options, disabled = false } = defineProps<{
  options: { id: string; name: string; itemCount: number }[]
  /** While the groups load or fail: "Todos os grupos", closed (Inventory 49 §7.1). */
  disabled?: boolean
}>()

/** Ids of the chosen groups, in the order of the options; [] = every group. */
const model = defineModel<string[]>({ default: () => [] })

const open = ref(false)
const selected = computed(() => new Set(model.value))
const label = computed(() => groupsLabel(model.value, options))
const highlighted = computed(() => model.value.length > 0)

function toggle(id: string): void {
  const next = new Set(selected.value)
  if (next.has(id)) next.delete(id)
  else next.add(id)
  // Every group marked is the same cut as none: no filter, no "Filtrado" (§7.1)
  model.value = next.size === options.length ? [] : options.filter((option) => next.has(option.id)).map((option) => option.id)
}

// The menu stays open while the user marks groups: a select closes it
const keepOpen = (event: Event): void => event.preventDefault()

function countText(count: number): string {
  return count === 1 ? '1 insumo' : `${count} insumos`
}
</script>

<template>
  <BaseDropdownMenu v-model:open="open" align="start" width="trigger">
    <template #trigger>
      <!-- Same look as the BaseSelect of the other filters: 44 px, red border and text while in use -->
      <button
        v-bind="$attrs"
        type="button"
        aria-label="Filtrar por grupo"
        :disabled="disabled"
        :data-highlighted="highlighted || undefined"
        :class="[
          'relative flex h-11 w-full items-center rounded-xl border pr-10 pl-3.5 text-left text-sm shadow-field outline-none transition-colors',
          'focus-visible:bg-surface focus-visible:ring-4 focus-visible:ring-focus-ring disabled:cursor-not-allowed disabled:bg-surface-subtle disabled:text-text-muted',
          highlighted
            ? 'border-primary bg-surface font-medium text-primary hover:border-primary-hover'
            : 'border-border bg-surface-muted text-text hover:border-border-strong focus-visible:border-focus-border',
        ]"
      >
        <span class="min-w-0 flex-1 truncate">{{ label }}</span>
        <ChevronDown class="pointer-events-none absolute top-1/2 right-3.5 size-4.5 -translate-y-1/2 text-text-muted" aria-hidden="true" />
      </button>
    </template>

    <BaseDropdownMenuItem
      role="menuitemcheckbox"
      :aria-checked="model.length === 0"
      :text-value="'Todos os grupos'"
      @select="(event: Event) => { keepOpen(event); model = [] }"
    >
      <span class="flex items-center gap-2">
        <Check v-if="model.length === 0" class="size-4 shrink-0 text-primary" aria-hidden="true" />
        <span v-else class="size-4 shrink-0" aria-hidden="true" />
        Todos os grupos
      </span>
    </BaseDropdownMenuItem>
    <BaseDropdownMenuItem
      v-for="option in options"
      :key="option.id"
      role="menuitemcheckbox"
      :aria-checked="selected.has(option.id)"
      :text-value="option.name"
      @select="(event: Event) => { keepOpen(event); toggle(option.id) }"
    >
      <span class="flex items-center gap-2">
        <Check v-if="selected.has(option.id)" class="size-4 shrink-0 text-primary" aria-hidden="true" />
        <span v-else class="size-4 shrink-0" aria-hidden="true" />
        <span class="min-w-0 flex-1 truncate">{{ option.name }}</span>
      </span>
      <template #trailing>
        <!-- Read with the name: "Carnes e Aves, 42 insumos" (§11) -->
        <span class="text-xs text-text-muted tabular-nums" aria-hidden="true">{{ option.itemCount }}</span>
        <span class="sr-only">, {{ countText(option.itemCount) }}</span>
      </template>
    </BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
