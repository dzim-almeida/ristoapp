<script setup lang="ts">
import { CurrencyDisplay, useCurrencyInput } from 'vue-currency-input'
import { watch } from 'vue'

import BaseInput from '../BaseInput/BaseInput.vue'

const props = withDefaults(
  defineProps<{
    /** Maximum decimal places the user can type. */
    places?: number
    /** Always shows every place ("129,00"), as money. Otherwise "1,5" stays "1,5". */
    fixed?: boolean
    /** Text at the right inside the field ("R$", "KG"). Decorative: the label says the unit. */
    suffix?: string
    /** Text aligned to the right (short fields, as the package factor). */
    alignEnd?: boolean
    invalid?: boolean
    disabled?: boolean
    readonly?: boolean
  }>(),
  { places: 2, fixed: false, alignEnd: false, invalid: false, disabled: false, readonly: false },
)

/** Fixed-point decimal text ("1.500", "129.00"), or null when empty (api-contract §3). */
const model = defineModel<string | null>({ default: null })

// pt-BR mask (thousands, comma, places) by vue-currency-input; the currency is required by the
// library and never shown. No max while typing: zod and the API report it (UI-05 D3).
const { inputRef, formattedValue, numberValue, setValue } = useCurrencyInput(
  {
    currency: 'BRL',
    currencyDisplay: CurrencyDisplay.hidden,
    locale: 'pt-BR',
    precision: props.fixed ? props.places : { min: 0, max: props.places },
    valueRange: { min: 0 },
    hideGroupingSeparatorOnFocus: false,
  },
  false,
)

// The library finds the <input> inside the BaseInput it receives (UI-05 §6.2)
function bindInput(component: unknown) {
  inputRef.value = component
}

const toText = (value: number | null): string | null => (value === null ? null : value.toFixed(props.places))

// The number -> text conversion happens only here (UI-05 D1)
watch(numberValue, (value) => {
  const text = toText(value)
  if (text !== model.value) model.value = text
})

// The library owns the text: BaseInput gets the formatted value and its own v-model events
// are ignored, so a re-render without focus never clears the field (UI-05 D2, case 12).

// A value from outside: Number only positions it in the field, no arithmetic
watch(
  model,
  (value) => {
    if (value !== toText(numberValue.value)) setValue(value === null ? null : Number(value))
  },
  { immediate: true },
)
</script>

<template>
  <BaseInput
    :ref="bindInput"
    :model-value="formattedValue ?? ''"
    type="text"
    inputmode="decimal"
    autocomplete="off"
    trailing-space="icon"
    :invalid="invalid"
    :disabled="disabled"
    :readonly="readonly"
    :align="alignEnd ? 'end' : 'start'"
  >
    <template v-if="suffix" #trailing>
      <!-- text-body on the disabled background, where text-muted falls below 4.5:1 (axe) -->
      <span
        data-part="suffix"
        aria-hidden="true"
        :class="['pr-3.5 text-xs font-semibold uppercase', disabled ? 'text-text-body' : 'text-text-muted']"
      >
        {{ suffix }}
      </span>
    </template>
  </BaseInput>
</template>
