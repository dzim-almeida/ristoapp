<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseCheckbox } from '@/shared/components'
import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import type { MissingValue } from '../types'

// The products without value of the review, with the box that says the revenue is right without them
// (Sales 32 §8.3; decisions 234 and 236). Not marking it does not stop the posting
const SHOWN = 5

const { missing, revenue } = defineProps<{
  missing: MissingValue
  /** The revenue read, as decimal text. */
  revenue: string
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
const lines = computed(() =>
  (all.value ? missing.products : missing.products.slice(0, SHOWN)).map((product) => ({
    code: product.code,
    text: `${product.name} · ${formatDecimal(product.quantity, { maxPlaces: 3 })} un${product.unread ? ' · valor não lido no arquivo' : ''}`,
  })),
)
const hidden = computed(() => !all.value && missing.products.length > SHOWN)
// The API names up to 20
const beyond = computed(() => (hidden.value ? 0 : missing.count - missing.products.length))
</script>

<template>
  <BaseAlert tone="warning" live :title="title" data-part="missing-value">
    <p>{{ explanation }}</p>
    <ul class="mt-2 list-disc pl-5">
      <li v-for="line in lines" :key="line.code">{{ line.text }}</li>
    </ul>
    <p v-if="beyond > 0" class="mt-1 pl-5">e mais {{ beyond }}</p>
    <BaseButton v-if="hidden" variant="ghost" size="sm" class="mt-1" @click="all = true">Ver todos ({{ missing.count }})</BaseButton>
    <div class="mt-2">
      <BaseCheckbox v-model="confirmed" hint="Os produtos em branco não serão perguntados de novo.">
        O faturamento está certo sem eles
      </BaseCheckbox>
    </div>
    <p class="mt-2 text-xs">Você pode lançar sem confirmar. O faturamento desses dias fica a confirmar no lançamento.</p>
  </BaseAlert>
</template>
