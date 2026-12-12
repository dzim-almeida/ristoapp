<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseFilterBar, BaseInput } from '@/shared/components'

import { GROUP_NAME_MAX } from '../schemas/group.schema'

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{ applySearch: [] }>()
</script>

<template>
  <BaseFilterBar>
    <template #search>
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="GROUP_NAME_MAX"
        placeholder="Buscar grupo..."
        aria-label="Buscar grupo"
        clearable
        clear-label="Limpar busca"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
    </template>
  </BaseFilterBar>
</template>
