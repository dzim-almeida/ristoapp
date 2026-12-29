<script setup lang="ts">
import { Flag, X } from '@lucide/vue'

import { BaseActionBar, BaseButton, BaseTooltip } from '@/shared/components'

import { CANCEL_PURCHASE_BLOCKED_HINT } from '../constants'

const { canClose, cancelVisible, cancelEnabled } = defineProps<{
  canClose: boolean
  cancelVisible: boolean
  cancelEnabled: boolean
}>()

const emit = defineEmits<{ close: []; cancel: [] }>()
</script>

<template>
  <BaseActionBar v-if="canClose || cancelVisible" label="Ações da compra" data-part="actions-bar">
    <template v-if="cancelVisible" #start>
      <BaseTooltip v-if="!cancelEnabled" :text="CANCEL_PURCHASE_BLOCKED_HINT">
        <span class="inline-flex w-full sm:w-auto">
          <BaseButton variant="secondary" size="sm" class="w-full sm:w-auto" :leading-icon="X" disabled>Cancelar compra</BaseButton>
        </span>
      </BaseTooltip>
      <BaseButton v-else variant="secondary" size="sm" :leading-icon="X" @click="emit('cancel')">Cancelar compra</BaseButton>
    </template>
    <template v-if="cancelVisible && !cancelEnabled" #status>
      <span class="text-xs text-text-muted" data-part="blocked-hint">{{ CANCEL_PURCHASE_BLOCKED_HINT }}</span>
    </template>
    <template v-if="canClose" #end>
      <BaseButton size="sm" :leading-icon="Flag" @click="emit('close')">Concluir compra</BaseButton>
    </template>
  </BaseActionBar>
</template>
