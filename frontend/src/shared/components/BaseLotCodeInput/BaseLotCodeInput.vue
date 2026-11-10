<script setup lang="ts">
import { computed, useId } from 'vue'

import BaseField from '../BaseField/BaseField.vue'
import BaseInput from '../BaseInput/BaseInput.vue'

withDefaults(
  defineProps<{
    /** Error under the field ("Nenhum lote com este código"). */
    error?: string
    disabled?: boolean
  }>(),
  { disabled: false },
)

/** Year prefix of the code (decision 60): kept apart so the screen keeps it between reads (D3). */
const prefix = defineModel<string>('prefix', { default: () => `OP-${new Date().getFullYear()}-` })
/** Number of the code: digits only, up to six. */
const number = defineModel<string>('number', { default: '' })

const emit = defineEmits<{ submit: [code: string] }>()

defineSlots<{
  /**
   * Button at the end of the row ("Buscar"): the action belongs to the feature. `submit` is the
   * Enter of the fields: the code as shown, with the default prefix the parent may not hold yet
   * (production review R16).
   */
  append?(props: { submit: () => void }): unknown
}>()

const MAX_DIGITS = 6
const prefixId = `${useId()}-prefix`

const numberText = computed({
  get: () => number.value,
  set: (value: string | undefined) => {
    number.value = (value ?? '').replace(/\D/g, '').slice(0, MAX_DIGITS)
  },
})

function submit(): void {
  if (!number.value) return
  emit('submit', `${prefix.value.trim()}${number.value}`)
}

// Touching the prefix selects it: a lot from another year is typed over it
function selectAll(event: FocusEvent): void {
  ;(event.target as HTMLInputElement).select()
}
</script>

<template>
  <BaseField label="Código do lote" hint="O prefixo vem com o ano atual; edite para lotes de outro ano" :error="error">
    <div class="flex items-start gap-2">
      <BaseInput
        :id="prefixId"
        v-model="prefix"
        aria-label="Prefixo do código"
        autocomplete="off"
        autocapitalize="characters"
        spellcheck="false"
        monospace
        :disabled="disabled"
        class="w-32 shrink-0"
        @focus="selectAll"
        @keydown.enter.prevent="submit"
      />
      <BaseInput
        v-model="numberText"
        mask="######"
        inputmode="numeric"
        autocomplete="off"
        placeholder="084"
        monospace
        :disabled="disabled"
        class="min-w-0 flex-1"
        @keydown.enter.prevent="submit"
      />
      <slot name="append" :submit="submit" />
    </div>
  </BaseField>
</template>
