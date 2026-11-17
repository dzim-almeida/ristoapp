<script setup lang="ts">
import { computed, ref, useId, watch } from 'vue'

const PIN_LENGTH = 4

const {
  label,
  error = false,
  disabled = false,
  onScreenPad = false,
} = defineProps<{
  /** Accessible name ("PIN de Marcos", "Novo PIN"). */
  label: string
  error?: boolean
  disabled?: boolean
  /** The on-screen PinPad types here: the system keyboard stays closed (inputmode none). */
  onScreenPad?: boolean
}>()

/** Up to four digits, never anything else. */
const model = defineModel<string>({ default: '' })

const emit = defineEmits<{ complete: [pin: string] }>()

const input = ref<HTMLInputElement>()
const statusId = useId()

const filled = computed(() => model.value.length)
const status = computed(() =>
  filled.value === 0 ? `Nenhum dígito de ${PIN_LENGTH}` : `Dígito ${filled.value} de ${PIN_LENGTH}`,
)

function onInput(event: Event): void {
  const element = event.target as HTMLInputElement
  const digits = element.value.replace(/\D/g, '').slice(0, PIN_LENGTH)
  element.value = digits // a letter never shows, not even for a frame
  model.value = digits
}

// Typed or set by the pad: the fourth digit completes either way
watch(model, (value, previous) => {
  if (value.length === PIN_LENGTH && previous.length !== PIN_LENGTH) emit('complete', value)
})

defineExpose({ focus: () => input.value?.focus() })
</script>

<template>
  <div
    class="relative inline-flex items-center justify-center gap-4.5 rounded-xl px-3 py-3 focus-within:ring-4 focus-within:ring-focus-ring"
    :class="{ 'opacity-50': disabled }"
  >
    <span
      v-for="index in PIN_LENGTH"
      :key="index"
      aria-hidden="true"
      class="size-4.5 rounded-full border-2 transition-colors"
      :class="
        error
          ? 'border-danger bg-danger-soft'
          : index <= filled
            ? 'border-text bg-text'
            : 'border-border-strong bg-surface-subtle'
      "
    />
    <!-- The real field covers the dots: it takes the focus, the physical keyboard and paste -->
    <input
      ref="input"
      :value="model"
      type="password"
      :inputmode="onScreenPad ? 'none' : 'numeric'"
      pattern="[0-9]*"
      autocomplete="off"
      :maxlength="PIN_LENGTH"
      :aria-label="label"
      :aria-describedby="statusId"
      :aria-invalid="error || undefined"
      :disabled="disabled"
      class="absolute inset-0 size-full cursor-text rounded-xl bg-transparent text-transparent caret-transparent opacity-0 focus:outline-none disabled:cursor-not-allowed"
      @input="onInput"
    />
    <span :id="statusId" class="sr-only" aria-live="polite">{{ status }}</span>
  </div>
</template>
