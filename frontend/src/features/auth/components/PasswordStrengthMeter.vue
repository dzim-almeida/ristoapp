<script setup lang="ts">
import { computed } from 'vue'

import { passwordStrength, type StrengthLevel } from '../utils'

const props = withDefaults(
  defineProps<{
    password: string
    /** Personal data (name, e-mail local part, trade name): passwords containing it are weak. */
    context?: string[]
  }>(),
  { context: () => [] },
)

const LEVELS: Record<Exclude<StrengthLevel, 0>, { label: string; color: string }> = {
  1: { label: 'Fraca', color: 'bg-strength-weak' },
  2: { label: 'Média', color: 'bg-strength-fair' },
  3: { label: 'Forte', color: 'bg-success' },
  4: { label: 'Muito forte', color: 'bg-success' },
}

const level = computed(() => passwordStrength(props.password, props.context))
const current = computed(() => (level.value === 0 ? null : LEVELS[level.value]))
</script>

<template>
  <div class="flex items-center gap-3">
    <!-- The bars are decorative: the text carries the information, not the color -->
    <div data-part="bars" class="flex flex-1 gap-1.5" aria-hidden="true">
      <span
        v-for="bar in 4"
        :key="bar"
        data-part="bar"
        :data-filled="bar <= level"
        :class="['h-1 flex-1 rounded-full', bar <= level && current ? current.color : 'bg-border']"
      />
    </div>
    <!-- Polite live region: it only changes when the level changes, so screen
         readers do not repeat it on every keystroke -->
    <span aria-live="polite" class="min-w-14 text-right text-2xs text-text-muted"
      ><template v-if="current"><span class="sr-only">Força da senha: </span>{{ current.label }}</template></span
    >
  </div>
</template>
