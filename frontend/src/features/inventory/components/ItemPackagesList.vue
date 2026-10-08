<script setup lang="ts">
import { Package, Pencil, Plus, Trash2 } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseButton, BaseIconButton, BaseSectionHeader } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { BASE_UNIT_LABELS, DRAINED_WEIGHT_HINT, ITEM_LIMITS, UNIT_LABELS } from '../constants'
import type { BaseUnit, Item, ItemPackage } from '../types'

const { item, canEdit, disabled = false } = defineProps<{
  item: Item
  /** Admin and stockist; the cook reads the list only (decision 16). */
  canEdit: boolean
  /** Another package action is running. */
  disabled?: boolean
}>()

// The list only asks: the page opens the dialog, confirms and calls the API
const emit = defineEmits<{
  add: []
  edit: [current: ItemPackage]
  toggle: [current: ItemPackage]
  remove: [current: ItemPackage]
}>()

/** Fixed conversions of the quantity, without registration (Figma, as the registration). */
const FIXED: Record<BaseUnit, string[]> = {
  g: ['1 kg = 1.000 g', '1 g = 1 g'],
  ml: ['1 L = 1.000 ml', '1 ml = 1 ml'],
  un: ['1 un = 1 un'],
}

const full = computed(() => item.packages.length >= ITEM_LIMITS.packagesMax)
const countText = computed(() => (item.packages.length === 1 ? '1 embalagem' : `${item.packages.length} embalagens`))
</script>

<template>
  <section class="flex flex-col gap-5" aria-labelledby="item-packages-title">
    <BaseSectionHeader
      id="item-packages-title"
      title="Como este insumo é comprado?"
      description="Cadastre as embalagens de compra. Cada uma é convertida automaticamente para a unidade de estoque."
      :icon="Package"
    />

    <div class="flex flex-col gap-2 rounded-xl border border-border bg-surface-muted p-4 text-xs text-text-body md:flex-row md:items-center md:justify-between">
      <p>
        Unidade de estoque deste insumo: <strong class="font-semibold text-text">{{ BASE_UNIT_LABELS[item.base_unit] }}</strong>
      </p>
      <p class="flex flex-wrap items-center gap-2">
        <span>Já funciona sem cadastro:</span>
        <span v-for="conversion in FIXED[item.base_unit]" :key="conversion" class="rounded-md border border-border bg-surface px-2 py-0.5">
          {{ conversion }}
        </span>
      </p>
    </div>
    <p v-if="item.base_unit !== 'un'" class="text-xs text-text-muted">{{ DRAINED_WEIGHT_HINT }}</p>

    <div class="flex items-center justify-between">
      <p class="text-xs font-semibold tracking-wider text-text-body uppercase">Embalagens de compra</p>
      <p class="text-xs text-text-muted">{{ countText }}</p>
    </div>

    <p v-if="item.packages.length === 0" class="text-sm text-text-muted">Nenhuma embalagem cadastrada.</p>
    <ul v-else class="flex flex-col gap-3">
      <li
        v-for="current in item.packages"
        :key="current.id"
        data-part="package-line"
        class="flex flex-col gap-3 rounded-xl border border-border bg-surface p-4 md:flex-row md:items-center"
        :class="{ 'bg-surface-muted': !current.is_active }"
      >
        <p class="flex min-w-0 items-center gap-2 md:w-48">
          <span class="truncate font-semibold" :class="current.is_active ? 'text-text' : 'text-text-body'">{{ current.name }}</span>
          <BaseBadge v-if="!current.is_active" size="sm">Inativa</BaseBadge>
        </p>
        <p class="text-sm text-text-body md:flex-1">
          contém {{ formatDecimal(current.factor_display) }} {{ UNIT_LABELS[item.unit] }}
          <span class="text-text-muted">·</span>
          <strong class="font-semibold text-text">= {{ formatDecimal(current.factor) }} {{ item.base_unit }}</strong> no estoque
        </p>
        <div class="flex items-center gap-2">
          <BaseBadge v-if="current.in_use" tone="neutral" size="sm">Em uso</BaseBadge>
          <template v-if="canEdit">
            <BaseIconButton :icon="Pencil" :label="`Editar embalagem ${current.name}`" :disabled="disabled" @click="emit('edit', current)" />
            <BaseButton
              variant="secondary"
              size="sm"
              :aria-label="`${current.is_active ? 'Inativar' : 'Reativar'} embalagem ${current.name}`"
              :disabled="disabled"
              @click="emit('toggle', current)"
            >
              {{ current.is_active ? 'Inativar' : 'Reativar' }}
            </BaseButton>
            <!-- Only an unused package can be deleted, as the bin of the Figma -->
            <BaseIconButton
              v-if="!current.in_use"
              :icon="Trash2"
              :label="`Excluir embalagem ${current.name}`"
              :disabled="disabled"
              @click="emit('remove', current)"
            />
          </template>
        </div>
      </li>
    </ul>

    <!-- Dashed "add" button of the Figma -->
    <button
      v-if="canEdit"
      type="button"
      :disabled="full || disabled"
      class="flex h-11 items-center justify-center gap-2 rounded-xl border border-dashed border-border-strong text-sm font-semibold text-text-body transition-colors hover:border-primary hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-60"
      @click="emit('add')"
    >
      <Plus class="size-4" aria-hidden="true" />
      Adicionar embalagem
    </button>
  </section>
</template>
