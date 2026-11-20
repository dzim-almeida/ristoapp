<script setup lang="ts">
import { computed, ref } from 'vue'

import { BaseButton, BaseCombobox, BaseField, type ComboboxOption } from '@/shared/components'

import type { LinkTarget } from '../composables/usePairing'
import { useProductOptions } from '../composables/useProductOptions'
import type { PairingProduct } from '../types'

const {
  product,
  disabled = false,
  invalid = false,
} = defineProps<{
  product: PairingProduct
  disabled?: boolean
  invalid?: boolean
}>()

// The page saves the link (frontend rule §2); the field only says what was chosen
const emit = defineEmits<{ choose: [target: LinkTarget] }>()

const IGNORE = 'ignore'
const search = ref('')
const options = useProductOptions(
  search,
  computed(() => !disabled),
)

/** "recipe:{id}", "resale:{id}", "unmarked:{id}" or "ignore". */
const choices = computed<ComboboxOption[]>(() => {
  const data = options.data.value
  return [
    { value: IGNORE, label: 'Ignorar', description: 'Não baixa estoque' },
    ...(data?.recipes ?? []).map((recipe) => ({
      value: `recipe:${recipe.id}`,
      label: recipe.name,
      description: `Ficha · ${recipe.code} · ${recipe.category}`,
    })),
    ...(data?.resale_items ?? []).map((item) => ({ value: `resale:${item.id}`, label: item.name, description: `Item de revenda · ${item.category}` })),
    ...(data?.unmarked_items ?? []).map((item) => ({
      value: `unmarked:${item.id}`,
      label: item.name,
      description: `Insumo, ainda não é de revenda · ${item.category}`,
    })),
  ]
})

// An item not marked yet waits for the explicit "Marcar como item de revenda e ligar" (D3)
const unmarked = ref<ComboboxOption | null>(null)

function choose(option: ComboboxOption | null): void {
  if (!option) return
  const [kind, id = ''] = option.value.split(':')
  unmarked.value = null
  if (kind === IGNORE) emit('choose', { target_kind: 'ignore' })
  else if (kind === 'recipe') emit('choose', { target_kind: 'recipe', recipe_id: id })
  else if (kind === 'resale') emit('choose', { target_kind: 'resale_item', item_id: id })
  else unmarked.value = { ...option, label: `Insumo: ${option.label}` }
}

function markAndLink(): void {
  if (!unmarked.value) return
  emit('choose', { target_kind: 'resale_item', item_id: unmarked.value.value.split(':')[1] ?? '', mark_as_resale: true })
}
</script>

<template>
  <div class="flex flex-col gap-1">
    <!-- The label stays for screen readers only: the table header already names the column -->
    <BaseField :label="`Ligar ${product.name} a`" class="[&>div:first-child>label]:sr-only">
    <BaseCombobox
      :model-value="unmarked"
      :options="choices"
      :search="search"
      :loading="options.isFetching.value"
      :disabled="disabled"
      :invalid="invalid"
      placeholder="Ficha, insumo ou Ignorar"
      empty-text="Nenhuma ficha ou insumo encontrado."
      @update:model-value="choose"
      @update:search="search = $event"
    />
    </BaseField>
    <div v-if="unmarked" data-part="unmarked" class="flex flex-col items-start gap-1 text-2xs text-amber">
      <span>Este insumo ainda não é de revenda.</span>
      <BaseButton variant="secondary" size="sm" :disabled="disabled" @click="markAndLink">Marcar como item de revenda e ligar</BaseButton>
    </div>
  </div>
</template>
