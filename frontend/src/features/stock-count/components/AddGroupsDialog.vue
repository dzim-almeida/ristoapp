<script setup lang="ts">
import { Plus, Search } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseBadge, BaseButton, BaseCheckbox, BaseDialog, BaseInput, BaseSkeleton } from '@/shared/components'

import { useGroupOptions } from '../composables/useGroupOptions'
import type { GroupOption } from '../types'

const { existingIds } = defineProps<{
  /** Groups already in the routine: shown disabled, "Já está na rotina". */
  existingIds: string[]
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{
  /** The chosen groups, in the order of the choice. */
  add: [groups: GroupOption[]]
  /** "Criar novo grupo": the screen keeps the form and goes to the group form (§9.5). */
  createGroup: []
}>()

const options = useGroupOptions()
const search = ref('')
const existing = computed(() => new Set(existingIds))

// GET /groups/options brings every active group (up to 200): the search runs here (§9.4)
const normalize = (text: string) => text.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase()
const results = computed(() => {
  const term = normalize(search.value.trim())
  const all = options.data.value ?? []
  return term ? all.filter((group) => normalize(`${group.name} ${group.description ?? ''}`).includes(term)) : all
})

const chosen = ref<GroupOption[]>([])
const isChosen = (group: GroupOption) => chosen.value.some((entry) => entry.id === group.id)
function toggle(group: GroupOption, value: boolean): void {
  chosen.value = value ? [...chosen.value, group] : chosen.value.filter((entry) => entry.id !== group.id)
}

const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`
const addLabel = computed(() => `Adicionar ${plural(chosen.value.length, 'grupo', 'grupos')}`)

function add(): void {
  if (chosen.value.length === 0) return
  emit('add', chosen.value)
  open.value = false
}

// Each opening starts clean
watch(open, (isOpen) => {
  if (isOpen) return
  chosen.value = []
  search.value = ''
})
</script>

<template>
  <BaseDialog v-model:open="open" title="Adicionar grupos" description="Escolha os grupos ativos que entram na rotina.">
    <div class="flex flex-col gap-4">
      <BaseInput
        v-model="search"
        type="search"
        :leading-icon="Search"
        placeholder="Buscar grupo por nome ou descrição..."
        aria-label="Buscar grupos"
        clearable
        clear-label="Limpar busca"
      />
      <div v-if="options.isPending.value" class="flex flex-col gap-2" aria-hidden="true">
        <BaseSkeleton v-for="n in 3" :key="n" width="w-full" height="h-12" />
      </div>
      <ul v-else-if="results.length > 0" class="flex max-h-80 flex-col divide-y divide-divider overflow-y-auto rounded-xl border border-border">
        <li v-for="group in results" :key="group.id" data-part="group-option" class="flex items-center gap-3 px-3 py-2.5">
          <BaseCheckbox
            :model-value="existing.has(group.id) || isChosen(group)"
            :disabled="existing.has(group.id)"
            class="min-w-0 flex-1"
            @update:model-value="toggle(group, $event)"
          >
            <span class="flex min-w-0 flex-col gap-0.5">
              <span class="font-medium text-text">{{ group.name }}</span>
              <span class="text-xs text-text-muted">{{ existing.has(group.id) ? 'Já está na rotina' : (group.description ?? '') }}</span>
            </span>
          </BaseCheckbox>
          <BaseBadge tone="brand" shape="pill" size="sm">{{ plural(group.item_count, 'insumo', 'insumos') }}</BaseBadge>
        </li>
      </ul>
      <p v-else class="py-6 text-center text-sm text-text-muted">Nenhum grupo ativo encontrado.</p>
    </div>

    <template #footer>
      <div class="flex w-full flex-wrap items-center justify-between gap-3">
        <BaseButton variant="ghost" size="sm" :leading-icon="Plus" @click="emit('createGroup')">Criar novo grupo</BaseButton>
        <div class="flex gap-3">
          <BaseButton variant="secondary" @click="open = false">Cancelar</BaseButton>
          <BaseButton :disabled="chosen.length === 0" @click="add">{{ addLabel }}</BaseButton>
        </div>
      </div>
    </template>
  </BaseDialog>
</template>
