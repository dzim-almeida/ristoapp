<script setup lang="ts">
import { Flag, X } from '@lucide/vue'

import { BaseButton, BaseTooltip } from '@/shared/components'

import { CANCEL_PURCHASE_BLOCKED_HINT } from '../constants'

const { canClose, cancelVisible, cancelEnabled } = defineProps<{
  canClose: boolean
  cancelVisible: boolean
  cancelEnabled: boolean
}>()

const emit = defineEmits<{ close: []; cancel: [] }>()
</script>

<template>
  <!-- At the end of the content, not fixed: only the draft bar sticks (Purchasing 09 D1) -->
  <div v-if="canClose || cancelVisible" class="rounded-2xl border border-border/90 bg-surface p-4 shadow-popover" data-part="actions-bar">
    <div class="flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
      <BaseTooltip v-if="cancelVisible && !cancelEnabled" :text="CANCEL_PURCHASE_BLOCKED_HINT">
        <span class="inline-flex w-full sm:w-auto">
          <BaseButton variant="secondary" size="sm" class="w-full sm:w-auto" :leading-icon="X" disabled>Cancelar compra</BaseButton>
        </span>
      </BaseTooltip>
      <BaseButton v-else-if="cancelVisible" variant="secondary" size="sm" class="w-full sm:w-auto" :leading-icon="X" @click="emit('cancel')">
        Cancelar compra
      </BaseButton>
      <span v-else />
      <BaseButton v-if="canClose" size="sm" class="w-full sm:w-auto" :leading-icon="Flag" @click="emit('close')">Concluir compra</BaseButton>
    </div>
    <p v-if="cancelVisible && !cancelEnabled" class="mt-2 text-xs text-text-muted" data-part="blocked-hint">{{ CANCEL_PURCHASE_BLOCKED_HINT }}</p>
  </div>
</template>
