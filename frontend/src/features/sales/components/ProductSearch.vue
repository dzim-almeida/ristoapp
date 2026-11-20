<script setup lang="ts">
import { Check } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseButton, BaseCombobox, BaseField, type ComboboxOption } from '@/shared/components'

import { useProductOptions } from '../composables/useProductOptions'
import { MANUAL_SEARCH_MIN, PRODUCT_GROUP_LABELS } from '../constants'
import type { ManualLine, ProductOption } from '../types'
import { isAdded, optionSubtitle } from '../utils'

const { lines, marking = null, error = null } = defineProps<{
  /** What is already in the list: those options show "Já adicionado". */
  lines: ManualLine[]
  /** The id of the item being marked as resale. */
  marking?: string | null
  /** The marking failed (§6). */
  error?: string | null
}>()

// The panel adds (and marks) the option: the search only says which one
const emit = defineEmits<{ add: [option: ProductOption] }>()

const search = ref('')
// A term shorter than the minimum lists the first options of each group (§6)
const term = computed(() => (search.value.trim().length >= MANUAL_SEARCH_MIN ? search.value : ''))
const results = useProductOptions(
  term,
  computed(() => true),
)

const products = computed<ProductOption[]>(() => {
  const data = results.data.value
  if (!data) return []
  return [
    ...data.recipes.map((recipe) => ({ group: 'recipe' as const, id: recipe.id, name: recipe.name, subtitle: optionSubtitle(recipe), markable: false })),
    ...data.resale_items.map((item) => ({ group: 'resale_item' as const, id: item.id, name: item.name, subtitle: optionSubtitle(item), markable: false })),
    ...data.unmarked_items.map((item) => ({ group: 'unmarked' as const, id: item.id, name: item.name, subtitle: optionSubtitle(item), markable: true })),
  ]
})

const valueOf = (product: ProductOption) => `${product.group}:${product.id}`
const byValue = computed(() => new Map(products.value.map((product) => [valueOf(product), product])))
const added = (product: ProductOption) => product.group !== 'unmarked' && isAdded(lines, product.group, product.id)

const options = computed<ComboboxOption[]>(() =>
  products.value.map((product) => ({
    value: valueOf(product),
    label: product.name,
    description: product.subtitle,
    group: PRODUCT_GROUP_LABELS[product.group],
    disabled: added(product) || product.id === marking,
  })),
)

const failed = computed(() => results.isError.value && !results.data.value)
const emptyText = computed(() => `Nenhum resultado para "${search.value.trim()}".`)

function choose(option: ComboboxOption | null): void {
  const product = option ? byValue.value.get(option.value) : undefined
  if (!product || added(product) || marking) return
  search.value = ''
  emit('add', product)
}
</script>

<template>
  <div class="flex w-full flex-col gap-1.5 md:w-130">
    <!-- The table below names what is searched: the label is for screen readers only -->
    <BaseField label="Pesquisar pratos e itens de revenda" class="[&>div:first-child>label]:sr-only">
      <BaseCombobox
        :model-value="null"
        :options="options"
        :search="search"
        :loading="results.isFetching.value && !results.data.value"
        :empty-text="emptyText"
        hint="Nenhum prato ou item de revenda cadastrado."
        placeholder="Pesquisar pratos e itens de revenda"
        search-only
        @update:model-value="choose"
        @update:search="search = $event"
      >
        <template #option="{ option }">
          <div class="flex min-w-0 flex-1 flex-col">
            <span :class="['truncate font-medium', option.disabled ? 'text-text-muted' : '']">{{ option.label }}</span>
            <span
              data-part="description"
              :class="['truncate text-2xs', option.value.startsWith('unmarked:') ? 'text-amber' : 'text-text-muted']"
            >
              {{ option.description }}
            </span>
          </div>
          <span v-if="option.disabled && option.value.startsWith('unmarked:')" class="text-2xs text-text-muted">Marcando...</span>
          <span v-else-if="option.disabled" data-part="added" class="flex shrink-0 items-center gap-1 text-2xs text-text-muted">
            <Check class="size-3.5 text-success" aria-hidden="true" />
            Já adicionado
          </span>
          <span v-else-if="option.value.startsWith('unmarked:')" data-part="mark" class="shrink-0 text-2xs font-semibold text-amber underline">
            Marcar como revenda e adicionar
          </span>
          <span v-else data-part="enter-hint" class="hidden shrink-0 text-2xs text-text-muted sm:group-data-highlighted:inline">
            Enter para adicionar
          </span>
        </template>
        <template v-if="failed" #status>
          <div class="flex flex-wrap items-center justify-between gap-2">
            <span>Não foi possível pesquisar.</span>
            <BaseButton variant="ghost" size="sm" @click="results.refetch()">Tentar novamente</BaseButton>
          </div>
        </template>
      </BaseCombobox>
    </BaseField>
    <p v-if="error" role="alert" data-part="mark-error" class="text-xs text-danger">{{ error }}</p>
  </div>
</template>
