<script setup lang="ts">
import { ArrowLeftRight, Ban, Check, Link2, Undo2 } from '@lucide/vue'
import { computed } from 'vue'

import { BaseButton } from '@/shared/components'

import type { PairingProduct } from '../types'

// The actions of a product, on its row and on its card (Sales 36 §8): three fixed places in the
// table, so the column lines up (Sales 19 D1, D2); on a phone, "Aceitar" takes the whole width
const {
  product,
  busy = false,
  picking = false,
  layout = 'row',
} = defineProps<{
  product: PairingProduct
  busy?: boolean
  /** Its search is open ("Escolher" or "Trocar"). */
  picking?: boolean
  /** compact: in the table of a tablet, "Aceitar" on top of the other two. */
  layout?: 'row' | 'compact' | 'card'
}>()

const emit = defineEmits<{ accept: []; pick: []; ignore: []; unlink: [] }>()

const pending = computed(() => product.status === 'pending' || product.status === 'suggested')
const linked = computed(() => product.status === 'linked')
const acceptable = computed(() => pending.value && product.suggestion !== null)
const card = computed(() => layout === 'card')
const compact = computed(() => layout === 'compact')
</script>

<template>
  <div data-part="row-actions" :class="card ? 'flex flex-wrap gap-2' : ['inline-grid gap-1.5', compact ? 'grid-cols-[6.25rem_6.25rem]' : 'grid-cols-[6.25rem_6.25rem_6.25rem]']">
    <BaseButton
      v-if="acceptable"
      size="sm"
      :class="[card && 'min-h-11 w-full', compact && 'col-span-2']"
      :leading-icon="Check"
      :disabled="busy"
      data-action="accept"
      :aria-label="`Aceitar sugestão de ${product.name}`"
      @click="emit('accept')"
    >
      Aceitar
    </BaseButton>
    <span v-else-if="layout === 'row'" aria-hidden="true" />
    <BaseButton
      variant="secondary"
      size="sm"
      :class="card && 'min-h-11 flex-1'"
      :leading-icon="linked ? ArrowLeftRight : Link2"
      :disabled="busy"
      data-action="pick"
      :aria-expanded="picking"
      :aria-label="`${linked ? 'Trocar' : 'Escolher'} destino de ${product.name}`"
      @click="emit('pick')"
    >
      {{ linked ? 'Trocar' : 'Escolher' }}
    </BaseButton>
    <BaseButton
      v-if="pending"
      variant="ghost"
      size="sm"
      :class="card && 'min-h-11 flex-1'"
      :leading-icon="Ban"
      :disabled="busy"
      data-action="ignore"
      :aria-label="`Ignorar ${product.name}`"
      @click="emit('ignore')"
    >
      Ignorar
    </BaseButton>
    <BaseButton
      v-else
      variant="ghost"
      size="sm"
      :class="card && 'min-h-11 flex-1'"
      :leading-icon="Undo2"
      :disabled="busy"
      data-action="unlink"
      :aria-label="`Desfazer ligação de ${product.name}`"
      @click="emit('unlink')"
    >
      Desfazer
    </BaseButton>
  </div>
</template>
