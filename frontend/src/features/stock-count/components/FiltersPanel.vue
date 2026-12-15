<script setup lang="ts">
import { SlidersHorizontal } from '@lucide/vue'
import { ref } from 'vue'

import { BaseButton, BaseDrawer, BaseFilterBar } from '@/shared/components'

import { useCompact } from '../composables/useScreen'

const { activeCount = 0 } = defineProps<{
  /** Filters away from their default: the count on the "Filtros" button and "Limpar filtros". */
  activeCount?: number
}>()

const emit = defineEmits<{ clear: [] }>()

defineSlots<{
  search(): unknown
  /** The filters: inline in the bar, stacked in the panel of the phone. */
  default?(): unknown
}>()

// Phones keep the search and a "Filtros" button; the filters open in a full screen panel (frames 13 and 26).
// Up to 767 px, not 639: from 640 to 767 px (a phone held sideways) the bar would stack four filters, one
// per row, and push the list off the screen
const compact = useCompact()
const open = ref(false)
</script>

<template>
  <div v-if="compact" data-part="filters-phone" class="flex items-center gap-3">
    <div class="min-w-0 flex-1"><slot name="search" /></div>
    <BaseButton
      variant="secondary"
      :leading-icon="SlidersHorizontal"
      data-part="filters-button"
      :aria-label="activeCount > 0 ? `Filtros, ${activeCount} ${activeCount === 1 ? 'ativo' : 'ativos'}` : 'Filtros'"
      class="shrink-0"
      @click="open = true"
    >
      Filtros
      <span v-if="activeCount > 0" data-part="filters-count" class="rounded-full bg-primary px-1.5 text-2xs leading-4 font-semibold text-white" aria-hidden="true">{{
        activeCount
      }}</span>
    </BaseButton>
    <BaseDrawer v-model:open="open" title="Filtros" variant="panel" side="right" width="md">
      <div data-part="filters-panel" class="flex flex-col gap-4"><slot /></div>
      <template #footer>
        <div class="flex gap-3">
          <BaseButton v-if="activeCount > 0" variant="secondary" class="flex-1" @click="emit('clear')">Limpar filtros</BaseButton>
          <BaseButton class="flex-1" @click="open = false">Ver resultados</BaseButton>
        </div>
      </template>
    </BaseDrawer>
  </div>
  <BaseFilterBar v-else>
    <template #search><slot name="search" /></template>
    <slot />
  </BaseFilterBar>
</template>
