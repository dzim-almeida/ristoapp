<script setup lang="ts">
import { ArrowLeft, Search } from '@lucide/vue'
import { computed, nextTick, ref, useId } from 'vue'

import BaseAvatar from '../BaseAvatar/BaseAvatar.vue'
import BaseButton from '../BaseButton/BaseButton.vue'
import BaseInput from '../BaseInput/BaseInput.vue'
import { searchable, type OperatorOption } from '../OperatorStrip/types'

const { options } = defineProps<{
  /** The whole list, in the caller's order (LIFO of the device). */
  options: OperatorOption[]
}>()

const model = defineModel<string | null>({ default: null })
const emit = defineEmits<{ back: [] }>()

defineSlots<{ empty?(): unknown }>()

const search = ref('')
const listId = useId()
const list = ref<HTMLElement>()

const shown = computed(() => {
  const term = searchable(search.value)
  return term ? options.filter((option) => searchable(option.name).includes(term)) : options
})
const count = computed(() => `Mostrando ${shown.value.length} de ${options.length}`)

const activeIndex = ref(0)

function choose(option: OperatorOption): void {
  if (option.disabled) return
  model.value = option.id
}

function focusAt(index: number): void {
  activeIndex.value = Math.max(0, Math.min(index, shown.value.length - 1))
  nextTick(() => list.value?.querySelectorAll<HTMLElement>('[role="option"]')[activeIndex.value]?.focus())
}

// Arrow keys walk the list in reading order; Home and End jump to the ends
function onKeydown(event: KeyboardEvent, index: number): void {
  const moves: Record<string, number> = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }
  if (event.key in moves) {
    event.preventDefault()
    focusAt(index + moves[event.key]!)
  } else if (event.key === 'Home' || event.key === 'End') {
    event.preventDefault()
    focusAt(event.key === 'Home' ? 0 : shown.value.length - 1)
  } else if (event.key === 'Enter' || event.key === ' ') {
    event.preventDefault()
    choose(shown.value[index]!)
  }
}
</script>

<template>
  <div class="flex min-w-0 flex-col gap-4">
    <div class="flex items-center gap-3">
      <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="emit('back')">Voltar</BaseButton>
      <BaseInput
        v-model="search"
        type="search"
        :leading-icon="Search"
        placeholder="Buscar cozinheiro"
        aria-label="Buscar cozinheiro"
        :aria-controls="listId"
        clearable
        clear-label="Limpar busca"
        class="min-w-0 flex-1"
      />
    </div>
    <div v-if="options.length === 0">
      <slot name="empty" />
    </div>
    <template v-else>
      <p class="text-xs text-text-muted" aria-live="polite">{{ count }}</p>
      <ul
        :id="listId"
        ref="list"
        role="listbox"
        aria-label="Cozinheiros"
        class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3"
      >
        <li
          v-for="(option, index) in shown"
          :key="option.id"
          role="option"
          :aria-selected="model === option.id"
          :aria-disabled="option.disabled || undefined"
          :tabindex="index === activeIndex ? 0 : -1"
          class="flex min-h-16 min-w-0 cursor-pointer items-center gap-3 rounded-xl border bg-surface px-4 py-3 transition-colors focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          :class="[
            model === option.id ? 'border-primary bg-highlight' : 'border-border hover:border-border-strong',
            option.disabled ? 'cursor-not-allowed opacity-50 hover:border-border' : '',
          ]"
          @click="choose(option)"
          @focus="activeIndex = index"
          @keydown="onKeydown($event, index)"
        >
          <BaseAvatar :name="option.name" :tone="model === option.id ? 'brand' : 'neutral'" />
          <span class="flex min-w-0 flex-col">
            <span class="line-clamp-2 text-sm font-semibold break-words text-text">{{ option.name }}</span>
            <!-- Wraps instead of truncating: the countdown is the information ("bloqueado, 4:32") -->
            <span v-if="option.disabled && option.hint" class="text-xs leading-snug break-words text-text-muted">{{ option.hint }}</span>
          </span>
        </li>
      </ul>
    </template>
  </div>
</template>
