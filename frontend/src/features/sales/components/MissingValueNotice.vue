<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseCheckbox } from '@/shared/components'
import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import type { MissingValue } from '../types'
import WholeText from './WholeText.vue'

// The products without value of the review, with the box that says the revenue is right without them
// (Sales 32 §8.3; decisions 234 and 236). Not marking it does not stop the posting
const SHOWN = 5

const { missing, revenue, unreadValues = {} } = defineProps<{
  missing: MissingValue
  /** The revenue read, as decimal text. */
  revenue: string
  /** What the file had in the values not read, by the code of the product. */
  unreadValues?: Record<string, string>
}>()

const confirmed = defineModel<boolean>('confirmed', { default: false })

const all = ref(false)
// Another list asks again: the admin confirms only what he is seeing
watch(
  () => JSON.stringify([missing.count, missing.products]),
  () => {
    confirmed.value = false
    all.value = false
  },
)

const one = computed(() => missing.count === 1)
const title = computed(() => (one.value ? '1 produto está sem valor de venda' : `${missing.count} produtos estão sem valor de venda`))
const explanation = computed(() => {
  const left = one.value ? 'esse produto. Confirme se ele é vendido' : 'esses produtos. Confirme se eles são vendidos'
  return `O faturamento lido, ${formatMoney(revenue)}, não inclui ${left} sem valor, como itens de rodízio e brindes.`
})
const unreadText = (code: string) => ` · valor não lido no arquivo${unreadValues[code] === undefined ? '' : `: “${unreadValues[code]}”`}`
const hasUnread = computed(() => missing.products.some((product) => product.unread))
/** The box is remembered only for the blank ones: an unread value always asks again (decision 236). */
const remembered = computed(() => missing.count > missing.products.length || missing.products.some((product) => !product.unread))
const lines = computed(() =>
  (all.value ? missing.products : missing.products.slice(0, SHOWN)).map((product) => ({
    code: product.code,
    text: `${product.name} · ${formatDecimal(product.quantity, { maxPlaces: 3 })} un${product.unread ? unreadText(product.code) : ''}`,
  })),
)
const hidden = computed(() => !all.value && missing.products.length > SHOWN)
// The API names up to 20
const beyond = computed(() => (hidden.value ? 0 : missing.count - missing.products.length))
</script>

<template>
  <BaseAlert tone="warning" live :title="title" data-part="missing-value">
    <p><WholeText :text="explanation" /></p>
    <ul class="mt-2 list-disc gap-x-10 pl-5 lg:columns-2">
      <li v-for="line in lines" :key="line.code">{{ line.text }}</li>
    </ul>
    <p v-if="beyond > 0" class="mt-1 pl-5">e mais {{ beyond }}</p>
    <BaseButton v-if="hidden" variant="ghost" size="sm" class="mt-1 -ml-3" @click="all = true">Ver todos ({{ missing.count }})</BaseButton>
    <p v-if="hasUnread" class="mt-2">Corrija o valor no arquivo e envie de novo, ou confirme abaixo.</p>
    <div class="mt-2">
      <BaseCheckbox v-model="confirmed" :hint="remembered ? 'Os produtos em branco não serão perguntados de novo.' : undefined">
        O faturamento está certo sem {{ one ? 'ele' : 'eles' }}
      </BaseCheckbox>
    </div>
    <p class="mt-2 text-xs">Você pode lançar sem confirmar. O faturamento desses dias fica a confirmar no lançamento.</p>
  </BaseAlert>
</template>
