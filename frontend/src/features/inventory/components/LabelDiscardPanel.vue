<script setup lang="ts">
// "Descartar lote" of an expired lot read in the dialog (A14, Inventory 32 §11.12).
import { BaseAlert, BaseButton } from '@/shared/components'

import type { LabelInfo } from '../types'
import { formatDateTime } from '../utils'

const {
  info,
  disabled = false,
  device = false,
} = defineProps<{
  info: LabelInfo
  disabled?: boolean
  /** The shared device (Operational 10 §11.4): the discard asks for the PIN next, apart from the list. */
  device?: boolean
}>()

const emit = defineEmits<{ discard: []; back: [] }>()
</script>

<template>
  <div data-part="discard-panel" class="flex flex-col gap-4">
    <header>
      <h3 class="text-base font-semibold text-text">Descartar lote</h3>
      <p class="text-sm text-text-body">O lote venceu e não pode ser usado.</p>
    </header>
    <dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
      <dt class="text-text-muted">Lote</dt>
      <dd class="font-mono font-bold text-primary">{{ info.lot.code }}</dd>
      <dt class="text-text-muted">Insumo</dt>
      <dd class="text-text">{{ info.item.name }}</dd>
      <dt class="text-text-muted">Venceu em</dt>
      <dd class="text-danger">{{ formatDateTime(info.lot.expires_at) }}</dd>
    </dl>
    <BaseAlert tone="warning">
      <template v-if="device">Esta ação não pode ser desfeita e não entra na lista: o PIN de quem descarta é pedido agora.</template>
      <template v-else>Esta ação não pode ser desfeita. Quem confirmar fica registrado como autor do descarte.</template>
    </BaseAlert>
    <div class="flex flex-wrap justify-end gap-3">
      <BaseButton variant="secondary" :disabled="disabled" @click="emit('back')">Voltar à leitura</BaseButton>
      <BaseButton :disabled="disabled" @click="emit('discard')">Descartar lote</BaseButton>
    </div>
  </div>
</template>
