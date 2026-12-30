<script setup lang="ts">
import { RefreshCw } from '@lucide/vue'
import { computed, ref, useTemplateRef } from 'vue'

import { BaseAlert, BaseButton } from '@/shared/components'

import { ADD_ITEM_ROUTE_NAME, IMPORT_LIST_LIMIT } from '../constants'
import type { RecipeImportPreview } from '../types'
import { focusLine, joinNames, sheetLines } from '../utils'
import NewTabLink from './NewTabLink.vue'

const { items, reading, disabled } = defineProps<{
  items: RecipeImportPreview['missing_items']
  reading: boolean
  disabled: boolean
}>()
const emit = defineEmits<{ recheck: [] }>()

const all = ref(false)
const list = useTemplateRef<HTMLElement>('list')
function showAll(): void {
  all.value = true
  void focusLine(list.value, IMPORT_LIST_LIMIT)
}
const shown = computed(() => (all.value ? items : items.slice(0, IMPORT_LIST_LIMIT)))
const usedIn = (names: string[]): string => `Usado em ${joinNames(names, 2)}`
</script>

<template>
  <BaseAlert tone="warning" live data-part="missing-items">
    <div class="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
      <div class="min-w-0">
        <p class="font-heading font-bold text-text">
          {{ items.length === 1 ? '1 insumo da planilha não está no Estoque' : `${items.length} insumos da planilha não estão no Estoque` }}
        </p>
        <p class="mt-1">
          {{ items.length === 1 ? 'Cadastre o que falta e confira de novo.' : 'Cadastre os que faltam e confira de novo.' }}
          Não precisa enviar o arquivo outra vez.
        </p>
      </div>
      <BaseButton
        variant="secondary"
        size="sm"
        :leading-icon="RefreshCw"
        :loading="reading"
        :disabled="disabled && !reading"
        class="shrink-0 max-sm:w-full"
        @click="emit('recheck')"
      >
        Conferir de novo
      </BaseButton>
    </div>
    <!-- The width of the notice, under its icon too -->
    <ul ref="list" class="mt-3 -ml-7.5 divide-y divide-divider rounded-xl border border-amber-border bg-surface">
      <li v-for="item in shown" :key="item.name" tabindex="-1" class="grid outline-none gap-x-4 gap-y-1 px-4 py-2.5 sm:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)_auto_auto] sm:items-center">
        <span class="font-semibold text-text">{{ item.name }}</span>
        <span class="text-text-body">{{ usedIn(item.recipes) }}</span>
        <span class="text-xs text-text-muted">{{ sheetLines('Ingredientes', item.lines) }}</span>
        <NewTabLink :to="{ name: ADD_ITEM_ROUTE_NAME, query: { nome: item.name } }" :aria-label="`Cadastrar insumo ${item.name} (abre em nova aba)`">Cadastrar insumo</NewTabLink>
      </li>
    </ul>
    <BaseButton v-if="!all && items.length > shown.length" variant="ghost" size="sm" class="mt-2" @click="showAll">
      Ver todos ({{ items.length }})
    </BaseButton>
  </BaseAlert>
</template>
