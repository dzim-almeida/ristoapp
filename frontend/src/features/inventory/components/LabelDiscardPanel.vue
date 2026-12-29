<script setup lang="ts">
// "Descartar lote" of an expired lot read in the dialog (Inventory 41 §10.3; decision 163). In the app
// the justification is required, at least 10 characters. On the shared device (Operational 10 §11.4)
// the discard asks for the PIN next, as before, and has no justification field here.
import { computed, ref } from 'vue'

import { BaseAlert, BaseButton, BaseTextarea } from '@/shared/components'

import { DISCARD_JUSTIFICATION_MIN } from '../composables/useLabelReading'
import type { LabelInfo } from '../types'
import { formatDateTime } from '../utils'

const {
  info,
  disabled = false,
  error = null,
  device = false,
} = defineProps<{
  info: LabelInfo
  disabled?: boolean
  /** The message under the field (the API refused the justification). */
  error?: string | null
  /** The shared device: the PIN comes next, and the justification is not asked here. */
  device?: boolean
}>()

const emit = defineEmits<{ discard: [justification: string]; back: [] }>()

const justification = ref('')
const enough = computed(() => device || justification.value.trim().length >= DISCARD_JUSTIFICATION_MIN)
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
    <div v-if="!device" class="flex flex-col gap-2">
      <label for="discard-justification" class="text-sm font-semibold text-text">Justificativa</label>
      <BaseTextarea
        id="discard-justification"
        v-model="justification"
        name="justification"
        :rows="3"
        counter
        :maxlength="500"
        :disabled="disabled"
        :invalid="Boolean(error)"
      />
      <p v-if="error" class="text-xs text-danger">{{ error }}</p>
    </div>
    <BaseAlert tone="warning">
      <template v-if="device">Esta ação não pode ser desfeita e não entra na lista: o PIN de quem descarta é pedido agora.</template>
      <template v-else>Esta ação não pode ser desfeita. Quem confirmar fica registrado como autor do descarte.</template>
    </BaseAlert>
    <div class="flex flex-wrap justify-end gap-3">
      <BaseButton variant="secondary" :disabled="disabled" @click="emit('back')">Voltar à leitura</BaseButton>
      <BaseButton :disabled="disabled || !enough" @click="emit('discard', device ? '' : justification)">Descartar lote</BaseButton>
    </div>
  </div>
</template>
