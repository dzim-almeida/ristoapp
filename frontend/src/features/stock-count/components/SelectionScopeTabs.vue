<script setup lang="ts">
import { Layers, Search, X } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseBadge, BaseCheckbox, BaseIconButton, BaseIconTile, BaseInput, BaseSegmentedControl, BaseSkeleton } from '@/shared/components'

import { useItemPicker } from '../composables/useItemPicker'
import { usePhone, useTablet } from '../composables/useScreen'
import type { AdHocFormOutput } from '../schemas/ad-hoc-form.schema'
import type { CategoryOption, GroupOption, ItemOption, SelectionPreview } from '../types'

type Scope = AdHocFormOutput['scope']

const { scope, categories, groups, preview, loading = false } = defineProps<{
  scope: Scope
  categories: CategoryOption[]
  groups: GroupOption[]
  preview: SelectionPreview | null
  loading?: boolean
  /** The error of the selection: the schema's or the server's. */
  error?: string
}>()

const categoryIds = defineModel<string[]>('categoryIds', { required: true })
const groupIds = defineModel<string[]>('groupIds', { required: true })
/** The chosen items, with their names for the list; the form keeps their ids. */
const items = defineModel<{ id: string; name: string }[]>('items', { required: true })
const emit = defineEmits<{ 'update:scope': [scope: Scope] }>()

const SCOPES = [
  { value: 'all', label: 'Todos os insumos' },
  { value: 'categories', label: 'Categorias' },
  { value: 'groups', label: 'Grupos' },
  { value: 'items', label: 'Itens' },
]
const HELP: Record<Scope, string> = {
  all: 'Todos os insumos ativos entram na contagem: bruto, revenda e semi-preparado.',
  categories: 'Selecione uma ou mais categorias. Entram os insumos ativos de cada uma.',
  groups: 'Selecione um ou mais grupos ativos. Um insumo que está em mais de um grupo entra uma vez.',
  items: 'Busque e escolha os insumos ativos que entram na contagem.',
}

// On phones the four scopes sit in a 2×2 grid, all visible (Stock-Count 13: the scrolling row hid two)
const phone = usePhone()
const tablet = useTablet()

const plural = (n: number, one: string, many: string) => `${n.toLocaleString('pt-BR')} ${n === 1 ? one : many}`
const toggle = (list: string[], id: string, value: boolean) => (value ? [...list, id] : list.filter((entry) => entry !== id))

// Groups: every active group comes at once; the search runs here
const groupSearch = ref('')
const normalize = (text: string) => text.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase()
const shownGroups = computed(() => {
  const term = normalize(groupSearch.value.trim())
  return term ? groups.filter((group) => normalize(group.name).includes(term)) : groups
})

// Items: the search of GET /inventory/items, as the add items dialog of the groups
const picker = useItemPicker(computed(() => scope === 'items'))
const results = computed(() => (picker.ready.value ? (picker.result.data.value?.data ?? []) : []))
const isChosen = (item: ItemOption) => items.value.some((entry) => entry.id === item.id)
function toggleItem(item: ItemOption, value: boolean): void {
  items.value = value ? [...items.value, { id: item.id, name: item.name }] : items.value.filter((entry) => entry.id !== item.id)
}

const total = computed(() => {
  if (!preview) return null
  if (scope === 'all') return `${plural(preview.item_count, 'insumo ativo', 'insumos ativos')}`
  if (scope === 'categories') return `${plural(preview.item_count, 'insumo', 'insumos')} em ${plural(categoryIds.value.length, 'categoria', 'categorias')}`
  return null
})
</script>

<template>
  <section aria-labelledby="scope-title" class="flex flex-col gap-4">
    <div class="flex items-start gap-3">
      <BaseIconTile :icon="Layers" size="sm" />
      <div>
        <h2 id="scope-title" class="text-base font-semibold text-text">O que contar</h2>
        <p class="mt-0.5 text-sm text-text-muted">Escolha como selecionar os insumos ativos.</p>
      </div>
    </div>

    <!-- Desktop: full width. Tablet: natural width, scrolling if it must (frame 20); max-w-none lifts the
         cap of the control, which would cut the labels. Phone: a 2×2 grid with the labels wrapping
         (grid! overrides the flex of the control), all four visible -->
    <div data-part="scope-tabs" :class="phone ? '' : '-mx-1 overflow-x-auto px-1 pb-1'">
      <BaseSegmentedControl
        :model-value="scope"
        :options="SCOPES"
        legend="O que contar"
        tone="brand"
        :block="!tablet"
        :wrap="phone"
        :class="phone ? 'grid! grid-cols-2' : tablet ? 'w-max max-w-none!' : ''"
        @update:model-value="emit('update:scope', $event as Scope)"
      />
    </div>
    <p data-part="scope-help" class="text-sm text-text-muted">{{ HELP[scope] }}</p>

    <div v-if="loading" class="flex flex-col gap-2" aria-hidden="true">
      <BaseSkeleton width="w-full" height="h-11" />
      <BaseSkeleton v-for="n in 3" :key="n" width="w-2/3" height="h-5" />
    </div>

    <template v-else-if="scope === 'categories'">
      <ul class="flex flex-col gap-1" data-part="categories">
        <li v-for="category in categories" :key="category.id" class="py-1">
          <BaseCheckbox :model-value="categoryIds.includes(category.id)" @update:model-value="categoryIds = toggle(categoryIds, category.id, $event)">
            {{ category.name }}
          </BaseCheckbox>
        </li>
      </ul>
    </template>

    <template v-else-if="scope === 'groups'">
      <BaseInput
        v-model="groupSearch"
        type="search"
        :leading-icon="Search"
        placeholder="Buscar grupo por nome..."
        aria-label="Buscar grupos"
        clearable
        clear-label="Limpar busca"
      />
      <ul v-if="shownGroups.length > 0" class="flex max-h-80 flex-col divide-y divide-divider overflow-y-auto rounded-xl border border-border">
        <li v-for="group in shownGroups" :key="group.id" data-part="group-choice" class="flex items-center gap-3 px-3 py-2.5">
          <BaseCheckbox
            :model-value="groupIds.includes(group.id)"
            class="min-w-0 flex-1"
            @update:model-value="groupIds = toggle(groupIds, group.id, $event)"
          >
            <span class="font-medium text-text">{{ group.name }}</span>
          </BaseCheckbox>
          <BaseBadge tone="neutral" shape="pill" size="sm">{{ plural(group.item_count, 'insumo', 'insumos') }}</BaseBadge>
        </li>
      </ul>
      <p v-else class="py-4 text-center text-sm text-text-muted">Nenhum grupo ativo encontrado.</p>
    </template>

    <template v-else-if="scope === 'items'">
      <BaseInput
        v-model="picker.search.value"
        type="search"
        :leading-icon="Search"
        placeholder="Buscar insumo por nome ou código..."
        aria-label="Buscar insumos"
        clearable
        clear-label="Limpar busca"
      />
      <ul v-if="results.length > 0" class="flex max-h-60 flex-col divide-y divide-divider overflow-y-auto rounded-xl border border-border">
        <li v-for="item in results" :key="item.id" data-part="item-result" class="px-3 py-2">
          <BaseCheckbox :model-value="isChosen(item)" @update:model-value="toggleItem(item, $event)">
            <span class="font-medium text-text">{{ item.name }}</span>
            <span class="ml-2 text-xs text-text-muted">{{ item.category.name }}</span>
          </BaseCheckbox>
        </li>
      </ul>
      <p v-else-if="picker.ready.value && !picker.result.isPending.value" class="text-sm text-text-muted">Nenhum insumo ativo encontrado.</p>
      <ul v-if="items.length > 0" class="flex flex-col gap-2" data-part="chosen-items">
        <li v-for="item in items" :key="item.id" class="flex items-center justify-between gap-3 rounded-xl border border-border px-3 py-2">
          <span class="text-sm text-text">{{ item.name }}</span>
          <BaseIconButton :icon="X" :label="`Tirar ${item.name}`" @click="items = items.filter((entry) => entry.id !== item.id)" />
        </li>
      </ul>
    </template>

    <p v-if="error" class="text-sm text-danger-text" role="alert" data-part="selection-error">{{ error }}</p>
    <p v-if="scope === 'items' && items.length > 0" data-part="scope-total" class="rounded-xl bg-surface-muted px-4 py-3 text-sm font-semibold text-text">
      {{ plural(items.length, 'insumo selecionado', 'insumos selecionados') }}
    </p>
    <p v-else-if="total" data-part="scope-total" class="rounded-xl bg-surface-muted px-4 py-3 text-sm font-semibold text-text">{{ total }}</p>
  </section>
</template>
