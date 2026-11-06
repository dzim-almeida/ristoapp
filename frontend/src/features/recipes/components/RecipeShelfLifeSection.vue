<script setup lang="ts">
import { ArrowDown, ArrowUp, Plus, Timer, X } from '@lucide/vue'
import { computed, nextTick, useTemplateRef } from 'vue'

import {
  BaseAlert,
  BaseBadge,
  BaseButton,
  BaseIconButton,
  BaseInput,
  BaseLink,
  BaseSectionHeader,
  BaseSelect,
  type SelectOption,
} from '@/shared/components'

import { CONSERVATION_MODES_ROUTE_NAME } from '../route'
import { formatShelfLife } from '../schemas/conservation-mode.schema'
import { describeHours, emptyShelfLine, RECIPE_LIMITS } from '../schemas/recipe-form.schema'
import type { ConservationModeOption, Recipe, ShelfLifeLineValues } from '../types'

const {
  options,
  saved = [],
  errors = {},
  listError,
  readonly = false,
  canManage = false,
} = defineProps<{
  /** Active modes of the company. */
  options: ConservationModeOption[]
  /** Lines of the saved recipe: names of modes inactivated after (still on the recipe). */
  saved?: Recipe['shelf_lives']
  /** Message by line (client or API). */
  errors?: Record<number, string>
  /** Message of the whole block (no line, SHELF_LIFE_REQUIRED). */
  listError?: string
  /** The cook reads only. */
  readonly?: boolean
  /** "Gerenciar modos" for the admin (decision 83). */
  canManage?: boolean
}>()

const lines = defineModel<ShelfLifeLineValues[]>('lines', { required: true })
const emit = defineEmits<{ touched: [index: number] }>()

const list = useTemplateRef<HTMLElement>('list')

const UNIT_OPTIONS: SelectOption[] = [
  { value: 'hours', label: 'horas' },
  { value: 'days', label: 'dias' },
]

interface ModeInfo {
  name: string
  range: string
  isActive: boolean
}

/** Every mode the block may show: the active ones and the saved ones (maybe inactive now). */
const modes = computed(() => {
  const map = new Map<string, ModeInfo>()
  for (const line of saved) {
    map.set(line.conservation_mode_id, { name: line.name, range: line.temperature_range, isActive: line.is_active })
  }
  for (const option of options) map.set(option.id, { name: option.name, range: option.temperature_range, isActive: true })
  return map
})

const modeLabel = (id: string | null): string => {
  const mode = id ? modes.value.get(id) : undefined
  if (!mode) return ''
  return `${mode.name} (${mode.range})${mode.isActive ? '' : ' · inativo'}`
}

/** The active modes not taken by another line, plus the line's own mode. */
function optionsFor(index: number): SelectOption[] {
  const taken = new Set(lines.value.filter((_, position) => position !== index).map((line) => line.modeId))
  const own = lines.value[index]?.modeId ?? null
  const result: SelectOption[] = options
    .filter((option) => !taken.has(option.id))
    .map((option) => ({ value: option.id, label: modeLabel(option.id) }))
  if (own && !result.some((option) => option.value === own)) result.unshift({ value: own, label: modeLabel(own) })
  return result
}

const canAdd = computed(
  () => lines.value.length === 0 || lines.value.length < Math.min(RECIPE_LIMITS.shelfLivesMax, options.length),
)

function update(index: number, patch: Partial<ShelfLifeLineValues>): void {
  lines.value = lines.value.map((line, position) => (position === index ? { ...line, ...patch } : line))
  emit('touched', index)
}

// Choosing a mode brings its default period and its ceiling (Tech-spec 11 §9.3)
function chooseMode(index: number, modeId: string | null): void {
  const option = options.find((candidate) => candidate.id === modeId)
  if (!option) {
    update(index, { modeId })
    return
  }
  update(index, {
    modeId: option.id,
    value: String(option.default_shelf_life.value),
    unit: option.default_shelf_life.unit,
    maxHours: option.max_shelf_life?.hours ?? null,
  })
}

async function add(): Promise<void> {
  lines.value = [...lines.value, emptyShelfLine()]
  await nextTick()
  list.value?.querySelector<HTMLElement>(`[data-line="${lines.value.length - 1}"] button`)?.focus()
}

function remove(index: number): void {
  lines.value = lines.value.filter((_, position) => position !== index)
  emit('touched', index)
}

// Buttons, not dragging: keyboard and tablet (D1)
function move(index: number, offset: -1 | 1): void {
  const target = index + offset
  if (target < 0 || target >= lines.value.length) return
  const next = [...lines.value]
  ;[next[index], next[target]] = [next[target]!, next[index]!]
  lines.value = next
}

const ceiling = (line: ShelfLifeLineValues): string => {
  if (!line.modeId) return '—'
  return line.maxHours === null ? 'Sem teto' : describeHours(line.maxHours)
}

const period = (line: ShelfLifeLineValues): string =>
  line.value ? formatShelfLife({ value: Number(line.value), unit: line.unit }) : '—'
</script>

<template>
  <section class="flex flex-col gap-5" aria-labelledby="recipe-shelf-life-title" data-field="shelfLives">
    <BaseSectionHeader
      id="recipe-shelf-life-title"
      title="Validade"
      description="Prazo por modo de conservação, contado da conclusão da produção. O primeiro modo vem marcado na conclusão."
      :icon="Timer"
    >
      <template v-if="canManage && !readonly" #aside>
        <BaseLink :to="{ name: CONSERVATION_MODES_ROUTE_NAME }" external size="sm">Gerenciar modos</BaseLink>
      </template>
    </BaseSectionHeader>

    <BaseAlert v-if="listError" tone="danger" live>{{ listError }}</BaseAlert>

    <div class="overflow-hidden rounded-xl border border-border">
      <div
        class="hidden grid-cols-[minmax(0,1fr)_14rem_7rem_6.5rem] gap-4 border-b border-divider bg-surface-muted px-4 py-2.5 text-xs font-semibold tracking-wider text-text-body uppercase md:grid"
        aria-hidden="true"
      >
        <span>Modo de conservação</span>
        <span>Prazo</span>
        <span>Teto do modo</span>
        <span />
      </div>

      <ol ref="list" class="divide-y divide-divider">
        <li
          v-for="(line, index) in lines"
          :key="index"
          data-part="shelf-life-line"
          :data-line="index"
          :class="[
            'grid gap-3 px-4 py-3 md:grid-cols-[minmax(0,1fr)_14rem_7rem_6.5rem] md:items-start md:gap-4',
            errors[index] && 'bg-danger-soft/50',
          ]"
        >
          <div class="flex min-w-0 flex-col gap-1.5">
            <p v-if="readonly" class="pt-2 text-sm font-medium text-text">{{ modeLabel(line.modeId) || '—' }}</p>
            <BaseSelect
              v-else
              :model-value="line.modeId"
              :options="optionsFor(index)"
              placeholder="Escolha o modo"
              :label="`Modo de conservação ${index + 1}`"
              :invalid="Boolean(errors[index]) && !line.modeId"
              @update:model-value="(value) => chooseMode(index, value)"
            />
            <BaseBadge v-if="index === 0" tone="info" size="sm" shape="pill" class="self-start">Padrão na conclusão</BaseBadge>
          </div>

          <div class="flex flex-col gap-1.5">
            <p v-if="readonly" class="pt-2 text-sm text-text">{{ period(line) }}</p>
            <div v-else class="flex gap-2">
              <BaseInput
                :model-value="line.value"
                :name="`shelfLives[${index}].value`"
                :aria-label="`Prazo do modo ${index + 1}`"
                inputmode="numeric"
                mask="####"
                autocomplete="off"
                align="end"
                :invalid="Boolean(errors[index]) && Boolean(line.modeId)"
                class="w-20 shrink-0"
                @update:model-value="(value) => update(index, { value: value ?? '' })"
              />
              <BaseSelect
                :model-value="line.unit"
                :options="UNIT_OPTIONS"
                :label="`Unidade do prazo do modo ${index + 1}`"
                class="min-w-0 flex-1"
                @update:model-value="(value) => update(index, { unit: value === 'hours' ? 'hours' : 'days' })"
              />
            </div>
            <p v-if="errors[index]" data-part="error" class="text-xs text-danger">{{ errors[index] }}</p>
          </div>

          <p class="flex items-center gap-2 text-sm text-text-body md:pt-2.5">
            <span class="text-xs font-semibold tracking-wider uppercase md:hidden">Teto do modo:</span>
            <span data-part="ceiling">{{ ceiling(line) }}</span>
          </p>

          <div v-if="!readonly" class="flex items-center justify-end gap-1 md:pt-1">
            <BaseIconButton :icon="ArrowUp" :label="`Mover modo ${index + 1} para cima`" :disabled="index === 0" @click="move(index, -1)" />
            <BaseIconButton
              :icon="ArrowDown"
              :label="`Mover modo ${index + 1} para baixo`"
              :disabled="index === lines.length - 1"
              @click="move(index, 1)"
            />
            <BaseIconButton :icon="X" :label="`Remover modo ${index + 1}`" hover-tone="brand" @click="remove(index)" />
          </div>
        </li>
        <li v-if="lines.length === 0" class="px-4 py-6 text-center text-sm text-text-muted">Nenhum modo nesta ficha.</li>
      </ol>
    </div>

    <div v-if="!readonly">
      <BaseButton variant="secondary" size="sm" :leading-icon="Plus" :disabled="!canAdd" @click="add">Adicionar modo</BaseButton>
    </div>

    <p class="text-xs text-text-muted">
      Sub-receita só salva com pelo menos um modo. Editar a validade não muda as ordens já abertas: elas copiaram os prazos na
      abertura.
    </p>
  </section>
</template>
