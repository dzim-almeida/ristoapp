<script setup lang="ts">
// "Enviar o cartão {nome}?" (Stock-Count 56 §8.6): the card turns read only; to fix it, the admin asks a recount.
import { Send } from '@lucide/vue'

import { BaseAlert, BaseButton, BaseDialog } from '@/shared/components'

import type { Card } from '../types'

const { card, pending = false, self = false } = defineProps<{
  card: Pick<Card, 'name' | 'counted' | 'excluded'> & Partial<Pick<Card, 'responsible'>>
  /** The admin sends a card of another person: the warning says it (D2). */
  foreign?: boolean
  pending?: boolean
  /** The cook sends his own card (Stock-Count 57 §8.4): the correction goes through the admin. */
  self?: boolean
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [] }>()

const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`
</script>

<template>
  <BaseDialog
    v-model:open="open"
    :title="`Enviar o cartão ${card.name}?`"
    :description="`${plural(card.counted, 'insumo', 'insumos')} · ${plural(card.excluded, 'excluído', 'excluídos')}`"
    :icon="Send"
  >
    <div class="flex flex-col gap-3">
      <BaseAlert v-if="self" data-part="self-notice" tone="info">
        Depois de enviado, o cartão fica só para leitura. Se precisar corrigir, avise o administrador: ele pede a recontagem.
      </BaseAlert>
      <BaseAlert v-else tone="info">Depois de enviado, o cartão fica só para leitura. Para corrigir, o administrador pede a recontagem dos itens.</BaseAlert>
      <BaseAlert v-if="foreign && card.responsible" data-part="foreign-warning" tone="warning">
        Este cartão é de {{ card.responsible.name }}. Você vai enviá-lo no lugar dele.
      </BaseAlert>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="pending" @click="emit('confirm')">Enviar cartão</BaseButton>
    </template>
  </BaseDialog>
</template>
