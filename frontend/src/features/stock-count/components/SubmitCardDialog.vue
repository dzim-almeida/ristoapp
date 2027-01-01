<script setup lang="ts">
// "Enviar o grupo {nome}?" (Stock-Count 56 §8.6): the card turns read only; it can be reopened until the count is
// finalized (Stock-Count 71).
import { Send } from '@lucide/vue'

import { BaseAlert, BaseButton, BaseDialog } from '@/shared/components'

import type { Card } from '../types'

const { card, pending = false } = defineProps<{
  card: Pick<Card, 'name' | 'counted' | 'excluded'> & Partial<Pick<Card, 'responsible'>>
  /** The admin sends a card of another person: the warning says it (D2). */
  foreign?: boolean
  pending?: boolean
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [] }>()

const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`
</script>

<template>
  <BaseDialog
    v-model:open="open"
    :title="`Enviar o grupo ${card.name}?`"
    :description="`${plural(card.counted, 'insumo', 'insumos')} · ${plural(card.excluded, 'excluído', 'excluídos')}`"
    :icon="Send"
  >
    <div class="flex flex-col gap-3">
      <BaseAlert tone="info">
        Depois de enviado, o grupo fica só para leitura. Para corrigir, reabra o grupo enquanto a contagem não for finalizada.
      </BaseAlert>
      <BaseAlert v-if="foreign && card.responsible" data-part="foreign-warning" tone="warning">
        Este grupo é de {{ card.responsible.name }}. Você vai enviá-lo no lugar dele.
      </BaseAlert>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="pending" @click="emit('confirm')">Enviar grupo</BaseButton>
    </template>
  </BaseDialog>
</template>
