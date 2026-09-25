<script setup lang="ts">
import { Eye, EyeOff, Lock } from '@lucide/vue'
import { computed, inject, ref, useAttrs, useId } from 'vue'

import BaseInput from '../BaseInput/BaseInput.vue'
import { FIELD_CONTEXT } from '../BaseField/field-context'

// autocomplete is required by the screen: current-password (login) or
// new-password (registration), so password managers can help.
defineOptions({ inheritAttrs: false })

withDefaults(
  defineProps<{
    invalid?: boolean
    disabled?: boolean
    readonly?: boolean
  }>(),
  { invalid: false, disabled: false, readonly: false },
)

const model = defineModel<string>()

const attrs = useAttrs()
const field = inject(FIELD_CONTEXT, null)
const fallbackId = useId()
// The eye button needs the input id (aria-controls), also outside a BaseField
const inputId = computed(() => (attrs.id as string | undefined) ?? field?.inputId ?? fallbackId)

const visible = ref(false)

/** Masks the password again; the screen calls it on submit. */
function hide(): void {
  visible.value = false
}

defineExpose({ hide })
</script>

<template>
  <BaseInput
    v-bind="attrs"
    :id="inputId"
    v-model="model"
    :type="visible ? 'text' : 'password'"
    :leading-icon="Lock"
    :invalid="invalid"
    :disabled="disabled"
    :readonly="readonly"
  >
    <template #trailing>
      <button
        type="button"
        :aria-label="visible ? 'Ocultar senha' : 'Mostrar senha'"
        :aria-pressed="visible"
        :aria-controls="inputId"
        :disabled="disabled"
        class="flex size-11 items-center justify-center rounded-lg text-placeholder transition-colors hover:text-text-body focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none disabled:cursor-not-allowed"
        @click="visible = !visible"
      >
        <component :is="visible ? EyeOff : Eye" class="size-4.5" aria-hidden="true" />
      </button>
    </template>
  </BaseInput>
</template>
