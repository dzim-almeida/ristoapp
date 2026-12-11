<script setup lang="ts">
import { ArrowDown, ArrowUp, GripVertical, ListOrdered, PackagePlus, Search, Trash2 } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseButton, BaseConfirmDialog, BaseEmptyState, BaseIconButton, BaseInput } from '@/shared/components'

import { usePhone } from '../composables/useScreen'
import { INACTIVE_ITEM_MESSAGE } from '../schemas/group-form.schema'
import type { GroupFormItem } from '../types'

const { invalid = false } = defineProps<{
  /** A submit was tried with an empty list: the empty state turns red (frame 11). */
  invalid?: boolean
}>()

/** The ordered list: its order is the order of the count (decision 15). */
const items = defineModel<GroupFormItem[]>({ required: true })
const emit = defineEmits<{ add: [] }>()

const UNIT_LABELS: Record<string, string> = { l: 'L' }
const detail = (item: GroupFormItem) => `${item.category} · ${UNIT_LABELS[item.unit] ?? item.unit}`

// --- search: it filters what is seen, never the order nor the ordinals (§9.5) ----------------------
const term = ref('')
const normalize = (text: string) => text.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase()
const visible = computed(() => {
  const wanted = normalize(term.value.trim())
  return items.value.map((item, index) => ({ item, index })).filter(({ item }) => !wanted || normalize(item.name).includes(wanted))
})

// --- moving ------------------------------------------------------------------------------------------
const announcement = ref('')

function move(from: number, to: number): void {
  if (to < 0 || to >= items.value.length || from === to) return
  const next = [...items.value]
  const [moved] = next.splice(from, 1)
  next.splice(to, 0, moved!)
  items.value = next
  // Screen readers hear the new place of the item (§9.5)
  announcement.value = `${moved!.name} movido para a posição ${to + 1}.`
}

// Native drag and drop, no library (D2); the arrows are the way of the keyboard and of phones,
// where there is no dragging at all (Stock-Count 13)
const phone = usePhone()
const dragging = ref<number | null>(null)
const over = ref<number | null>(null)

function onDrop(index: number): void {
  if (dragging.value !== null) move(dragging.value, index)
  dragging.value = null
  over.value = null
}

function remove(index: number): void {
  items.value = items.value.filter((_, position) => position !== index)
}

// "Remover todos" asks first: it undoes the work of ordering (D6)
const confirmClear = ref(false)
function clearAll(): void {
  items.value = []
  confirmClear.value = false
}

const countText = computed(() => `${items.value.length} ${items.value.length === 1 ? 'insumo' : 'insumos'} no grupo`)
</script>

<template>
  <section aria-labelledby="group-items-title" class="flex flex-col gap-4">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <h2 id="group-items-title" class="text-base font-semibold text-text">Insumos do grupo</h2>
        <p class="mt-0.5 text-sm text-text-muted">Escolha os insumos e defina a ordem em que serão apresentados na contagem.</p>
      </div>
      <!-- Secondary: the only primary button of the form is the save (Stock-Count 14 §6.6) -->
      <BaseButton variant="secondary" :leading-icon="PackagePlus" class="w-full sm:w-auto" @click="emit('add')">Adicionar insumos</BaseButton>
    </div>

    <template v-if="items.length > 0">
      <div class="flex flex-wrap items-center gap-3">
        <BaseInput
          v-model="term"
          type="search"
          :leading-icon="Search"
          placeholder="Buscar na lista ordenada..."
          aria-label="Buscar na lista ordenada"
          clearable
          clear-label="Limpar busca"
          class="min-w-0 flex-1"
        />
        <BaseButton variant="ghost" size="sm" :leading-icon="Trash2" @click="confirmClear = true">Remover todos</BaseButton>
      </div>

      <ol class="flex flex-col divide-y divide-divider overflow-hidden rounded-xl border border-border" aria-labelledby="group-items-title">
        <li
          v-for="{ item, index } in visible"
          :key="item.id"
          data-part="item-row"
          :draggable="!phone"
          :class="[
            // The controls go under the name when the row is narrow (phone, frame 13)
            'flex flex-wrap items-center gap-x-3 gap-y-1 px-3 py-2.5 transition-colors motion-reduce:transition-none',
            !item.isActive ? 'bg-danger-soft' : over === index ? 'bg-highlight' : 'bg-surface',
            dragging === index && 'opacity-50',
          ]"
          @dragstart="dragging = index"
          @dragover.prevent="over = index"
          @dragleave="over = null"
          @drop.prevent="onDrop(index)"
          @dragend="dragging = null; over = null"
        >
          <!-- The handle shows only with a fine pointer and off the phone: there the arrows order (frame 13) -->
          <GripVertical v-if="!phone" data-part="drag-handle" class="hidden size-4 shrink-0 cursor-grab text-text-muted pointer-fine:block" aria-hidden="true" />
          <span data-part="ordinal" :class="['w-8 shrink-0 text-sm font-semibold tabular-nums', item.isActive ? 'text-text-muted' : 'text-text-body']">{{ index + 1 }}º</span>
          <span class="flex min-w-0 flex-1 basis-40 flex-col gap-0.5">
            <span data-part="item-name" class="truncate font-medium text-text" :title="item.name">{{ item.name }}</span>
            <span v-if="item.isActive" class="text-xs text-text-muted">{{ detail(item) }}</span>
            <span v-else data-part="inactive" class="text-xs font-semibold text-danger-text">{{ INACTIVE_ITEM_MESSAGE }}</span>
          </span>
          <span class="ml-auto flex shrink-0 items-center gap-1">
            <BaseIconButton :icon="ArrowUp" :label="`Mover ${item.name} para cima`" :disabled="index === 0" @click="move(index, index - 1)" />
            <BaseIconButton
              :icon="ArrowDown"
              :label="`Mover ${item.name} para baixo`"
              :disabled="index === items.length - 1"
              @click="move(index, index + 1)"
            />
            <BaseIconButton :icon="Trash2" :label="`Remover ${item.name}`" hover-tone="brand" @click="remove(index)" />
          </span>
        </li>
      </ol>
      <p v-if="visible.length === 0" class="text-sm text-text-muted">Nenhum insumo da lista corresponde à busca.</p>
      <p data-part="count" class="text-sm text-text-muted">{{ countText }}</p>
    </template>

    <div v-else :class="['rounded-xl border border-dashed', invalid ? 'border-danger bg-danger-soft' : 'border-border']">
      <BaseEmptyState title="Nenhum insumo no grupo" description="Adicione ao menos um insumo para poder salvar o grupo." :icon="ListOrdered" as="h3">
        <template #actions>
          <BaseButton variant="secondary" :leading-icon="PackagePlus" @click="emit('add')">Adicionar insumos</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <p class="sr-only" aria-live="polite">{{ announcement }}</p>

    <BaseConfirmDialog v-model:open="confirmClear" title="Remover todos os insumos do grupo?" confirm-label="Remover todos" tone="danger" @confirm="clearAll">
      A ordem definida também se perde. Você pode adicionar os insumos de novo depois.
    </BaseConfirmDialog>
  </section>
</template>
