<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseFilterBar, BaseInput, BaseSelect } from '@/shared/components'

import { KIND_OPTIONS, SEARCH_MAX } from '../constants'
import type { ItemKindFilter } from '../types'

// The toolbar of the frames K02 and K03: "Buscar insumo..." and "Todos os tipos" (Sales 21 §9)
const search = defineModel<string>('search', { required: true })
const kind = defineModel<ItemKindFilter | null>('kind', { required: true })
</script>

<template>
  <BaseFilterBar>
    <template #search>
      <BaseInput
        v-model="search"
        type="search"
        :leading-icon="Search"
        :maxlength="SEARCH_MAX"
        placeholder="Buscar insumo..."
        aria-label="Buscar insumo"
        clearable
        clear-label="Limpar busca"
      />
    </template>
    <BaseSelect
      :model-value="kind"
      :options="KIND_OPTIONS"
      label="Filtrar por tipo"
      :highlighted="kind !== null"
      class="md:w-44"
      @update:model-value="kind = $event as ItemKindFilter | null"
    />
  </BaseFilterBar>
</template>
