<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseBadge, BaseButton, BaseCheckbox, BaseDialog, BaseInput, BaseSelect, BaseSkeleton, type SelectOption } from '@/shared/components'

import { ITEM_SEARCH_SIZE, ITEM_TYPE_LABELS, ITEM_TYPE_OPTIONS, ITEM_TYPE_TONES } from '../constants'
import { useCategoryOptions } from '../composables/useCategoryOptions'
import { useItemPicker } from '../composables/useItemPicker'
import type { ItemOption, ItemTypeFilter } from '../types'

const { groupName, existingIds } = defineProps<{
  /** "Selecione os insumos ativos que entram em {nome do grupo}." */
  groupName: string
  /** Items already in the list: shown disabled, "Já está no grupo". */
  existingIds: string[]
}>()

const open = defineModel<boolean>('open', { default: false })
/** The chosen items, in the order of the choice; they go to the end of the list (§9.4). */
const emit = defineEmits<{ add: [items: ItemOption[]] }>()

const picker = useItemPicker(open)
const categories = useCategoryOptions()
const categoryOptions = computed<SelectOption[]>(() => [
  { value: null, label: 'Categoria' },
  ...(categories.data.value ?? []).map((category) => ({ value: category.id, label: category.name })),
])

const results = computed(() => (picker.ready.value ? (picker.result.data.value?.data ?? []) : []))
const total = computed(() => picker.result.data.value?.meta.total_items ?? 0)
const existing = computed(() => new Set(existingIds))
const eligible = computed(() => results.value.filter((item) => !existing.value.has(item.id)))

// The choice keeps its order: an array, not a set
const chosen = ref<ItemOption[]>([])
const isChosen = (item: ItemOption) => chosen.value.some((entry) => entry.id === item.id)

function toggle(item: ItemOption, value: boolean): void {
  chosen.value = value ? [...chosen.value, item] : chosen.value.filter((entry) => entry.id !== item.id)
}

/** "Selecionar os N resultados": every loaded result not in the group yet. */
const allChosen = computed(() => eligible.value.length > 0 && eligible.value.every(isChosen))
function toggleAll(value: boolean): void {
  const missing = eligible.value.filter((item) => !isChosen(item))
  chosen.value = value ? [...chosen.value, ...missing] : chosen.value.filter((entry) => !eligible.value.some((item) => item.id === entry.id))
}

const itemType = (item: ItemOption): ItemTypeFilter => (item.is_resale ? 'resale' : item.kind === 'semi_prepared' ? 'semi_prepared' : 'raw')
const UNIT_LABELS: Record<string, string> = { l: 'L' }
const detail = (item: ItemOption) => `${item.category.name} · ${UNIT_LABELS[item.unit] ?? item.unit}`
const addLabel = computed(() => `Adicionar ${chosen.value.length} ${chosen.value.length === 1 ? 'insumo' : 'insumos'}`)

function add(): void {
  if (chosen.value.length === 0) return
  emit('add', chosen.value)
  open.value = false
}

// Each opening starts clean
watch(open, (isOpen) => {
  if (isOpen) return
  chosen.value = []
  picker.reset()
})
</script>

<template>
  <BaseDialog v-model:open="open" title="Adicionar insumos" :description="`Selecione os insumos ativos que entram em ${groupName || 'este grupo'}.`" size="lg">
    <div class="flex flex-col gap-4">
      <BaseInput
        v-model="picker.search.value"
        type="search"
        :leading-icon="Search"
        placeholder="Buscar por nome, categoria ou código..."
        aria-label="Buscar insumos"
        clearable
        clear-label="Limpar busca"
      />
      <div class="flex flex-wrap items-center gap-3">
        <BaseSelect
          :model-value="picker.categoryId.value"
          :options="categoryOptions"
          label="Filtrar por categoria"
          :highlighted="picker.categoryId.value !== null"
          class="min-w-40 flex-1 sm:flex-none"
          @update:model-value="picker.categoryId.value = $event as string | null"
        />
        <BaseSelect
          :model-value="picker.type.value"
          :options="ITEM_TYPE_OPTIONS"
          label="Filtrar por tipo"
          :highlighted="picker.type.value !== null"
          class="min-w-40 flex-1 sm:flex-none"
          @update:model-value="picker.type.value = $event as ItemTypeFilter | null"
        />
        <BaseButton variant="ghost" size="sm" @click="picker.clearFilters()">Limpar filtros</BaseButton>
      </div>

      <p v-if="!picker.ready.value" class="text-sm text-text-muted">Digite ao menos 2 letras ou escolha um filtro para ver os insumos.</p>
      <div v-else-if="picker.result.isPending.value" class="flex flex-col gap-2" aria-hidden="true">
        <BaseSkeleton v-for="n in 4" :key="n" width="w-full" height="h-10" />
      </div>
      <template v-else>
        <div v-if="results.length > 0" class="flex flex-wrap items-center justify-between gap-3">
          <BaseCheckbox :model-value="allChosen" :disabled="eligible.length === 0" @update:model-value="toggleAll">
            Selecionar os {{ results.length }} resultados
          </BaseCheckbox>
          <span class="text-sm font-semibold text-text" aria-live="polite">{{ chosen.length }} selecionados</span>
        </div>
        <p v-if="total > ITEM_SEARCH_SIZE" class="text-sm text-amber">Mostrando os 100 primeiros. Refine a busca.</p>
        <ul v-if="results.length > 0" class="flex max-h-80 flex-col divide-y divide-divider overflow-y-auto rounded-xl border border-border">
          <li v-for="item in results" :key="item.id" data-part="result" class="flex items-center gap-3 px-3 py-2.5">
            <BaseCheckbox
              :model-value="existing.has(item.id) || isChosen(item)"
              :disabled="existing.has(item.id)"
              class="min-w-0 flex-1"
              @update:model-value="toggle(item, $event)"
            >
              <span class="flex min-w-0 flex-col gap-0.5">
                <span class="flex flex-wrap items-center gap-2">
                  <span class="font-medium text-text">{{ item.name }}</span>
                  <BaseBadge :tone="ITEM_TYPE_TONES[itemType(item)]" shape="pill" size="sm">{{ ITEM_TYPE_LABELS[itemType(item)] }}</BaseBadge>
                </span>
                <span class="text-xs text-text-muted">{{ existing.has(item.id) ? 'Já está no grupo' : detail(item) }}</span>
              </span>
            </BaseCheckbox>
          </li>
        </ul>
        <p v-else class="py-6 text-center text-sm text-text-muted">Nenhum insumo ativo encontrado.</p>
      </template>
    </div>

    <template #footer>
      <div class="flex w-full flex-wrap items-center justify-between gap-3">
        <p class="text-xs text-text-muted">Os insumos entram no fim da lista; você ajusta a ordem depois.</p>
        <div class="flex gap-3">
          <BaseButton variant="secondary" @click="open = false">Cancelar</BaseButton>
          <BaseButton :disabled="chosen.length === 0" @click="add">{{ addLabel }}</BaseButton>
        </div>
      </div>
    </template>
  </BaseDialog>
</template>
